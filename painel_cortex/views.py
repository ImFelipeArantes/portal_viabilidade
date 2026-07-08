"""
Painel CORTEX - Views Otimizadas (Alta Performance).
"""
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.core.paginator import Paginator
from django.contrib import messages

from accounts.decorators import permission_required
from .services import (
    TIPOS_CONFIG, get_config, buscar_registros, exportar_csv,
    extrair_filtros_e_kpis,  # Nova função de passada única para performance máxima
)


@permission_required("painel_cortex", "view")
def home_view(request):
    """Tela seletora com os 3 cards (Dedicada / Internet / Last Mile)."""
    return render(request, "painel_cortex/home.html", {
        "tipos": [
            {"codigo": "dedicada",  **TIPOS_CONFIG["dedicada"]},
            {"codigo": "internet",  **TIPOS_CONFIG["internet"]},
            {"codigo": "last_mile", **TIPOS_CONFIG["last_mile"]},
        ],
        "interface": "painel_cortex",
    })


def _coletar_filtros(request, cfg):
    filtros = {}
    for campo in cfg["filtros"]:
        vals = request.GET.getlist(campo)
        vals = [v for v in vals if v not in (None, "")]
        if vals:
            filtros[campo] = vals
    return filtros


@permission_required("painel_cortex", "view")
def tabela_view(request, tipo):
    cfg = get_config(tipo)
    if not cfg:
        messages.error(request, "Tipo de visualizacao invalido.")
        return redirect("painel_cortex_home")

    filtros_sel = _coletar_filtros(request, cfg)
    sort = request.GET.get("sort") or "PROVEDOR"
    direcao = request.GET.get("dir", "asc")
    if direcao not in ("asc", "desc"):
        direcao = "asc"

    # 🚀 OTIMIZAÇÃO HISTÓRICA: Processa registros, calcula KPIs e extrai todas as
    # opções dos filtros fazendo APENAS UMA varredura na base de dados.
    registros, kpis, filtros_disponiveis = extrair_filtros_e_kpis(
        tipo, cfg["filtros"], filtros_sel, sort=sort, direcao=direcao
    )

    # Paginação leve na memória/banco: traz apenas os 50 itens da página atual
    paginator = Paginator(registros, 50)
    page = paginator.get_page(request.GET.get("page"))

    # Construção manual rápida de querystrings para filtros e ordenação
    query_items = []
    for k, vals in filtros_sel.items():
        for v in vals:
            query_items.append(f"{k}={v}")
    query_items.append(f"sort={sort}")
    query_items.append(f"dir={direcao}")
    querystring = "&".join(query_items)

    query_items_no_sort = []
    for k, vals in filtros_sel.items():
        for v in vals:
            query_items_no_sort.append(f"{k}={v}")
    querystring_no_sort = "&".join(query_items_no_sort)

    context = {
        "tipo": tipo,
        "cfg": cfg,
        "colunas": cfg["colunas"],
        "colunas_money": cfg["colunas_money"],
        "labels": cfg["labels"],
        "filtros_campos": cfg["filtros"],
        "filtros_disponiveis": filtros_disponiveis,
        "filtros_sel": filtros_sel,
        "kpis": kpis,
        "registros": page,
        "total_registros": paginator.count,  # Usa o contador nativo e leve do paginador
        "sort": sort,
        "direcao": direcao,
        "querystring": querystring,
        "querystring_no_sort": querystring_no_sort,
        "interface": "painel_cortex",
    }
    return render(request, "painel_cortex/tabela.html", context)


@permission_required("painel_cortex", "view")
def filtros_api(request, tipo):
    """AJAX: retorna valores disponiveis para cada filtro em cascata de forma otimizada."""
    cfg = get_config(tipo)
    if not cfg:
        return JsonResponse({"error": "tipo invalido"}, status=400)

    filtros_sel = _coletar_filtros(request, cfg)
    
    # Reaproveita a função de varredura única para responder a API instantaneamente
    _, _, filtros_disponiveis = extrair_filtros_e_kpis(tipo, cfg["filtros"], filtros_sel)
    
    return JsonResponse({"filtros": filtros_disponiveis})


@permission_required("painel_cortex", "view")
def exportar_view(request, tipo):
    """CSV filtrado (padrao) ou ?full=1 (base completa)."""
    cfg = get_config(tipo)
    if not cfg:
        messages.error(request, "Tipo de visualizacao invalido.")
        return redirect("painel_cortex_home")

    full = request.GET.get("full") == "1"
    filtros_sel = {} if full else _coletar_filtros(request, cfg)
    registros = buscar_registros(tipo, filtros_sel)
    return exportar_csv(tipo, registros)
