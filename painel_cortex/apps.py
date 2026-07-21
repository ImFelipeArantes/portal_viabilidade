"""
Painel CORTEX - AppConfig com scheduler embutido + PRINTS VISÍVEIS.
"""
import os
import sys
from django.apps import AppConfig
from django.conf import settings


def _log(msg):
    """Log direto no stdout — sempre visível no terminal."""
    print(f"[CORTEX] {msg}", flush=True)


class PainelCortexConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "painel_cortex"

    def ready(self):
        # ------------------------------------------------------------
        # Guardas anti-duplicação
        # ------------------------------------------------------------
        if os.environ.get("CORTEX_SCHEDULER", "on").lower() == "off":
            _log("Scheduler DESATIVADO por env var CORTEX_SCHEDULER=off")
            return

        comandos_ignorar = {
            "makemigrations", "migrate", "collectstatic", "shell",
            "createsuperuser", "test", "dumpdata", "loaddata",
            "criar_admin", "gerar_snapshot_cortex", "check",
        }
        if any(cmd in sys.argv for cmd in comandos_ignorar):
            _log(f"Comando '{sys.argv}' está na lista de ignorados — scheduler não inicia.")
            return

        # runserver dispara ready() 2x (autoreloader) — só inicia no processo main
        if "runserver" in sys.argv and os.environ.get("RUN_MAIN") != "true":
            _log("runserver: processo pai do autoreloader — aguardando processo filho...")
            return

        try:
            self._iniciar_scheduler()
        except Exception as e:
            _log(f"❌ Falha ao iniciar scheduler: {e}")
            import traceback
            traceback.print_exc()

    def _iniciar_scheduler(self):
        try:
            from apscheduler.schedulers.background import BackgroundScheduler
            from apscheduler.triggers.cron import CronTrigger
        except ImportError:
            _log("⚠️  APScheduler NÃO instalado. Rode: pip install APScheduler>=3.10")
            _log("    O sistema ainda funciona via Stale-While-Revalidate, mas sem agendamento automático.")
            return

        from painel_cortex.services import gerar_todos_snapshots

        hora = getattr(settings, "CORTEX_SNAPSHOT_HORA", 5)
        minuto = getattr(settings, "CORTEX_SNAPSHOT_MINUTO", 30)
        tz = getattr(settings, "TIME_ZONE", "America/Sao_Paulo")

        scheduler = BackgroundScheduler(timezone=tz, daemon=True)

        # ---- Job diário
        scheduler.add_job(
            gerar_todos_snapshots,
            trigger=CronTrigger(hour=hora, minute=minuto, timezone=tz),
            id="cortex_snapshot_diario",
            name="Painel CORTEX - Snapshot diario",
            max_instances=1,
            coalesce=True,
            misfire_grace_time=3600,
            replace_existing=True,
        )

        # ---- Job de inicialização (30s após boot)
        from datetime import datetime, timedelta
        scheduler.add_job(
            _gerar_se_necessario_no_boot,
            trigger="date",
            run_date=datetime.now() + timedelta(seconds=30),
            id="cortex_snapshot_boot",
            name="Painel CORTEX - Verificacao no boot",
            replace_existing=True,
        )

        scheduler.start()
        _log("═══════════════════════════════════════════════════════")
        _log(f"✅ SCHEDULER INICIADO com sucesso!")
        _log(f"   Snapshot diario agendado para {hora:02d}:{minuto:02d} ({tz})")
        _log(f"   Verificacao de boot em ~30s (se snapshot ausente/velho, regenera)")
        _log("═══════════════════════════════════════════════════════")

        # Shutdown limpo
        import atexit
        atexit.register(lambda: scheduler.shutdown(wait=False))


def _gerar_se_necessario_no_boot():
    """Ao subir o servidor: se algum snapshot está ausente ou > 24h, regenera todos."""
    from datetime import datetime, timedelta
    from painel_cortex.services import TIPOS_CONFIG, snapshot_info, gerar_todos_snapshots

    _log("═══ VERIFICAÇÃO DE BOOT (30s após subir) ═══")
    precisa = False
    agora = datetime.now()
    for tipo in TIPOS_CONFIG:
        _, mtime = snapshot_info(tipo)
        if mtime is None:
            _log(f"  {tipo}: ausente → precisa regenerar")
            precisa = True
        elif (agora - mtime) > timedelta(hours=24):
            idade = agora - mtime
            _log(f"  {tipo}: velho ({idade}) → precisa regenerar")
            precisa = True
        else:
            _log(f"  {tipo}: OK (gerado em {mtime.strftime('%d/%m/%Y %H:%M:%S')})")

    if precisa:
        _log("Regenerando snapshots ausentes/velhos...")
        gerar_todos_snapshots()
    else:
        _log("✅ Todos os snapshots estão OK. Nada a fazer.")
