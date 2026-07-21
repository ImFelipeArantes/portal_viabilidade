"""
Management command para gerar os snapshots JSON do Painel CORTEX manualmente.

Uso:
    python manage.py gerar_snapshot_cortex              # gera todos os tipos
    python manage.py gerar_snapshot_cortex dedicada     # apenas um tipo
    python manage.py gerar_snapshot_cortex --verbose

O agendamento diário é feito automaticamente pelo APScheduler embutido
(veja painel_cortex/apps.py). Este comando é útil para:
  - Testar a geração manualmente
  - Forçar regeneração fora do horário agendado
  - Popular o snapshot inicial em deploys
"""
import time
from django.core.management.base import BaseCommand, CommandError

from painel_cortex.services import TIPOS_CONFIG, gerar_snapshot_seguro


class Command(BaseCommand):
    help = "Gera os snapshots JSON (gzipados) das tabelas do Painel CORTEX."

    def add_arguments(self, parser):
        parser.add_argument(
            "tipos", nargs="*",
            help=f"Tipos a gerar. Vazio = todos. Válidos: {list(TIPOS_CONFIG.keys())}",
        )
        parser.add_argument("-v", "--verbose", action="store_true")

    def handle(self, *args, **options):
        tipos = options["tipos"] or list(TIPOS_CONFIG.keys())
        invalidos = [t for t in tipos if t not in TIPOS_CONFIG]
        if invalidos:
            raise CommandError(
                f"Tipos inválidos: {invalidos}. Válidos: {list(TIPOS_CONFIG.keys())}"
            )

        self.stdout.write(self.style.MIGRATE_HEADING(
            f"Gerando snapshots CORTEX: {tipos}"
        ))

        inicio_total = time.time()
        for tipo in tipos:
            t0 = time.time()
            try:
                result = gerar_snapshot_seguro(tipo)
                dur = time.time() - t0

                if result.get("skipped"):
                    self.stdout.write(self.style.WARNING(
                        f"  ⏭  {tipo:<12} PULADO ({result.get('reason')})"
                    ))
                    continue

                info = result.get("manifest") or {}
                size_kb = info.get("size_bytes", 0) / 1024.0
                self.stdout.write(self.style.SUCCESS(
                    f"  ✅ {tipo:<12} "
                    f"{info.get('total_registros', 0):>7} registros | "
                    f"{size_kb:>8.1f} KB (gz) | "
                    f"{dur:>5.2f}s"
                ))
                if options["verbose"]:
                    self.stdout.write(f"     gerado em: {info.get('generated_at')}")
            except Exception as e:
                self.stdout.write(self.style.ERROR(
                    f"  ❌ {tipo:<12} FALHOU: {e}"
                ))

        dur_total = time.time() - inicio_total
        self.stdout.write(self.style.MIGRATE_HEADING(
            f"Concluído em {dur_total:.2f}s"
        ))
