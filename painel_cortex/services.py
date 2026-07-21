"""
Painel CORTEX - Serviços e acesso aos dados via raw SQL.

⚡ Versão com SNAPSHOT JSON pré-gerado + AGENDAMENTO IN-PROCESS + LOGS VISÍVEIS:
   - Snapshot regenerado 1x/dia por APScheduler embutido no Django (apps.py)
   - Stale-While-Revalidate: se snapshot venceu, serve o antigo instantâneo
     e regenera em thread de background (usuário nunca espera)
   - File-lock (fcntl) protege contra concorrência em múltiplos workers
   - Prints diretos no console (aparecem no runserver mesmo sem config de logging)
"""
import re
import csv
import gzip
import json
import os
import sys
import threading
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.db import connection, connections
from django.http import HttpResponse


def _log(msg):
    """Log direto no stdout — aparece SEMPRE no terminal do runserver."""
    print(f"[CORTEX] {msg}", flush=True)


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
            "SIGLA_MUNICIPIO": "Sigla Municipio", "VELOCIDADE": "Velocidade",
            "PRAZO": "Prazo", "UF": "UF", "PROVEDOR": "Provedor",
            "TAXA_INSTALACAO": "Taxa Instalacao", "CUSTO_MENSAL": "Custo Mensal",
            "CUSTO_MENSALIZADO": "Custo Mensalizado", "OBS": "OBS",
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
            "SIGLA_MUNICIPIO": "Sigla Municipio", "VELOCIDADE": "Velocidade",
            "PRAZO": "Prazo", "UF": "UF", "PROVEDOR": "Provedor",
            "TAXA_INSTALACAO": "Taxa Instalacao", "CUSTO_MENSAL": "Custo Mensal",
            "CUSTO_MENSALIZADO": "Custo Mensalizado", "OBS": "OBS",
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
            "SIGLA_MUNICIPIO": "Sigla Municipio", "VELOCIDADE": "Velocidade",
            "PRAZO": "Prazo", "UF": "UF", "PROVEDOR": "Provedor",
            "TAXA_INSTALACAO": "Taxa Instalacao", "CUSTO_MENSAL": "Custo Mensal",
            "CUSTO_MENSALIZADO": "Custo Mensalizado",
            "ESTACAO_ENTREGA": "Estacao Entrega", "DEGRAU": "Degrau",
        },
    },
}


# ============================================================
# DIRETORIO DE SNAPSHOTS
# ============================================================
SNAPSHOTS_DIR = Path(settings.BASE_DIR) / "painel_cortex" / "snapshots"
SNAPSHOTS_DIR.mkdir(parents=True, exist_ok=True)


def get_config(tipo):
    return TIPOS_CONFIG.get(tipo)


# ============================================================
# UTILITÁRIOS DE CALCULO
# ============================================================
def _extrair_meses(prazo):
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
            clean_val = str(v).replace(",", ".").replace("R$", "").replace(" ", "").strip()
            return float(clean_val)
        except (TypeError, ValueError):
            return 0.0


def calcular_mensalizado(custo_mensal, taxa_instalacao, prazo):
    """CUSTO_MENSALIZADO = CUSTO_MENSAL + (TAXA_INSTALACAO / PRAZO_EM_MESES)"""
    cm = _to_float(custo_mensal)
    ti = _to_float(taxa_instalacao)
    meses = _extrair_meses(prazo)
    if not meses:
        return cm
    return cm + (ti / meses)


# ============================================================
# BUSCA COMPLETA DO BANCO (apenas colunas realmente usadas pelo front)
# ============================================================
def _colunas_essenciais(cfg):
    """
    Retorna a lista mínima de colunas necessárias para o front funcionar:
    filtros + colunas visíveis + CUSTO_MENSALIZADO (sem duplicatas).
    Elimina colunas 'colunas_db' que só existem para leitura no banco.
    """
    essenciais = list(dict.fromkeys(
        cfg["filtros"] + cfg["colunas"] + ["CUSTO_MENSALIZADO"]
    ))
    return essenciais


def buscar_registros_completo(tipo):
    """Busca do banco APENAS as colunas essenciais + calcula CUSTO_MENSALIZADO."""
    cfg = get_config(tipo)
    if not cfg:
        return []

    # Colunas que precisamos ler do banco: essenciais MENOS as calculadas (CUSTO_MENSALIZADO)
    colunas_para_ler = [c for c in _colunas_essenciais(cfg) if c != "CUSTO_MENSALIZADO"]
    # PRAZO e TAXA_INSTALACAO são necessárias mesmo se não estiverem em filtros/colunas
    # (para calcular CUSTO_MENSALIZADO). Já estão em colunas visíveis, então OK.

    cols_sql = ", ".join([f"`{c}`" for c in colunas_para_ler])
    sql = f"SELECT {cols_sql} FROM `{cfg['tabela']}`"

    _log(f"Executando query em {cfg['tabela']}...")
    t0 = datetime.now()

    with connection.cursor() as cursor:
        cursor.execute(sql)
        rows = cursor.fetchall()
        col_names = [c[0] for c in cursor.description]

    dt = (datetime.now() - t0).total_seconds()
    _log(f"Query retornou {len(rows)} linhas em {dt:.2f}s")

    registros = []
    for row in rows:
        d = dict(zip(col_names, row))
        d["CUSTO_MENSALIZADO"] = round(
            calcular_mensalizado(d.get("CUSTO_MENSAL"), d.get("TAXA_INSTALACAO"), d.get("PRAZO")),
            2,
        )
        for col_money in ("CUSTO_MENSAL", "TAXA_INSTALACAO"):
            if col_money in d:
                d[col_money] = round(_to_float(d.get(col_money)), 2)
        registros.append(d)
    return registros


# ============================================================
# GERAÇÃO DO SNAPSHOT (interno)
# ============================================================
def _gerar_snapshot_arquivo(tipo):
    """Efetivamente lê o banco e escreve o .json.gz."""
    cfg = get_config(tipo)
    if not cfg:
        raise ValueError(f"tipo invalido: {tipo}")

    _log(f"═══ Iniciando geração do snapshot: {tipo} ═══")
    t_inicio = datetime.now()

    registros = buscar_registros_completo(tipo)

    # ✂️ Apenas colunas essenciais no payload (economiza bytes)
    colunas = _colunas_essenciais(cfg)
    rows_compact = [[r.get(c) for c in colunas] for r in registros]

    filter_options = {}
    for campo in cfg["filtros"]:
        valores = {r.get(campo) for r in registros if r.get(campo) not in (None, "")}
        filter_options[campo] = sorted(valores, key=lambda x: str(x).lower())

    total = len(registros)
    provedores = {r.get("PROVEDOR") for r in registros if r.get("PROVEDOR")}
    custos_mens = [r["CUSTO_MENSALIZADO"] for r in registros if r.get("CUSTO_MENSALIZADO") is not None]
    custos_mensal = [_to_float(r.get("CUSTO_MENSAL")) for r in registros]
    kpis_global = {
        "total": total,
        "provedores": len(provedores),
        "menor_custo": min(custos_mens) if custos_mens else 0.0,
        "maior_custo": max(custos_mens) if custos_mens else 0.0,
        "custo_medio": (sum(custos_mensal) / len(custos_mensal)) if custos_mensal else 0.0,
    }

    generated_at = datetime.now().astimezone().isoformat(timespec="seconds")

    payload = {
        "tipo": tipo,
        "generated_at": generated_at,
        "columns": colunas,
        "rows": rows_compact,
        "filter_options": filter_options,
        "kpis_global": kpis_global,
        "config": {
            "titulo": cfg["titulo"],
            "titulo_curto": cfg["titulo_curto"],
            "icone": cfg["icone"],
            "colunas": cfg["colunas"],
            "colunas_money": cfg["colunas_money"],
            "filtros": cfg["filtros"],
            "labels": cfg["labels"],
        },
    }

    out_path = SNAPSHOTS_DIR / f"{tipo}.json.gz"
    tmp_path = out_path.with_suffix(".tmp")

    _log(f"Escrevendo arquivo gzipado (compresslevel=9 para máxima compressão)...")
    with gzip.open(tmp_path, "wt", encoding="utf-8", compresslevel=9) as f:
        json.dump(payload, f, ensure_ascii=False, default=str, separators=(",", ":"))
    os.replace(tmp_path, out_path)

    # Atualiza manifest
    manifest_path = SNAPSHOTS_DIR / "manifest.json"
    manifest = {}
    if manifest_path.exists():
        try:
            with open(manifest_path, "r", encoding="utf-8") as f:
                manifest = json.load(f)
        except (json.JSONDecodeError, OSError):
            manifest = {}
    manifest[tipo] = {
        "generated_at": generated_at,
        "total_registros": total,
        "size_bytes": out_path.stat().st_size,
    }
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    dt_total = (datetime.now() - t_inicio).total_seconds()
    size_mb = out_path.stat().st_size / 1024 / 1024
    _log(f"✅ Snapshot {tipo}: {total} registros | {size_mb:.2f} MB gz | {dt_total:.2f}s")
    _log(f"    Arquivo: {out_path}")

    return manifest


# ============================================================
# LOCK POR ARQUIVO
# ============================================================
def _lock_path(tipo):
    return SNAPSHOTS_DIR / f"{tipo}.lock"


def gerar_snapshot_seguro(tipo):
    """Gera o snapshot protegido por file-lock (fcntl no Linux, msvcrt no Windows)."""
    lock_file = _lock_path(tipo)
    lock_file.touch(exist_ok=True)

    try:
        import fcntl  # Linux/Mac
        with open(lock_file, "r+") as lf:
            try:
                fcntl.flock(lf, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                _log(f"{tipo}: lock ocupado por outro worker — pulando.")
                return {"skipped": True, "reason": "lock_busy"}
            try:
                manifest = _gerar_snapshot_arquivo(tipo)
                return {"skipped": False, "manifest": manifest.get(tipo)}
            finally:
                fcntl.flock(lf, fcntl.LOCK_UN)
    except ImportError:
        # Windows fallback
        import msvcrt
        with open(lock_file, "r+") as lf:
            try:
                msvcrt.locking(lf.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError:
                _log(f"{tipo}: lock ocupado — pulando.")
                return {"skipped": True, "reason": "lock_busy"}
            try:
                manifest = _gerar_snapshot_arquivo(tipo)
                return {"skipped": False, "manifest": manifest.get(tipo)}
            finally:
                try:
                    msvcrt.locking(lf.fileno(), msvcrt.LK_UNLCK, 1)
                except OSError:
                    pass


def gerar_snapshot(tipo):
    """Alias externo — sempre passa pelo lock."""
    result = gerar_snapshot_seguro(tipo)
    if result.get("skipped"):
        return None
    return result.get("manifest")


# ============================================================
# GERAÇÃO ASSÍNCRONA (Stale-While-Revalidate)
# ============================================================
_regen_em_andamento = set()
_regen_lock = threading.Lock()


def _thread_regenerar(tipo):
    _log(f"[BACKGROUND] Thread de regeneração iniciada para {tipo}")
    try:
        gerar_snapshot_seguro(tipo)
    except Exception as e:
        _log(f"[BACKGROUND] ❌ Falha na regeneração de {tipo}: {e}")
    finally:
        with _regen_lock:
            _regen_em_andamento.discard(tipo)
        try:
            connections.close_all()
        except Exception:
            pass


def disparar_regeneracao_background(tipo):
    """Dispara regeneração em thread background se não estiver rodando."""
    with _regen_lock:
        if tipo in _regen_em_andamento:
            _log(f"Regeneração de {tipo} já em andamento — não dispara outra.")
            return False
        _regen_em_andamento.add(tipo)
    t = threading.Thread(target=_thread_regenerar, args=(tipo,), daemon=True)
    t.start()
    _log(f"🚀 Regeneração background disparada para {tipo}")
    return True


def gerar_todos_snapshots():
    """Chamado pelo APScheduler (1x/dia)."""
    _log("═══════════════════════════════════════════════════════")
    _log("Iniciando geração diária de TODOS os snapshots CORTEX")
    _log("═══════════════════════════════════════════════════════")
    resultados = {}
    for tipo in TIPOS_CONFIG.keys():
        try:
            res = gerar_snapshot_seguro(tipo)
            resultados[tipo] = res
        except Exception as e:
            _log(f"❌ Falha ao gerar {tipo}: {e}")
            resultados[tipo] = {"error": str(e)}
    _log("═══ Geração diária concluída ═══")
    return resultados


# ============================================================
# INFO / PATH
# ============================================================
def snapshot_path(tipo):
    return SNAPSHOTS_DIR / f"{tipo}.json.gz"


def snapshot_info(tipo):
    p = snapshot_path(tipo)
    if not p.exists():
        return p, None
    return p, datetime.fromtimestamp(p.stat().st_mtime)


# ============================================================
# EXPORTACAO CSV
# ============================================================
def exportar_csv_from_snapshot(tipo):
    cfg = get_config(tipo)
    p = snapshot_path(tipo)
    if not p.exists():
        gerar_snapshot_seguro(tipo)

    with gzip.open(p, "rt", encoding="utf-8") as f:
        data = json.load(f)

    columns = data["columns"]
    rows = data["rows"]
    todas_colunas = list(dict.fromkeys(cfg["filtros"] + cfg["colunas"]))
    labels = cfg["labels"]
    idx = {c: i for i, c in enumerate(columns)}

    response = HttpResponse(content_type="text/csv; charset=utf-8-sig")
    response["Content-Disposition"] = f'attachment; filename="painel_cortex_{tipo}.csv"'
    writer = csv.writer(response, delimiter=";")
    writer.writerow([labels.get(c, c) for c in todas_colunas])

    for row in rows:
        linha = []
        for c in todas_colunas:
            v = row[idx[c]] if c in idx else ""
            if isinstance(v, float):
                linha.append(f"{v:.2f}".replace(".", ","))
            else:
                linha.append(v if v is not None else "")
        writer.writerow(linha)
    return response
