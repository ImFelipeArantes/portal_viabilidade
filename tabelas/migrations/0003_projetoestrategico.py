from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('tabelas', '0002_custodwdm_alter_capacityfixa_options_and_more'),
    ]

    operations = [
        migrations.CreateModel(
            name='ProjetoEstrategico',
            fields=[
                ('ID', models.BigAutoField(db_column='ID', primary_key=True, serialize=False)),
                ('PROJETO', models.CharField(blank=True, db_column='PROJETO', max_length=255, null=True, verbose_name='Projeto')),
                ('TIPO_PROJETO', models.CharField(blank=True, db_column='TIPO_PROJETO', max_length=100, null=True, verbose_name='Tipo de Projeto')),
                ('TOTAL_ENDERECOS', models.IntegerField(blank=True, db_column='TOTAL_ENDERECOS', null=True, verbose_name='Total de Endereços')),
                ('DATA_SOLICITACAO', models.DateField(blank=True, db_column='DATA_SOLICITACAO', null=True, verbose_name='Data Solicitação')),
                ('CODIGO_CONSULTORIA', models.CharField(blank=True, db_column='CODIGO_CONSULTORIA', max_length=100, null=True, verbose_name='Código Consultoria')),
                ('TEMPO_CONTRATO_MESES', models.IntegerField(blank=True, db_column='TEMPO_CONTRATO_MESES', null=True, verbose_name='Tempo Contrato (meses)')),
                ('CARDAPIO_DATA_INICIO', models.DateField(blank=True, db_column='CARDAPIO_DATA_INICIO', null=True)),
                ('CARDAPIO_DATA_ENTREGA', models.DateField(blank=True, db_column='CARDAPIO_DATA_ENTREGA', null=True)),
                ('CARDAPIO_RESPONSAVEL', models.CharField(blank=True, db_column='CARDAPIO_RESPONSAVEL', max_length=150, null=True)),
                ('PRECIFICACAO_DATA_INICIO', models.DateField(blank=True, db_column='PRECIFICACAO_DATA_INICIO', null=True)),
                ('PRECIFICACAO_DATA_ENTREGA', models.DateField(blank=True, db_column='PRECIFICACAO_DATA_ENTREGA', null=True)),
                ('PRECIFICACAO_RESPONSAVEL', models.CharField(blank=True, db_column='PRECIFICACAO_RESPONSAVEL', max_length=150, null=True)),
                ('OTIMIZACAO_1_COTAR_TERCEIROS_DATA_INICIO', models.DateField(blank=True, db_column='OTIMIZACAO_1_COTAR_TERCEIROS_DATA_INICIO', null=True)),
                ('OTIMIZACAO_1_COTAR_TERCEIROS_DATA_ENTREGA', models.DateField(blank=True, db_column='OTIMIZACAO_1_COTAR_TERCEIROS_DATA_ENTREGA', null=True)),
                ('OTIMIZACAO_1_COTAR_TERCEIROS_RESPONSAVEL', models.CharField(blank=True, db_column='OTIMIZACAO_1_COTAR_TERCEIROS_RESPONSAVEL', max_length=150, null=True)),
                ('OTIMIZACAO_1_1_PROJETO_SOLUCAO_2KM_DATA_INICIO', models.DateField(blank=True, db_column='OTIMIZACAO_1_1_PROJETO_SOLUCAO_2KM_DATA_INICIO', null=True)),
                ('OTIMIZACAO_1_1_PROJETO_SOLUCAO_2KM_DATA_ENTREGA', models.DateField(blank=True, db_column='OTIMIZACAO_1_1_PROJETO_SOLUCAO_2KM_DATA_ENTREGA', null=True)),
                ('OTIMIZACAO_1_1_PROJETO_SOLUCAO_2KM_RESPONSAVEL', models.CharField(blank=True, db_column='OTIMIZACAO_1_1_PROJETO_SOLUCAO_2KM_RESPONSAVEL', max_length=150, null=True)),
                ('OTIMIZACAO_2_CONSULTA_REGIONAL_DATA_INICIO', models.DateField(blank=True, db_column='OTIMIZACAO_2_CONSULTA_REGIONAL_DATA_INICIO', null=True)),
                ('OTIMIZACAO_2_CONSULTA_REGIONAL_DATA_ENTREGA', models.DateField(blank=True, db_column='OTIMIZACAO_2_CONSULTA_REGIONAL_DATA_ENTREGA', null=True)),
                ('OTIMIZACAO_2_CONSULTA_REGIONAL_RESPONSAVEL', models.CharField(blank=True, db_column='OTIMIZACAO_2_CONSULTA_REGIONAL_RESPONSAVEL', max_length=150, null=True)),
                ('OTIMIZACAO_2_1_CONSULTA_CAPACITY_DATA_INICIO', models.DateField(blank=True, db_column='OTIMIZACAO_2_1_CONSULTA_CAPACITY_DATA_INICIO', null=True)),
                ('OTIMIZACAO_2_1_CONSULTA_CAPACITY_DATA_ENTREGA', models.DateField(blank=True, db_column='OTIMIZACAO_2_1_CONSULTA_CAPACITY_DATA_ENTREGA', null=True)),
                ('OTIMIZACAO_2_1_CONSULTA_CAPACITY_RESPONSAVEL', models.CharField(blank=True, db_column='OTIMIZACAO_2_1_CONSULTA_CAPACITY_RESPONSAVEL', max_length=150, null=True)),
                ('FECHAR_SEV_DATA_INICIO', models.DateField(blank=True, db_column='FECHAR_SEV_DATA_INICIO', null=True)),
                ('FECHAR_SEV_DATA_ENTREGA', models.DateField(blank=True, db_column='FECHAR_SEV_DATA_ENTREGA', null=True)),
                ('FECHAR_SEV_RESPONSAVEL', models.CharField(blank=True, db_column='FECHAR_SEV_RESPONSAVEL', max_length=150, null=True)),
                ('CREATED_AT', models.DateTimeField(blank=True, db_column='CREATED_AT', null=True)),
            ],
            options={
                'verbose_name': 'Projeto Estratégico',
                'verbose_name_plural': 'Projetos Estratégicos',
                'db_table': 'PROJETOS_ESTRATEGICOS',
                'ordering': ['-DATA_SOLICITACAO', '-ID'],
                'managed': False,
            },
        ),
    ]