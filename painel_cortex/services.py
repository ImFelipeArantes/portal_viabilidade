"""
Painel CORTEX - Serviços e acesso aos dados via raw SQL.
As tabelas são NÃO gerenciadas pelo Django (já existem no MySQL corporativo).
Versão Otimizada para Alta Performance.
"""
import re
import csv
from django.db import connection
from django.http import HttpResponse


# ============================================================
# CONFIGURACAO DAS 3 VISOES
# ============================================================
TIPOS_CONFIG = {
    "dedicada": {
        "titulo": "Tabela de Precos LPU Terceiros - Internet Dedicada",
        "titulo_curto": "Internet Dedicada",
        "icone": "📡",
        "tabela": "valores_terceiros_internet_id",
        "colunas": ["PROVEDOR", "VELOCIDADE", "PRAZO", "TAXA_INSTALACAO",
                    "CUSTO_MENSAL", "CUSTO_MENSALIZADO", "OBS"],
        "colunas_db": ["SIGLA_MUNICIPIO", "UF", "PROVEDOR", "VELOCIDADE",
                       "PRAZO", "CUSTO_MENSAL", "TAXA_INSTALACAO", "OBS"],
        "colunas_money": ["TAXA_INSTALACAO", "CUSTO_MENSAL", "CUSTO_MENSALIZADO"],
        "filtros": ["SIGLA_MUNICIPIO", "VELOCIDADE", "PRAZO", "UF"],
        "labels": {
            "SIGLA_MUNICIPIO": "Sigla Municipio",
            "VELOCIDADE": "Velocidade",
            "PRAZO": "Prazo",
            "UF": "UF",
            "PROVEDOR": "Provedor",
            "TAXA_INSTALACAO": "Taxa Instalacao",
            "CUSTO_MENSAL": "Custo Mensal",
            "CUSTO_MENSALIZADO": "Custo Mensalizado",
            "OBS": "OBS",
        },
    },
    "internet": {
        "titulo": "Tabela de Precos LPU Terceiros - Internet",
        "titulo_curto": "Internet (Assimetrica)",
        "icone": "🌐",
        "tabela": "valores_terceiros_internet",
        "colunas": ["PROVEDOR", "VELOCIDADE", "PRAZO", "TAXA_INSTALACAO",
                    "CUSTO_MENSAL", "CUSTO_MENSALIZADO", "OBS"],
        "colunas_db": ["SIGLA_MUNICIPIO", "UF", "PROVEDOR", "VELOCIDADE",
                       "PRAZO", "CUSTO_MENSAL", "TAXA_INSTALACAO", "OBS"],
        "colunas_money": ["TAXA_INSTALACAO", "CUSTO_MENSAL", "CUSTO_MENSALIZADO"],
        "filtros": ["SIGLA_MUNICIPIO", "VELOCIDADE", "PRAZO", "UF"],
        "labels": {
            "SIGLA_MUNICIPIO": "Sigla Municipio",
            "VELOCIDADE": "Velocidade",
            "PRAZO": "Prazo",
            "UF": "UF",
            "PROVEDOR": "Provedor",
            "TAXA_INSTALACAO": "Taxa Instalacao",
            "CUSTO_MENSAL": "Custo Mensal",
            "CUSTO_MENSALIZADO": "Custo Mensalizado",
            "OBS": "OBS",
        },
    },
    "last_mile": {
        "titulo": "Tabela de Precos LPU Terceiros - Last Mile",
        "titulo_curto": "Last Mile",
        "icone": "🔌",
        "tabela": "valores_terceiros_eth_filtered",
        "colunas": ["PROVEDOR", "VELOCIDADE", "PRAZO", "TAXA_INSTALACAO",
                    "CUSTO_MENSAL", "CUSTO_MENSALIZADO", "ESTACAO_ENTREGA", "DEGRAU"],
        "colunas_db": ["SIGLA_MUNICIPIO", "PROVEDOR", "VELOCIDADE", "PRAZO",
                       "CUSTO_MENSAL", "TAXA_INSTALACAO", "DEGRAU", "UF", "ESTACAO_ENTREGA"],
        "colunas_money": ["TAXA_INSTALACAO", "CUSTO_MENSAL", "CUSTO_MENSALIZADO"],
        "filtros": ["SIGLA_MUNICIPIO", "VELOCIDADE", "PRAZO", "UF"],
        "labels": {
            "SIGLA_MUNICIPIO": "Sigla Municipio",
            "VELOCIDADE": "Velocidade",
            "PRAZO": "Prazo",
            "UF": "UF",
            "PROVEDOR": "Provedor",
            "TAXA_INSTALACAO": "Taxa Instalacao",
            "CUSTO_MENSAL": "Custo Mensal",
            "CUSTO_MENSALIZADO": "Custo Mensalizado",
            "ESTACAO_ENTREGA": "Estacao Entrega",
            "DEGRAU": "Degrau",
        },
    },
}


def get_config(tipo):
    return TIPOS_CONFIG.get(tipo)


def _extrair_meses(prazo):
    """Extrai numero de meses de string tipo '24 MESES' -> 24."""
    if prazo is None:
        return None
    m = re.search(r"(\d+)", str(prazo))
    if m:
        try:
            return int(m.group(1))
        except ValueError:
            return None
    return None


def _to_float(v):
    if v is None or v == "":
        return 0.0
    try:
        return float(v)
    except (TypeError, ValueError):
        try:
            # Melhoria preventiva: remove espaços extras e símbolos comuns de moeda
            clean_val = str(v).replace(",", ".").replace("R$", "").replace(" ", "").strip()
            return float(clean_val)
        except (TypeError, ValueError):
            return 0.0


def calcular_mensalizado(custo_mensal, taxa_instalacao, prazo):
    """
    Formula validada nos prints do PowerBI:
      CUSTO_MENSALIZADO = CUSTO_MENSAL + (TAXA_INSTALACAO / PRAZO_EM_MESES)
    """
    cm = _to_float(custo_mensal)
    ti = _to_float(taxa_instalacao)
    meses = _extrair_meses(prazo)
    if not meses:
        return cm
    return cm + (ti / meses)


def _montar_where(cfg, filtros_selecionados, excluir_campo=None):
    clausulas = []
    params = []
    for campo in cfg["filtros"]:
        if campo == excluir_campo:
            continue
        valores = filtros_selecionados.get(campo) or []
        valores = [v for v in valores if v not in (None, "")]
        if not valores:
            continue
        placeholders = ", ".join(["%s"] * len(valores))
        clausulas.append(f"`{campo}` IN ({placeholders})")
        params.extend(valores)
    where_sql = ("WHERE " + " AND ".join(clausulas)) if clausulas else ""
    return where_sql, params


def buscar_registros(tipo, filtros_selecionados, sort=None, direcao="asc"):
    cfg = get_config(tipo)
    if not cfg:
        return []

    cols_db = cfg["colunas_db"]
    cols_sql = ", ".join([f"`{c}`" for c in cols_db])
    where_sql, params = _montar_where(cfg, filtros_selecionados)

    sql = f"SELECT {cols_sql} FROM `{cfg['tabela']}` {where_sql}"

    with connection.cursor() as cursor:
        cursor.execute(sql, params)
        rows = cursor.fetchall()
        col_names = [c[0] for c in cursor.description]

    registros = []
    for row in rows:
        d = dict(zip(col_names, row))
        d["CUSTO_MENSALIZADO"] = calcular_mensalizado(
            d.get("CUSTO_MENSAL"), d.get("TAXA_INSTALACAO"), d.get("PRAZO")
        )
        registros.append(d)

    if sort and sort in (cfg["colunas"] + cfg["colunas_db"]):
        reverse = (direcao == "desc")
        def _key(r):
            v = r.get(sort)
            if isinstance(v, (int, float)):
                return (0, v)
            return (1, str(v or "").lower())
        registros.sort(key=_key, reverse=reverse)

    return registros


def extrair_filtros_e_kpis(tipo, campos_filtros, filtros_sel, sort=None, direcao="asc"):
    """
    ⚡ OTIMIZAÇÃO CRÍTICA (SINGLE PASS):
    Busca os registros uma única vez e processa KPIs + Opções de Filtros.
    Isso substitui o comportamento antigo de ler o banco 5 ou 6 vezes.
    """
    # 1. Realiza uma única chamada ao banco de dados trazendo dados filtrados e ordenados
    registros = buscar_registros(tipo, filtros_sel, sort=sort, direcao=direcao)
    total = len(registros)
    
    if total == 0:
        kpis = {"total": 0, "provedores": 0, "menor_custo": 0.0, "maior_custo": 0.0, "custo_medio": 0.0}
        filtros_finais = {campo: [] for campo in campos_filtros}
        return registros, kpis, filtros_finais

    # Estruturas para cálculo eficiente dos KPIs
    provedores = set()
    menor_custo = float('inf')
    maior_custo = float('-inf')
    soma_custo_mensal = 0.0
    qtd_custo_mensal = 0

    # Estruturas dinâmicas para captação dos valores de filtros
    filtros_disponiveis = {campo: set() for campo in campos_filtros}

    # Passada única sequencial na memória
    for r in registros:
        # A) Coleta instantânea de opções para os seletores HTML
        for campo in campos_filtros:
            val = r.get(campo)
            if val not in (None, ""):
                filtros_disponiveis[campo].add(val)

        # B) Acúmulo de métricas para os KPIs
        prov = r.get("PROVEDOR")
        if prov:
            provedores.add(prov)
            
        custo_m = r.get("CUSTO_MENSALIZADO")
        if custo_m is not None:
            try:
                custo_m_float = float(custo_m)
                if custo_m_float < menor_custo:
                    menor_custo = custo_m_float
                if custo_m_float > maior_custo:
                    maior_custo = custo_m_float
            except (ValueError, TypeError):
                pass
                
        custo_normal = r.get("CUSTO_MENSAL")
        if custo_normal is not None:
            soma_custo_mensal += _to_float(custo_normal)
            qtd_custo_mensal += 1

    # Sanitização e fechamento dos cálculos numéricos
    menor_final = menor_custo if menor_custo != float('inf') else 0.0
    maior_final = maior_custo if maior_custo != float('-inf') else 0.0
    media_final = (soma_custo_mensal / qtd_custo_mensal) if qtd_custo_mensal > 0 else 0.0

    kpis = {
        "total": total,
        "provedores": len(provedores),
        "menor_custo": menor_final,
        "maior_custo": maior_final,
        "custo_medio": media_final,
    }

    # Converte e ordena alfabeticamente os sets de filtros para listas aceitas pelo Django
    filtros_finais = {campo: sorted(list(valores)) for campo, valores in filtros_disponiveis.items()}

    return registros, kpis, filtros_finais


def valores_disponiveis(tipo, campo, filtros_sel):
    """Mantido apenas por compatibilidade com imports legados antigos, se houver."""
    registros = buscar_registros(tipo, filtros_sel)
    valores = {r.get(campo) for r in registros if r.get(campo) not in (None, "")}
    return sorted(list(valores))


def calcular_kpis(registros):
    """Mantido apenas por compatibilidade com imports legados antigos, se houver."""
    total = len(registros)
    if total == 0:
        return {"total": 0, "provedores": 0, "menor_custo": 0.0, "maior_custo": 0.0, "custo_medio": 0.0}
    provedores = {r.get("PROVEDOR") for r in registros if r.get("PROVEDOR")}
    custos = [r["CUSTO_MENSALIZADO"] for r in registros if r.get("CUSTO_MENSALIZADO") is not None]
    custos_mensal = [_to_float(r.get("CUSTO_MENSAL")) for r in registros]
    return {
        "total": total,
        "provedores": len(provedores),
        "menor_custo": min(custos) if custos else 0.0,
        "maior_custo": max(custos) if custos else 0.0,
        "custo_medio": (sum(custos_mensal) / len(custos_mensal)) if custos_mensal else 0.0,
    }


def exportar_csv(tipo, registros):
    cfg = get_config(tipo)
    response = HttpResponse(content_type="text/csv; charset=utf-8-sig")
    filename = f"painel_cortex_{tipo}.csv"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'

    todas_colunas = list(dict.fromkeys(cfg["filtros"] + cfg["colunas"]))
    labels = cfg["labels"]

    writer = csv.writer(response, delimiter=";")
    writer.writerow([labels.get(c, c) for c in todas_colunas])
    for r in registros:
        linha = []
        for c in todas_colunas:
            v = r.get(c, "")
            if isinstance(v, float):
                linha.append(f"{v:.2f}".replace(".", ","))
            else:
                linha.append(v if v is not None else "")
        writer.writerow(linha)
    return response
