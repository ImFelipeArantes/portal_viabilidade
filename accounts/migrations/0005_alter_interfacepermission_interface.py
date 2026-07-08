from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0004_alter_interfacepermission_interface'),
    ]

    operations = [
        migrations.AlterField(
            model_name='interfacepermission',
            name='interface',
            field=models.CharField(
                choices=[
                    ('contatos', 'Contatos'),
                    ('capacity_funil', 'Capacity Funil'),
                    ('capacity_fixa', 'Capacity Fixa'),
                    ('capacity_sdhnet', 'Capacity SDH/NET'),
                    ('custos_nfv', 'Custos Viabilidade'),
                    ('busca_inteligente', 'Busca Inteligente de Abordados'),
                    ('orcamento', 'Calculadora de Orçamento'),
                    ('projetos_estrategicos', 'Soluções Estratégicas'),
                    ('painel_cortex', 'Painel CORTEX'),
                ],
                max_length=50,
                verbose_name='Interface',
            ),
        ),
    ]