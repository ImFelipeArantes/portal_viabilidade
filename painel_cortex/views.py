"""
Painel CORTEX - Views com LOGS VISÍVEIS de cache HIT/MISS/STALE.
"""
import hashlib
import sys
from datetime import datetime, timedelta

from django.http import JsonResponse, HttpResponseNotModified, FileResponse
from django.shortcuts import render, redirect
from django.contrib import messages
from django.views.decorators.http import require_GET, require_POST

from accounts.decorators import permission_required
from .services import (
    TIPOS_CONFIG, get_config,
    gerar_snapshot_seguro, snapshot_path, snapshot_info,
    disparar_regeneracao_background,
    exportar_csv_from_snapshot,
)


def _log(msg):
    """Log direto no stdout — aparece SEMPRE no terminal."""
    print(f"[CORTEX] {msg}", flush=True)


SNAPSHOT_MAX_AGE_SECONDS = 60 * 60 * 24  # 24h


# ============================================================
# HELPER: checa permissão sem depender de filtro custom
# ============================================================
def _pode_editar_cortex(user):
    """Verifica permissao 'edit' na interface 'painel_cortex' de forma defensiva."""
    if not user or not user.is_authenticated:
        return False
    if getattr(user, "is_superuser", False):
        return True
    if getattr(user, "is_master", False):
        return True
    try:
        from accounts.models import InterfacePermission
        return InterfacePermission.objects.filter(
            user=user, interface="painel_cortex", can_edit=True
        ).exists()
    except Exception:
        pass
    for attr in ("has_interface_permission", "can_edit_interface", "tem_permissao"):
        method = getattr(user, attr, None)
        if callable(method):
            try:
                return bool(method("painel_cortex", "edit"))
            except Exception:
                pass
    return False


@permission_required("painel_cortex", "view")
def home_view(request):
    return render(request, "painel_cortex/home.html", {
        "tipos": [
            {"codigo": "dedicada",  **TIPOS_CONFIG["dedicada"]},
            {"codigo": "internet",  **TIPOS_CONFIG["internet"]},
            {"codigo": "last_mile", **TIPOS_CONFIG["last_mile"]},
        ],
        "interface": "painel_cortex",
    })


@permission_required("painel_cortex", "view")
def tabela_view(request, tipo):
    cfg = get_config(tipo)
    if not cfg:
        messages.error(request, "Tipo de visualizacao invalido.")
        return redirect("painel_cortex_home")

    _, mtime = snapshot_info(tipo)
    return render(request, "painel_cortex/tabela.html", {
        "tipo": tipo,
        "cfg": cfg,
        "snapshot_mtime": mtime.isoformat() if mtime else None,
        "can_edit_cortex": _pode_editar_cortex(request.user),
        "interface": "painel_cortex",
    })


@require_GET
@permission_required("painel_cortex", "view")
def snapshot_view(request, tipo):
    """Serve o snapshot com Stale-While-Revalidate + log detalhado."""
    cfg = get_config(tipo)
    if not cfg:
        return JsonResponse({"error": "tipo invalido"}, status=400)

    path, mtime = snapshot_info(tipo)
    client_etag = request.META.get("HTTP_IF_NONE_MATCH", "")

    # ------------------------------------------------------------------
    # CASO 1: nunca foi gerado → gera sincronamente
    # ------------------------------------------------------------------
    if mtime is None:
        _log(f"snapshot_view({tipo}) → 🆕 MISS COMPLETO — gerando sincronamente...")
        try:
            gerar_snapshot_seguro(tipo)
            path, mtime = snapshot_info(tipo)
            if mtime is None:
                return JsonResponse({"error": "snapshot indisponivel"}, status=503)
        except Exception as e:
            _log(f"snapshot_view({tipo}) → ❌ ERRO na geração: {e}")
            return JsonResponse(
                {"error": "falha ao gerar snapshot", "detail": str(e)},
                status=500,
            )

    # ------------------------------------------------------------------
    # CASO 2: venceu → SWR (serve antigo + regenera background)
    # ------------------------------------------------------------------
    idade = datetime.now() - mtime
    if idade > timedelta(seconds=SNAPSHOT_MAX_AGE_SECONDS):
        _log(f"snapshot_view({tipo}) → ⏰ STALE (idade: {idade}) — disparando regeneração background")
        disparar_regeneracao_background(tipo)

    # ------------------------------------------------------------------
    # ETag + 304
    # ------------------------------------------------------------------
    stat = path.stat()
    etag_raw = f"{tipo}-{int(stat.st_mtime)}-{stat.st_size}"
    etag = 'W/"' + hashlib.md5(etag_raw.encode()).hexdigest() + '"'
    last_modified_http = mtime.strftime("%a, %d %b %Y %H:%M:%S GMT")

    if client_etag == etag:
        _log(f"snapshot_view({tipo}) → ✅ 304 NOT MODIFIED (cache HIT — 0 bytes transferidos)")
        resp = HttpResponseNotModified()
        resp["ETag"] = etag
        resp["Last-Modified"] = last_modified_http
        resp["Cache-Control"] = "private, max-age=300, must-revalidate"
        return resp

    # ------------------------------------------------------------------
    # 200 OK — envia o arquivo gzipado
    # ------------------------------------------------------------------
    size_mb = stat.st_size / 1024 / 1024
    if client_etag:
        _log(f"snapshot_view({tipo}) → 📥 200 OK (ETag diferente — enviando {size_mb:.2f} MB)")
    else:
        _log(f"snapshot_view({tipo}) → 📥 200 OK (primeira visita — enviando {size_mb:.2f} MB)")

    resp = FileResponse(open(path, "rb"), content_type="application/json")
    resp["Content-Encoding"] = "gzip"
    resp["Content-Length"] = str(stat.st_size)
    resp["ETag"] = etag
    resp["Last-Modified"] = last_modified_http
    resp["Cache-Control"] = "private, max-age=300, must-revalidate"
    resp["Vary"] = "Cookie"
    resp["X-Snapshot-Generated-At"] = mtime.isoformat()
    resp["X-Snapshot-Age-Seconds"] = str(int(idade.total_seconds()))
    return resp


@permission_required("painel_cortex", "view")
def exportar_view(request, tipo):
    cfg = get_config(tipo)
    if not cfg:
        messages.error(request, "Tipo de visualizacao invalido.")
        return redirect("painel_cortex_home")
    return exportar_csv_from_snapshot(tipo)


@require_POST
@permission_required("painel_cortex", "edit")
def forcar_regeneracao_view(request, tipo):
    cfg = get_config(tipo)
    if not cfg:
        return JsonResponse({"error": "tipo invalido"}, status=400)
    _log(f"⚡ Regeneração MANUAL solicitada para {tipo} por {request.user}")
    disparado = disparar_regeneracao_background(tipo)
    return JsonResponse({
        "ok": True,
        "tipo": tipo,
        "disparado": disparado,
        "mensagem": "Regeneracao iniciada em background." if disparado
                    else "Ja havia uma regeneracao em andamento.",
    })
