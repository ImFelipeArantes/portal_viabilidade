import csv
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import connections
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from accounts.decorators import permission_required
from .models import Contato, CapacityFunil, CapacityFixa, CapacitySdhNet, CustoNfv
from .forms import ContatoForm, CustoNfvForm

@login_required
def home(request):
    return render(request, "home.html")

@permission_required("contatos", "view")
def contatos_list(request):
    q = request.GET.get("q", "").strip()
    qs = Contato.objects.all().order_by("ID")
    if q:
        qs = qs.filter(Q(PROVEDOR__icontains=q) | Q(CONTATO__icontains=q))
    paginator = Paginator(qs, 20)
    page = paginator.get_page(request.GET.get("page"))
    return render(request, "tabelas/contato_list.html", {"registros": page, "q": q, "interface": "contatos"})

@permission_required("contatos", "add")
def contatos_create(request):
    form = ContatoForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Contato cadastrado com sucesso!")
        return redirect("contatos_list")
    return render(request, "tabelas/contato_form.html", {"form": form, "titulo": "Novo Contato", "acao": "Cadastrar", "cancel_url": "contatos_list"})

@permission_required("contatos", "edit")
def contatos_update(request, pk):
    obj = get_object_or_404(Contato, pk=pk)
    form = ContatoForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Contato atualizado com sucesso!")
        return redirect("contatos_list")
    return render(request, "tabelas/contato_form.html", {"form": form, "titulo": f"Editar Contato #{obj.ID}", "acao": "Salvar", "cancel_url": "contatos_list"})

@permission_required("contatos", "delete")
def contatos_delete(request, pk):
    obj = get_object_or_404(Contato, pk=pk)
    if request.method == "POST":
        obj.delete()
        messages.success(request, "Contato excluido com sucesso!")
        return redirect("contatos_list")
    return render(request, "tabelas/confirm_delete.html", {"objeto": obj, "tipo": "Contato", "descricao": obj.PROVEDOR, "cancel_url": "contatos_list"})

@permission_required("contatos", "export")
def contatos_export(request):
    response = HttpResponse(content_type="text/csv; charset=utf-8-sig")
    response["Content-Disposition"] = 'attachment; filename="contatos.csv"'
    writer = csv.writer(response, delimiter=";")
    writer.writerow(["ID", "Provedor", "Contato"])
    for c in Contato.objects.all().order_by("ID"):
        writer.writerow([c.ID, c.PROVEDOR, c.CONTATO])
    return response

@permission_required("capacity_funil", "view")
def capacity_funil_list(request):
    q = request.GET.get("q", "").strip()
    qs = CapacityFunil.objects.all().order_by("SITE")
    if q:
        qs = qs.filter(SITE__icontains=q)
    paginator = Paginator(qs, 20)
    page = paginator.get_page(request.GET.get("page"))
    return render(request, "tabelas/capacity_funil_list.html", {"registros": page, "q": q, "interface": "capacity_funil"})

@permission_required("capacity_funil", "export")
def capacity_funil_export(request):
    response = HttpResponse(content_type="text/csv; charset=utf-8-sig")
    response["Content-Disposition"] = 'attachment; filename="capacity_funil.csv"'
    writer = csv.writer(response, delimiter=";")
    writer.writerow(["Site", "Banda"])
    for r in CapacityFunil.objects.all().order_by("SITE"):
        writer.writerow([r.SITE, r.BANDA])
    return response

@permission_required("capacity_fixa", "view")
def capacity_fixa_list(request):
    q = request.GET.get("q", "").strip()
    qs = CapacityFixa.objects.all().order_by("SIGLA_EMBRATEL")
    if q:
        qs = qs.filter(SIGLA_EMBRATEL__icontains=q)
    paginator = Paginator(qs, 20)
    page = paginator.get_page(request.GET.get("page"))
    return render(request, "tabelas/capacity_fixa_list.html", {"registros": page, "q": q, "interface": "capacity_fixa"})

@permission_required("capacity_fixa", "export")
def capacity_fixa_export(request):
    response = HttpResponse(content_type="text/csv; charset=utf-8-sig")
    response["Content-Disposition"] = 'attachment; filename="capacity_fixa.csv"'
    writer = csv.writer(response, delimiter=";")
    writer.writerow(["Sigla Embratel", "Sigla LOC", "UF", "Facilidade", "Tecnologia", "Total", "Estacao BB"])
    for r in CapacityFixa.objects.all().order_by("SIGLA_EMBRATEL"):
        writer.writerow([r.SIGLA_EMBRATEL, r.SIGLA_LOC, r.UF, r.FACILIDADE, r.TECNOLOGIA, r.TOTAL, r.ESTACAO_BB])
    return response

@permission_required("capacity_sdhnet", "view")
def capacity_sdhnet_list(request):
    q = request.GET.get("q", "").strip()
    qs = CapacitySdhNet.objects.all().order_by("ESTACAO_ENTREGA")
    if q:
        qs = qs.filter(ESTACAO_ENTREGA__icontains=q)
    paginator = Paginator(qs, 20)
    page = paginator.get_page(request.GET.get("page"))
    return render(request, "tabelas/capacity_sdhnet_list.html", {"registros": page, "q": q, "interface": "capacity_sdhnet"})

@permission_required("capacity_sdhnet", "export")
def capacity_sdhnet_export(request):
    response = HttpResponse(content_type="text/csv; charset=utf-8-sig")
    response["Content-Disposition"] = 'attachment; filename="capacity_sdhnet.csv"'
    writer = csv.writer(response, delimiter=";")
    writer.writerow(["Nuvem Abordado", "Estacao Entrega", "Nome Nuvem", "Rede", "Tecnologia", "Capacity (MB)", "Centro Roteamento"])
    for r in CapacitySdhNet.objects.all().order_by("ESTACAO_ENTREGA"):
        writer.writerow([r.NUVEM_ABORDADO, r.ESTACAO_ENTREGA, r.NOME_NUVEM, r.REDE, r.TECNOLOGIA, r.CAPACITY_MB, r.CENTRO_ROTEAMENTO])
    return response

@permission_required("custos_nfv", "view")
def custos_nfv_list(request):
    q = request.GET.get("q", "").strip()
    qs = CustoNfv.objects.all().order_by("FACILIDADE")
    if q:
        qs = qs.filter(FACILIDADE__icontains=q.replace(" ", "_"))
    paginator = Paginator(qs, 20)
    page = paginator.get_page(request.GET.get("page"))
    return render(request, "tabelas/custo_nfv_list.html", {"registros": page, "q": q, "interface": "custos_nfv"})

@permission_required("custos_nfv", "add")
def custos_nfv_create(request):
    form = CustoNfvForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Facilidade cadastrada com sucesso!")
        return redirect("custos_nfv_list")
    return render(request, "tabelas/custo_nfv_form.html", {"form": form, "titulo": "Nova Facilidade", "acao": "Cadastrar", "cancel_url": "custos_nfv_list"})

@permission_required("custos_nfv", "edit")
def custos_nfv_update(request, pk):
    obj = get_object_or_404(CustoNfv, pk=pk)
    form = CustoNfvForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Facilidade atualizada com sucesso!")
        return redirect("custos_nfv_list")
    return render(request, "tabelas/custo_nfv_form.html", {"form": form, "titulo": f"Editar: {obj.facilidade_limpa}", "acao": "Salvar", "cancel_url": "custos_nfv_list"})

@permission_required("custos_nfv", "delete")
def custos_nfv_delete(request, pk):
    obj = get_object_or_404(CustoNfv, pk=pk)
    if request.method == "POST":
        obj.delete()
        messages.success(request, "Facilidade excluida com sucesso!")
        return redirect("custos_nfv_list")
    return render(request, "tabelas/confirm_delete.html", {"objeto": obj, "tipo": "Facilidade", "descricao": obj.facilidade_limpa, "cancel_url": "custos_nfv_list"})

@permission_required("custos_nfv", "export")
def custos_nfv_export(request):
    response = HttpResponse(content_type="text/csv; charset=utf-8-sig")
    response["Content-Disposition"] = 'attachment; filename="custos_nfv.csv"'
    writer = csv.writer(response, delimiter=";")
    writer.writerow(["Facilidade", "Novo Acesso 200M", "Novo Acesso 500M", "Novo Acesso 1G", "Acesso Abordado"])
    for r in CustoNfv.objects.all().order_by("FACILIDADE"):
        writer.writerow([r.facilidade_limpa, r.NOVO_ACESSO_200M, r.NOVO_ACESSO_500M, r.NOVO_ACESSO_1G, r.ACESSO_ABORDADO])
    return response

@permission_required("busca_inteligente", "view")
def busca_inteligente(request):
    resultado = None
    tipo_pesquisa = request.POST.get("tipo_pesquisa", "cep_num") if request.method == "POST" else "cep_num"
    if request.method == "POST":
        with connections["default"].cursor() as cursor:
            if tipo_pesquisa == "coordenadas":
                try:
                    lat = float(request.POST.get("latitude", "0").replace(",", "."))
                    lon = float(request.POST.get("longitude", "0").replace(",", "."))
                    margem = 0.00028
                    cursor.execute("""
                        SELECT * FROM base_ouro
                        WHERE CAST(REPLACE(latitude, ',', '.') AS DECIMAL(10,6)) BETWEEN %s AND %s
                          AND CAST(REPLACE(longitude, ',', '.') AS DECIMAL(10,6)) BETWEEN %s AND %s
                        LIMIT 1
                    """, [lat - margem, lat + margem, lon - margem, lon + margem])
                    row = cursor.fetchone()
                    if row:
                        columns = [col[0].lower() for col in cursor.description]
                        dados = dict(zip(columns, row))
                        resultado = {"base": "BASE OURO", "designacao": dados.get("designacao", "-"), "acesso": dados.get("acesso", "-"), "tecnologia": dados.get("tecnologia", "-")}
                except ValueError:
                    pass
            elif tipo_pesquisa == "cep_num":
                cep_num = request.POST.get("cep_num", "").strip()
                if cep_num:
                    cursor.execute("SELECT * FROM base_prata WHERE TRIM(CEP_NUM) = %s LIMIT 1", [cep_num])
                    row = cursor.fetchone()
                    if row:
                        columns = [col[0].lower() for col in cursor.description]
                        dados = dict(zip(columns, row))
                        resultado = {"base": "BASE PRATA", "designacao": dados.get("designacao", "-"), "acesso": dados.get("acesso", "-"), "tecnologia": dados.get("tecnologia", "-")}
    return render(request, "tabelas/busca_inteligente.html", {
        "resultado": resultado, "tipo_pesquisa": tipo_pesquisa,
        "cep_num": request.POST.get("cep_num", ""), "latitude": request.POST.get("latitude", ""),
        "longitude": request.POST.get("longitude", ""), "interface": "busca_inteligente",
    })
