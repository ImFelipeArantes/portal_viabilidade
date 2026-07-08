from datetime import date, timedelta
from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from accounts.decorators import permission_required
from .models import ProjetoEstrategico
from .forms import ProjetoEstrategicoForm

TIPO_CARDAPIO = "CARDAPIO"
TIPO_DEMANDA  = "DEMANDA PROJETIZADA"
TIPO_COTACAO  = "COTACAO COM PROVEDORES"

# (chave, label, campo_ini, campo_ent, campo_resp, sigla)
ETAPAS_CARDAPIO = [
    ("cardapio",          "Cardápio",          "CARDAPIO_DATA_INICIO",                         "CARDAPIO_DATA_ENTREGA",                         "CARDAPIO_RESPONSAVEL",                         "Card"),
    ("precificacao",      "Precificação",      "PRECIFICACAO_DATA_INICIO",                     "PRECIFICACAO_DATA_ENTREGA",                     "PRECIFICACAO_RESPONSAVEL",                     "Prec"),
    ("cotar_terceiros",   "Cotar Terceiros",   "OTIMIZACAO_1_COTAR_TERCEIROS_DATA_INICIO",     "OTIMIZACAO_1_COTAR_TERCEIROS_DATA_ENTREGA",     "OTIMIZACAO_1_COTAR_TERCEIROS_RESPONSAVEL",     "Cot3"),
    ("solucao_2km",       "Solução 2Km",       "OTIMIZACAO_1_1_PROJETO_SOLUCAO_2KM_DATA_INICIO", "OTIMIZACAO_1_1_PROJETO_SOLUCAO_2KM_DATA_ENTREGA", "OTIMIZACAO_1_1_PROJETO_SOLUCAO_2KM_RESPONSAVEL", "Sol2K"),
    ("consulta_regional", "Consulta Regional", "OTIMIZACAO_2_CONSULTA_REGIONAL_DATA_INICIO",   "OTIMIZACAO_2_CONSULTA_REGIONAL_DATA_ENTREGA",   "OTIMIZACAO_2_CONSULTA_REGIONAL_RESPONSAVEL",   "CReg"),
    ("consulta_capacity", "Consulta Capacity", "OTIMIZACAO_2_1_CONSULTA_CAPACITY_DATA_INICIO", "OTIMIZACAO_2_1_CONSULTA_CAPACITY_DATA_ENTREGA", "OTIMIZACAO_2_1_CONSULTA_CAPACITY_RESPONSAVEL", "CCap"),
    ("fechar_sev",        "Fechar SEV",        "FECHAR_SEV_DATA_INICIO",                       "FECHAR_SEV_DATA_ENTREGA",                       "FECHAR_SEV_RESPONSAVEL",                       "SEV"),
]

ETAPAS_DEMANDA = [
    ("cotar_terceiros", "Cotação com Provedor", "OTIMIZACAO_1_COTAR_TERCEIROS_DATA_INICIO", "OTIMIZACAO_1_COTAR_TERCEIROS_DATA_ENTREGA", "OTIMIZACAO_1_COTAR_TERCEIROS_RESPONSAVEL", "Cot"),
    ("fechar_sev",      "Fechar SEV",           "FECHAR_SEV_DATA_INICIO",                   "FECHAR_SEV_DATA_ENTREGA",                   "FECHAR_SEV_RESPONSAVEL",                   "SEV"),
]

ETAPAS_COTACAO = [
    ("cotar_terceiros", "Cotar Terceiros", "OTIMIZACAO_1_COTAR_TERCEIROS_DATA_INICIO", "OTIMIZACAO_1_COTAR_TERCEIROS_DATA_ENTREGA", "OTIMIZACAO_1_COTAR_TERCEIROS_RESPONSAVEL", "Cot3"),
    ("fechar_sev",      "Fechar SEV",      "FECHAR_SEV_DATA_INICIO",                   "FECHAR_SEV_DATA_ENTREGA",                   "FECHAR_SEV_RESPONSAVEL",                   "SEV"),
]


# ============================================================
# Helpers
# ============================================================
def dias_uteis_entre(d1, d2):
    if not d1 or not d2 or d2 < d1:
        return 0
    cont = 0
    cur = d1
    while cur <= d2:
        if cur.weekday() < 5:
            cont += 1
        cur += timedelta(days=1)
    return cont


def sla_info(dias):
    pct = min(100, int(dias / 7.0 * 100))
    if dias <= 2:
        return {"card_class": "", "bar_pct": pct, "bar_color": "#90A4AE",
                "badge_bg": "#f5f5f5", "badge_color": "#666",
                "label": f"⏱️ {dias}/7 dias úteis"}
    elif dias <= 4:
        return {"card_class": "sla-card-warning", "bar_pct": pct, "bar_color": "#FB8C00",
                "badge_bg": "#FFF3E0", "badge_color": "#E65100",
                "label": f"⏱️ {dias}/7 dias úteis"}
    else:
        return {"card_class": "sla-card-critical", "bar_pct": pct, "bar_color": "#E53935",
                "badge_bg": "#FFEBEE", "badge_color": "#C62828",
                "label": f"⏱️ {dias}/7 dias úteis"}


def fmt_data(d):
    return d.strftime("%d/%m/%Y") if d else "—"


def fmt_int(n):
    if n is None:
        return "—"
    return f"{n:,}".replace(",", ".")


def get_etapa_status(p, etapa):
    ini = getattr(p, etapa[2])
    ent = getattr(p, etapa[3])
    resp = getattr(p, etapa[4]) or ""
    if ent:
        return ("concluida", resp, ini, ent)
    if ini:
        return ("em_andamento", resp, ini, None)
    return ("pendente", resp, ini, ent)


def classificar(p, etapas_def):
    if p.FECHAR_SEV_DATA_ENTREGA:
        return "finalizado"
    if any(getattr(p, et[2]) for et in etapas_def):
        return "em_andamento"
    return "em_fila"


def progresso_total(p, etapas_def):
    """Progresso = etapas concluídas / total de etapas."""
    done = sum(1 for et in etapas_def if getattr(p, et[3]))
    total = len(etapas_def)
    pct = int(done / total * 100) if total else 0
    return done, total, pct


def ultima_etapa_concluida(p, etapas_def):
    """Retorna a última etapa do fluxo que está com data de entrega."""
    last = None
    for et in etapas_def:
        s, _, _, _ = get_etapa_status(p, et)
        if s == "concluida":
            last = et
    return last


def tipo_badge(t):
    return {"CARDAPIO": "badge-cardapio",
            "COTACAO COM PROVEDORES": "badge-cotacao",
            "DEMANDA PROJETIZADA": "badge-demanda"}.get(t, "badge-default")


def montar_tracker(p, etapas_def):
    tracker = []
    for et in etapas_def:
        s, _, _, _ = get_etapa_status(p, et)
        if s == "concluida":
            tracker.append({"icon": "✅", "css": "tracker-done", "label": et[5]})
        elif s == "em_andamento":
            tracker.append({"icon": "🔄", "css": "tracker-active", "label": et[5]})
        else:
            tracker.append({"icon": "·", "css": "tracker-pending", "label": et[5]})
    return tracker


# ============================================================
# Construtores de cards
# ============================================================
def montar_card_andamento(p, etapas_def, etapa, com_sla=False, com_tracker=False):
    """Card de etapa EM ANDAMENTO (data_inicio preenchida, data_entrega vazia)."""
    done, total, pct = progresso_total(p, etapas_def)
    _, resp, ini, ent = get_etapa_status(p, etapa)

    sla = None
    extra = ""
    if com_sla and ini:
        dias = dias_uteis_entre(ini, date.today())
        sla = sla_info(dias)
        extra = sla["card_class"]

    return {
        "id": p.ID,
        "modo": "andamento",
        "projeto": p.PROJETO or "",
        "codigo": p.CODIGO_CONSULTORIA or "N/A",
        "tipo": p.TIPO_PROJETO or "",
        "tipo_badge": tipo_badge(p.TIPO_PROJETO),
        "enderecos": fmt_int(p.TOTAL_ENDERECOS),
        "responsavel": resp,
        "data_inicio": fmt_data(ini),
        "data_entrega": fmt_data(ent),
        "progresso_pct": pct,
        "etapas_done": done,
        "etapas_total": total,
        "mesano": p.DATA_SOLICITACAO.strftime("%m/%Y") if p.DATA_SOLICITACAO else "",
        "sla": sla,
        "extra_class": extra,
        "is_finalizado": False,
        "is_em_fila": False,
        "tracker": montar_tracker(p, etapas_def) if com_tracker else None,
        "progresso_color": "#2e7d32" if pct >= 80 else "#1565c0",
        "aguardando": False,
    }


def montar_card_concluida_parada(p, etapas_def, etapa, com_tracker=False):
    """Card de etapa CONCLUÍDA mas projeto ainda aberto."""
    done, total, pct = progresso_total(p, etapas_def)
    _, resp, ini, ent = get_etapa_status(p, etapa)

    return {
        "id": p.ID,
        "modo": "concluida_parada",
        "projeto": p.PROJETO or "",
        "codigo": p.CODIGO_CONSULTORIA or "N/A",
        "tipo": p.TIPO_PROJETO or "",
        "tipo_badge": tipo_badge(p.TIPO_PROJETO),
        "enderecos": fmt_int(p.TOTAL_ENDERECOS),
        "responsavel": resp,
        "data_inicio": fmt_data(ini),
        "data_entrega": fmt_data(ent),
        "progresso_pct": pct,
        "etapas_done": done,
        "etapas_total": total,
        "mesano": p.DATA_SOLICITACAO.strftime("%m/%Y") if p.DATA_SOLICITACAO else "",
        "sla": None,
        "extra_class": "",
        "is_finalizado": False,
        "is_em_fila": False,
        "tracker": montar_tracker(p, etapas_def) if com_tracker else None,
        "progresso_color": "#2e7d32",
        "etapa_label": etapa[1],
    }


def montar_card_fila(p):
    return {
        "id": p.ID,
        "modo": "fila",
        "projeto": p.PROJETO or "",
        "codigo": p.CODIGO_CONSULTORIA or "N/A",
        "tipo": p.TIPO_PROJETO or "",
        "tipo_badge": tipo_badge(p.TIPO_PROJETO),
        "enderecos": fmt_int(p.TOTAL_ENDERECOS),
        "data_solicitacao": fmt_data(p.DATA_SOLICITACAO),
        "mesano": p.DATA_SOLICITACAO.strftime("%m/%Y") if p.DATA_SOLICITACAO else "",
        "responsavel": "",
        "is_finalizado": False,
        "is_em_fila": True,
        "extra_class": "",
    }


def montar_card_finalizado(p, etapas_def):
    timeline = []
    for et in etapas_def:
        s, resp, ini, ent = get_etapa_status(p, et)
        if s == "concluida":
            timeline.append({
                "label": et[1],
                "data_inicio": fmt_data(ini),
                "data_entrega": fmt_data(ent),
                "responsavel": resp,
            })
    return {
        "id": p.ID,
        "modo": "finalizado",
        "projeto": p.PROJETO or "",
        "codigo": p.CODIGO_CONSULTORIA or "N/A",
        "tipo": p.TIPO_PROJETO or "",
        "tipo_badge": tipo_badge(p.TIPO_PROJETO),
        "enderecos": fmt_int(p.TOTAL_ENDERECOS),
        "tempo_contrato": p.TEMPO_CONTRATO_MESES,
        "timeline": timeline,
        "mesano": p.DATA_SOLICITACAO.strftime("%m/%Y") if p.DATA_SOLICITACAO else "",
        "responsavel": "",
        "is_finalizado": True,
        "is_em_fila": False,
        "extra_class": "",
    }


def _col(tp, titulo, sub, border, count, cards, **extras):
    base = {"tipo": tp, "titulo": titulo, "subtitulo": sub,
            "border": border, "count": count, "cards": cards}
    base.update(extras)
    return base


def _distribuir_projeto(p, etapas_def, cols, map_etapa, com_sla=False, com_tracker=False):
    """Distribui um projeto em andamento nas colunas adequadas.
       Se nenhuma etapa estiver em andamento, fica parado na última concluída."""
    em_and = [et for et in etapas_def if get_etapa_status(p, et)[0] == "em_andamento"]
    if em_and:
        for et in em_and:
            cols[map_etapa[et[0]]].append(
                montar_card_andamento(p, etapas_def, et, com_sla=com_sla, com_tracker=com_tracker)
            )
    else:
        ult = ultima_etapa_concluida(p, etapas_def)
        if ult and ult[0] in map_etapa:
            cols[map_etapa[ult[0]]].append(
                montar_card_concluida_parada(p, etapas_def, ult, com_tracker=com_tracker)
            )


# ============================================================
# Builders dos 3 fluxos
# ============================================================
def _build_fluxo_cardapio(projs):
    cols = {k: [] for k in ["fila", "card", "prec", "cot3", "sol2k", "creg", "ccap", "sev", "fin"]}
    fc = ac = lc = 0
    map_etapa = {"cardapio": "card", "precificacao": "prec",
                 "cotar_terceiros": "cot3", "solucao_2km": "sol2k",
                 "consulta_regional": "creg", "consulta_capacity": "ccap",
                 "fechar_sev": "sev"}
    for p in projs:
        st = classificar(p, ETAPAS_CARDAPIO)
        if st == "finalizado":
            cols["fin"].append(montar_card_finalizado(p, ETAPAS_CARDAPIO)); fc += 1
        elif st == "em_fila":
            cols["fila"].append(montar_card_fila(p)); lc += 1
        else:
            ac += 1
            _distribuir_projeto(p, ETAPAS_CARDAPIO, cols, map_etapa, com_tracker=True)

    colunas = [
        _col("em_fila", "💤 Em Fila", "NÃO INICIADOS", "#90A4AE",
             len(cols["fila"]), cols["fila"], titulo_color="#78909C"),
        _col("etapa", "Cardápio", "ETAPA OBRIGATÓRIA", "#4C0000",
             len(cols["card"]), cols["card"]),
        _col("etapa", "Precificação", "Etapa Obrigatória", "#4C0000",
             len(cols["prec"]), cols["prec"]),
        {"tipo": "opt_group", "titulo": "⚡ Otimizações Paralelas",
         "sub_colunas": [
             _col("etapa", "Cotar Terceiros", "Otimização Paralela",
                  "#7A1A1A", len(cols["cot3"]), cols["cot3"]),
             _col("etapa", "Solução 2Km", "Otimização Paralela",
                  "#7A1A1A", len(cols["sol2k"]), cols["sol2k"]),
             _col("etapa", "Consulta Regional", "Otimização Paralela",
                  "#7A1A1A", len(cols["creg"]), cols["creg"]),
             _col("etapa", "Consulta Capacity", "Otimização Paralela",
                  "#7A1A1A", len(cols["ccap"]), cols["ccap"]),
         ]},
        _col("etapa", "Fechar SEV", "Etapa Obrigatória", "#4C0000",
             len(cols["sev"]), cols["sev"]),
        _col("finalizados", "✅ Finalizados", "PROJETO CONCLUÍDO",
             "#2e7d32", fc, cols["fin"], titulo_color="#2e7d32"),
    ]
    return {"codigo": "cardapio", "titulo": "Fluxo: Cardápio",
            "badge_count": len(projs), "colunas": colunas,
            "flow_steps": ["💤 Em Fila", "Cardápio", "Precificação",
                           "Otimizações Paralelas", "Fechar SEV", "✅ Finalizado"],
            "stats": {"fila": lc, "andamento": ac, "finalizado": fc}}


def _build_fluxo_simples(projs, etapas_def, titulo, codigo,
                         label_etapa1, sub_etapa1, sub_etapa2, com_sla=False):
    cols = {"fila": [], "et1": [], "et2": [], "fin": []}
    fc = ac = lc = 0
    map_etapa = {"cotar_terceiros": "et1", "fechar_sev": "et2"}

    for p in projs:
        st = classificar(p, etapas_def)
        if st == "finalizado":
            cols["fin"].append(montar_card_finalizado(p, etapas_def)); fc += 1
        elif st == "em_fila":
            cols["fila"].append(montar_card_fila(p)); lc += 1
        else:
            ac += 1
            _distribuir_projeto(p, etapas_def, cols, map_etapa, com_sla=com_sla)

    border1 = "#7A1A1A" if codigo == "demanda" else "#4C0000"
    colunas = [
        _col("em_fila", "💤 Em Fila", "NÃO INICIADOS", "#90A4AE",
             len(cols["fila"]), cols["fila"], titulo_color="#78909C"),
        _col("etapa", label_etapa1, sub_etapa1, border1,
             len(cols["et1"]), cols["et1"]),
        _col("etapa", "Fechar SEV", sub_etapa2, "#4C0000",
             len(cols["et2"]), cols["et2"]),
        _col("finalizados", "✅ Finalizados", "PROJETO CONCLUÍDO",
             "#2e7d32", fc, cols["fin"], titulo_color="#2e7d32"),
    ]
    return {"codigo": codigo, "titulo": titulo,
            "badge_count": len(projs), "colunas": colunas,
            "flow_steps": ["💤 Em Fila", label_etapa1, "Fechar SEV", "✅ Finalizado"],
            "stats": {"fila": lc, "andamento": ac, "finalizado": fc}}


# ============================================================
# VIEWS
# ============================================================
@permission_required("projetos_estrategicos", "view")
def projetos_estrategicos_view(request):
    todos = list(ProjetoEstrategico.objects.all().order_by("-DATA_SOLICITACAO", "-ID"))

    def _norm(t):
        return (t or "").strip().upper()

    cardapio_p = [p for p in todos if _norm(p.TIPO_PROJETO) == TIPO_CARDAPIO]
    demanda_p  = [p for p in todos if _norm(p.TIPO_PROJETO) == TIPO_DEMANDA]
    cotacao_p  = [p for p in todos if _norm(p.TIPO_PROJETO) == TIPO_COTACAO]

    orfaos = [p for p in todos
              if _norm(p.TIPO_PROJETO) not in (TIPO_CARDAPIO, TIPO_DEMANDA, TIPO_COTACAO)]
    if orfaos:
        cardapio_p = cardapio_p + orfaos

    f1 = _build_fluxo_cardapio(cardapio_p)
    f2 = _build_fluxo_simples(demanda_p, ETAPAS_DEMANDA,
                              "Fluxo: Demanda Projetizada", "demanda",
                              "Cotação com Provedor", "Etapa Opcional",
                              "Etapa Obrigatória")
    f3 = _build_fluxo_simples(cotacao_p, ETAPAS_COTACAO,
                              "Fluxo: Cotação com Provedores", "cotacao",
                              "Cotar Terceiros", "Etapa Única",
                              "Fechamento", com_sla=True)

    total = len(todos)
    finalizados = f1["stats"]["finalizado"] + f2["stats"]["finalizado"] + f3["stats"]["finalizado"]
    em_andam = f1["stats"]["andamento"] + f2["stats"]["andamento"] + f3["stats"]["andamento"]
    em_fila = f1["stats"]["fila"] + f2["stats"]["fila"] + f3["stats"]["fila"]

    campos_resp = [et[4] for et in ETAPAS_CARDAPIO]
    respset = set()
    for p in todos:
        for c in campos_resp:
            v = getattr(p, c, None)
            if v:
                respset.add(v.strip())
    responsaveis = sorted(respset)
    meses = sorted({p.DATA_SOLICITACAO.strftime("%m/%Y") for p in todos if p.DATA_SOLICITACAO}, reverse=True)

    def build_row(p):
        tipo_norm = _norm(p.TIPO_PROJETO)
        if tipo_norm == TIPO_DEMANDA:
            etapas_def = ETAPAS_DEMANDA
        elif tipo_norm == TIPO_COTACAO:
            etapas_def = ETAPAS_COTACAO
        else:
            etapas_def = ETAPAS_CARDAPIO
        done, total_et, pct = progresso_total(p, etapas_def)
        cells = {}
        for et in ETAPAS_CARDAPIO:
            s, r, i, e = get_etapa_status(p, et)
            cells[et[0]] = {"status": s, "responsavel": r,
                            "data_inicio": fmt_data(i), "data_entrega": fmt_data(e)}
        return {"id": p.ID,
                "projeto": p.PROJETO or "", "tipo": p.TIPO_PROJETO or "",
                "codigo": p.CODIGO_CONSULTORIA or "N/A",
                "circuitos": fmt_int(p.TOTAL_ENDERECOS),
                "progresso": pct, "etapas": cells,
                "mesano": p.DATA_SOLICITACAO.strftime("%m/%Y") if p.DATA_SOLICITACAO else "",
                "finalizado": bool(p.FECHAR_SEV_DATA_ENTREGA)}

    return render(request, "tabelas/projetos_estrategicos.html", {
        "kpis": {"total": total, "finalizados": finalizados,
                 "em_andamento": em_andam, "em_fila": em_fila},
        "fluxos": [f1, f2, f3],
        "responsaveis": responsaveis,
        "meses": meses,
        "tabela_projetos": [build_row(p) for p in todos],
        "data_atualizacao": date.today().strftime("%d/%m/%Y"),
        "interface": "projetos_estrategicos",
    })


# ============================================================
# CRUD
# ============================================================
@permission_required("projetos_estrategicos", "add")
def projeto_create(request):
    form = ProjetoEstrategicoForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        obj = form.save()
        messages.success(request, f"Projeto '{obj.PROJETO}' criado com sucesso!")
        return redirect("projetos_estrategicos")
    return render(request, "tabelas/projeto_form.html", {
        "form": form,
        "titulo": "Novo Projeto Estratégico",
        "acao": "Criar Projeto",
        "is_edit": False,
    })


@permission_required("projetos_estrategicos", "edit")
def projeto_update(request, pk):
    obj = get_object_or_404(ProjetoEstrategico, pk=pk)
    form = ProjetoEstrategicoForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Projeto '{obj.PROJETO}' atualizado com sucesso!")
        return redirect("projetos_estrategicos")
    return render(request, "tabelas/projeto_form.html", {
        "form": form,
        "titulo": f"Editar: {obj.PROJETO or '(sem nome)'}",
        "acao": "Salvar Alterações",
        "is_edit": True,
        "projeto": obj,
    })


@permission_required("projetos_estrategicos", "delete")
def projeto_delete(request, pk):
    obj = get_object_or_404(ProjetoEstrategico, pk=pk)
    if request.method == "POST":
        nome = obj.PROJETO or f"#{obj.ID}"
        obj.delete()
        messages.success(request, f"Projeto '{nome}' excluído com sucesso!")
        return redirect("projetos_estrategicos")
    return render(request, "tabelas/confirm_delete.html", {
        "objeto": obj,
        "tipo": "Projeto Estratégico",
        "descricao": obj.PROJETO or f"#{obj.ID}",
        "cancel_url": "projetos_estrategicos",
    })