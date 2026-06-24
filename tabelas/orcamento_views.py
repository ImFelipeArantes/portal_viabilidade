from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from .models import CustoNfv, CustoDwdm

# ============================================================
# CONSTANTES DE CÁLCULO
# (futuramente podem ir para uma tabela de parâmetros no banco)
# ============================================================

# Custo por metro — lançamento de cabo (abaixo de 1000m)
CUSTO_POR_METRO = 38.53903666666667

# Custo adicional de travessia subterrânea
CUSTO_TRAVESSIA = {
    "NAO":      0,
    "SIM_1":    49355.99,
    "SIM_2":    89927.53,
    "SIM_3":    130499.07,
    "SIM_4":    171070.61,
}

LABEL_TRAVESSIA = {
    "NAO":    "NÃO",
    "SIM_1":  "SIM - 1 TRAVESSIA",
    "SIM_2":  "SIM - 2 TRAVESSIAS",
    "SIM_3":  "SIM - 3 TRAVESSIAS",
    "SIM_4":  "SIM - 4 TRAVESSIAS",
}

# Custo fixo base — Altas Velocidades (até 10 Gbps)
CUSTO_ALTAS = 12115.00

# Custo fixo base — Altíssimas Velocidades (10 Gbps ~ 100 Gbps)
CUSTO_ALTISSIMAS = 53170.00

# Custo por metro dos trechos (Altas / Altíssimas / DWDM)
CUSTO_METRO_TRECHO = 18.00

# Mapeamento velocidade → campo no model CustoNfv
MAPA_VELOCIDADE = {
    "ATE_200M":  "NOVO_ACESSO_200M",
    "ATE_500M":  "NOVO_ACESSO_500M",
    "ATE_1G":    "NOVO_ACESSO_1G",
    "ABORDADO":  "ACESSO_ABORDADO",
}

LABEL_VELOCIDADE = {
    "ATE_200M":  "Até 200M",
    "ATE_500M":  "Até 500M",
    "ATE_1G":    "Até 1G",
    "ABORDADO":  "Abordado",
}

# Categorias do orçamento
CATEGORIAS = [
    ("baixas",      "Baixas Velocidades"),
    ("altas",       "Altas Velocidades (até 10 Gbps)"),
    ("altissimas",  "Altas Velocidades (10 Gbps ~ 100 Gbps)"),
    ("dwdm",        "Altas Velocidades (DWDM)"),
]


# ============================================================
# FUNÇÕES AUXILIARES
# ============================================================

def _float(value, default=0.0):
    """Converte valor para float, retornando default se inválido."""
    try:
        return float(str(value).replace(",", ".").strip())
    except (ValueError, TypeError):
        return default


def _formatar_brl(valor):
    """Formata valor numérico como moeda brasileira R$ X.XXX,XX"""
    if valor is None:
        return "—"
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


# ============================================================
# FUNÇÕES DE BUSCA NO BANCO
# ============================================================

def _buscar_custo_nfv(facilidade_pk, velocidade):
    """
    Busca o custo na tabela custos_nfv pelo PK (FACILIDADE)
    e retorna o valor da coluna correspondente à velocidade.
    """
    try:
        custo = CustoNfv.objects.get(pk=facilidade_pk)
        campo = MAPA_VELOCIDADE.get(velocidade)
        if campo:
            return getattr(custo, campo, None) or 0
    except CustoNfv.DoesNotExist:
        pass
    return 0


def _buscar_mediana_dwdm(servico, classificacao):
    """
    Busca a mediana na tabela custos_dwdm por SERVICO + CLASSIFICACAO.
    """
    try:
        obj = CustoDwdm.objects.get(SERVICO=servico, CLASSIFICACAO=classificacao)
        return obj.MEDIANA or 0
    except CustoDwdm.DoesNotExist:
        return 0


# ============================================================
# FUNÇÕES DE CÁLCULO
# ============================================================

def _calcular_baixas(facilidade_pk, velocidade, distancia, travessia, custo_terceiro):
    """Calcula orçamento de Baixas Velocidades buscando custo do banco."""
    custo_base = _buscar_custo_nfv(facilidade_pk, velocidade)
    custo_trav = CUSTO_TRAVESSIA.get(travessia, 0)

    # Calcula custo linear (por metro + travessia)
    if distancia > 1000 or travessia != "NAO":
        custo_linear = CUSTO_POR_METRO * distancia + custo_trav
        custo_proprio = max(custo_linear, custo_base)
    else:
        custo_linear = CUSTO_POR_METRO * distancia
        custo_proprio = max(custo_linear, custo_base)

    # Acesso 12 meses com 30% de desconto
    acesso_12_meses = custo_proprio * 0.70

    # Viabilidade
    if custo_terceiro >= acesso_12_meses:
        viabilidade = "ACESSO PRÓPRIO"
    else:
        viabilidade = "ACESSO TERCEIRO"

    # Label da facilidade (sem underscores)
    try:
        obj = CustoNfv.objects.get(pk=facilidade_pk)
        facilidade_label = obj.facilidade_limpa
    except CustoNfv.DoesNotExist:
        facilidade_label = facilidade_pk

    return {
        "tipo": "Baixas Velocidades",
        "acesso_label": facilidade_label,
        "velocidade_label": LABEL_VELOCIDADE.get(velocidade, velocidade),
        "distancia": distancia,
        "travessia_label": LABEL_TRAVESSIA.get(travessia, travessia),
        "custo_base": custo_base,
        "custo_base_fmt": _formatar_brl(custo_base),
        "custo_proprio": custo_proprio,
        "custo_proprio_fmt": _formatar_brl(custo_proprio),
        "acesso_12_meses": acesso_12_meses,
        "acesso_12_meses_fmt": _formatar_brl(acesso_12_meses),
        "custo_terceiro": custo_terceiro,
        "custo_terceiro_fmt": _formatar_brl(custo_terceiro),
        "viabilidade": viabilidade,
    }


def _calcular_altas(trecho_a, trecho_b):
    """Calcula orçamento de Altas Velocidades (até 10 Gbps)."""
    total_metros = trecho_a + trecho_b
    if total_metros == 0:
        return None
    custo = CUSTO_ALTAS + (trecho_a * CUSTO_METRO_TRECHO) + (trecho_b * CUSTO_METRO_TRECHO)
    return {
        "tipo": "Altas Velocidades (até 10 Gbps)",
        "trecho_a": trecho_a,
        "trecho_b": trecho_b,
        "custo_base_fmt": _formatar_brl(CUSTO_ALTAS),
        "custo": custo,
        "custo_fmt": _formatar_brl(custo),
    }


def _calcular_altissimas(trecho_a, trecho_b):
    """Calcula orçamento de Altas Velocidades (10 ~ 100 Gbps)."""
    total_metros = trecho_a + trecho_b
    if total_metros == 0:
        return None
    custo = CUSTO_ALTISSIMAS + (trecho_a * CUSTO_METRO_TRECHO) + (trecho_b * CUSTO_METRO_TRECHO)
    return {
        "tipo": "Altas Velocidades (10 Gbps ~ 100 Gbps)",
        "trecho_a": trecho_a,
        "trecho_b": trecho_b,
        "custo_base_fmt": _formatar_brl(CUSTO_ALTISSIMAS),
        "custo": custo,
        "custo_fmt": _formatar_brl(custo),
    }


def _calcular_dwdm(servico, classificacao, trecho_a, trecho_b):
    """Calcula orçamento de Altas Velocidades (DWDM) buscando mediana do banco."""
    mediana = _buscar_mediana_dwdm(servico, classificacao)
    if mediana == 0 and not servico:
        return None
    custo = mediana + (trecho_a * CUSTO_METRO_TRECHO) + (trecho_b * CUSTO_METRO_TRECHO)
    return {
        "tipo": "Altas Velocidades (DWDM)",
        "servico": servico,
        "classificacao": classificacao,
        "trecho_a": trecho_a,
        "trecho_b": trecho_b,
        "mediana": mediana,
        "mediana_fmt": _formatar_brl(mediana),
        "custo": custo,
        "custo_fmt": _formatar_brl(custo),
    }


# ============================================================
# VIEW PRINCIPAL
# ============================================================

@login_required
def orcamento_view(request):
    """View principal do calculador de orçamento."""
    resultado = None
    categoria = "baixas"

    # Busca opções dinâmicas do banco de dados
    facilidades = CustoNfv.objects.all().order_by("FACILIDADE")
    servicos_dwdm = list(
        CustoDwdm.objects.values_list("SERVICO", flat=True)
        .distinct().order_by("SERVICO")
    )
    classificacoes_dwdm = list(
        CustoDwdm.objects.values_list("CLASSIFICACAO", flat=True)
        .distinct().order_by("CLASSIFICACAO")
    )

    # Opções para os selects
    opcoes = {
        "categorias": CATEGORIAS,
        "facilidades": facilidades,
        "velocidades": list(LABEL_VELOCIDADE.items()),
        "travessias": list(LABEL_TRAVESSIA.items()),
        "servicos_dwdm": servicos_dwdm,
        "classificacoes_dwdm": classificacoes_dwdm,
    }

    # Valores do formulário (para manter após o POST)
    form_vals = {}

    if request.method == "POST":
        categoria = request.POST.get("categoria", "baixas")
        form_vals["categoria"] = categoria

        if categoria == "baixas":
            acesso = request.POST.get("acesso_baixas", "")
            velocidade = request.POST.get("velocidade", "ATE_200M")
            distancia = _float(request.POST.get("distancia", 0))
            travessia = request.POST.get("travessia", "NAO")
            custo_terceiro = _float(request.POST.get("custo_terceiro", 0))

            form_vals.update({
                "acesso_baixas": acesso,
                "velocidade": velocidade,
                "distancia": request.POST.get("distancia", ""),
                "travessia": travessia,
                "custo_terceiro": request.POST.get("custo_terceiro", ""),
            })

            resultado = _calcular_baixas(acesso, velocidade, distancia, travessia, custo_terceiro)

        elif categoria == "altas":
            trecho_a = _float(request.POST.get("trecho_a", 0))
            trecho_b = _float(request.POST.get("trecho_b", 0))

            form_vals.update({
                "trecho_a": request.POST.get("trecho_a", ""),
                "trecho_b": request.POST.get("trecho_b", ""),
            })

            resultado = _calcular_altas(trecho_a, trecho_b)

        elif categoria == "altissimas":
            trecho_a = _float(request.POST.get("trecho_a_alt", 0))
            trecho_b = _float(request.POST.get("trecho_b_alt", 0))

            form_vals.update({
                "trecho_a_alt": request.POST.get("trecho_a_alt", ""),
                "trecho_b_alt": request.POST.get("trecho_b_alt", ""),
            })

            resultado = _calcular_altissimas(trecho_a, trecho_b)

        elif categoria == "dwdm":
            servico = request.POST.get("servico_dwdm", "")
            classificacao = request.POST.get("classificacao_dwdm", "")
            trecho_a = _float(request.POST.get("trecho_a_dwdm", 0))
            trecho_b = _float(request.POST.get("trecho_b_dwdm", 0))

            form_vals.update({
                "servico_dwdm": servico,
                "classificacao_dwdm": classificacao,
                "trecho_a_dwdm": request.POST.get("trecho_a_dwdm", ""),
                "trecho_b_dwdm": request.POST.get("trecho_b_dwdm", ""),
            })

            resultado = _calcular_dwdm(servico, classificacao, trecho_a, trecho_b)

    context = {
        "resultado": resultado,
        "categoria": categoria,
        "opcoes": opcoes,
        "form_vals": form_vals,
        "interface": "orcamento",
    }
    return render(request, "tabelas/orcamento.html", context)
