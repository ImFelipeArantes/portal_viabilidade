from django.conf import settings
from django.db import models

# ===================================================================
# Quando DB_ENGINE=sqlite (modo offline), managed = True para que o
# Django crie as tabelas automaticamente via migrate.
# Quando DB_ENGINE=mysql  (rede da empresa), managed = False pois as
# tabelas ja existem no banco MySQL.
# ===================================================================
_MANAGED = getattr(settings, "USING_SQLITE", False)


class Contato(models.Model):
    ID = models.BigAutoField(db_column="ID", primary_key=True)
    PROVEDOR = models.TextField(db_column="PROVEDOR", blank=True, null=True, verbose_name="Provedor")
    CONTATO = models.TextField(db_column="CONTATO", blank=True, null=True, verbose_name="Contato")

    class Meta:
        managed = _MANAGED
        db_table = "contatos"
        verbose_name = "Contato"
        verbose_name_plural = "Contatos"

    def __str__(self):
        return f"{self.PROVEDOR or ''} - {self.CONTATO or ''}"


class CapacityFunil(models.Model):
    SITE = models.TextField(db_column="SITE", primary_key=True, verbose_name="Site")
    BANDA = models.FloatField(db_column="BANDA", blank=True, null=True, verbose_name="Banda")

    class Meta:
        managed = _MANAGED
        db_table = "capacity_funil"
        verbose_name = "Capacity Funil"
        verbose_name_plural = "Capacity Funil"

    def __str__(self):
        return f"{self.SITE} - {self.BANDA}"


class CapacityFixa(models.Model):
    SIGLA_EMBRATEL = models.TextField(db_column="SIGLA_EMBRATEL", primary_key=True, verbose_name="Sigla Embratel")
    SIGLA_LOC = models.TextField(db_column="SIGLA_LOC", blank=True, null=True, verbose_name="Sigla LOC")
    UF = models.TextField(db_column="UF", blank=True, null=True, verbose_name="UF")
    FACILIDADE = models.TextField(db_column="FACILIDADE", blank=True, null=True, verbose_name="Facilidade")
    TECNOLOGIA = models.TextField(db_column="TECNOLOGIA", blank=True, null=True, verbose_name="Tecnologia")
    TOTAL = models.FloatField(db_column="TOTAL", blank=True, null=True, verbose_name="Total")
    ESTACAO_BB = models.TextField(db_column="ESTACAO_BB", blank=True, null=True, verbose_name="Estacao BB")

    class Meta:
        managed = _MANAGED
        db_table = "capacity_fixa"
        verbose_name = "Capacity Fixa"
        verbose_name_plural = "Capacity Fixa"

    def __str__(self):
        return f"{self.SIGLA_EMBRATEL}"


class CapacitySdhNet(models.Model):
    NUVEM_ABORDADO = models.TextField(db_column="NUVEM_ABORDADO", verbose_name="Nuvem Abordado")
    ESTACAO_ENTREGA = models.TextField(db_column="ESTACAO_ENTREGA", primary_key=True, verbose_name="Estacao Entrega")
    NOME_NUVEM = models.TextField(db_column="NOME_NUVEM", blank=True, null=True, verbose_name="Nome Nuvem")
    REDE = models.TextField(db_column="REDE", blank=True, null=True, verbose_name="Rede")
    TECNOLOGIA = models.TextField(db_column="TECNOLOGIA", blank=True, null=True, verbose_name="Tecnologia")
    CAPACITY_MB = models.FloatField(db_column="CAPACITY_MB", blank=True, null=True, verbose_name="Capacity (MB)")
    CENTRO_ROTEAMENTO = models.TextField(db_column="CENTRO_ROTEAMENTO", blank=True, null=True, verbose_name="Centro Roteamento")

    class Meta:
        managed = _MANAGED
        db_table = "capacity_sdh_net"
        verbose_name = "Capacity SDH/NET"
        verbose_name_plural = "Capacity SDH/NET"

    def __str__(self):
        return f"{self.ESTACAO_ENTREGA}"


class CustoNfv(models.Model):
    FACILIDADE = models.TextField(db_column="FACILIDADE", primary_key=True, verbose_name="Facilidade")
    NOVO_ACESSO_200M = models.FloatField(db_column="NOVO_ACESSO_200M", blank=True, null=True, verbose_name="Novo Acesso 200M")
    NOVO_ACESSO_500M = models.FloatField(db_column="NOVO_ACESSO_500M", blank=True, null=True, verbose_name="Novo Acesso 500M")
    NOVO_ACESSO_1G = models.FloatField(db_column="NOVO_ACESSO_1G", blank=True, null=True, verbose_name="Novo Acesso 1G")
    ACESSO_ABORDADO = models.FloatField(db_column="ACESSO_ABORDADO", blank=True, null=True, verbose_name="Acesso Abordado")

    def save(self, *args, **kwargs):
        if self.FACILIDADE:
            self.FACILIDADE = self.FACILIDADE.strip().upper().replace(" ", "_")
        super().save(*args, **kwargs)

    @property
    def facilidade_limpa(self):
        return self.FACILIDADE.replace("_", " ") if self.FACILIDADE else ""

    class Meta:
        managed = _MANAGED
        db_table = "custos_nfv"
        verbose_name = "Custo NFV"
        verbose_name_plural = "Custos NFV"

    def __str__(self):
        return self.facilidade_limpa


class CustoDwdm(models.Model):
    CHAVE = models.CharField(db_column="CHAVE", max_length=100, primary_key=True, verbose_name="Chave")
    SERVICO = models.CharField(db_column="SERVICO", max_length=100, blank=True, null=True, verbose_name="Servico")
    CLASSIFICACAO = models.CharField(db_column="CLASSIFICACAO", max_length=100, blank=True, null=True, verbose_name="Classificacao")
    MEDIANA = models.FloatField(db_column="MEDIANA", blank=True, null=True, verbose_name="Mediana")

    class Meta:
        managed = _MANAGED
        db_table = "custos_dwdm"
        verbose_name = "Custo DWDM"
        verbose_name_plural = "Custos DWDM"

    def __str__(self):
        return f"{self.SERVICO} - {self.CLASSIFICACAO}"


# ===================================================================
# NOVO: ProjetoEstrategico - mapeia tabela PROJETOS_ESTRATEGICOS
# ===================================================================
class ProjetoEstrategico(models.Model):
    ID = models.BigAutoField(db_column="ID", primary_key=True)
    PROJETO = models.CharField(db_column="PROJETO", max_length=255, blank=True, null=True, verbose_name="Projeto")
    TIPO_PROJETO = models.CharField(db_column="TIPO_PROJETO", max_length=100, blank=True, null=True, verbose_name="Tipo de Projeto")
    TOTAL_ENDERECOS = models.IntegerField(db_column="TOTAL_ENDERECOS", blank=True, null=True, verbose_name="Total de Endereços")
    DATA_SOLICITACAO = models.DateField(db_column="DATA_SOLICITACAO", blank=True, null=True, verbose_name="Data Solicitação")
    CODIGO_CONSULTORIA = models.CharField(db_column="CODIGO_CONSULTORIA", max_length=100, blank=True, null=True, verbose_name="Código Consultoria")
    TEMPO_CONTRATO_MESES = models.IntegerField(db_column="TEMPO_CONTRATO_MESES", blank=True, null=True, verbose_name="Tempo Contrato (meses)")

    CARDAPIO_DATA_INICIO = models.DateField(db_column="CARDAPIO_DATA_INICIO", blank=True, null=True)
    CARDAPIO_DATA_ENTREGA = models.DateField(db_column="CARDAPIO_DATA_ENTREGA", blank=True, null=True)
    CARDAPIO_RESPONSAVEL = models.CharField(db_column="CARDAPIO_RESPONSAVEL", max_length=150, blank=True, null=True)

    PRECIFICACAO_DATA_INICIO = models.DateField(db_column="PRECIFICACAO_DATA_INICIO", blank=True, null=True)
    PRECIFICACAO_DATA_ENTREGA = models.DateField(db_column="PRECIFICACAO_DATA_ENTREGA", blank=True, null=True)
    PRECIFICACAO_RESPONSAVEL = models.CharField(db_column="PRECIFICACAO_RESPONSAVEL", max_length=150, blank=True, null=True)

    OTIMIZACAO_1_COTAR_TERCEIROS_DATA_INICIO = models.DateField(db_column="OTIMIZACAO_1_COTAR_TERCEIROS_DATA_INICIO", blank=True, null=True)
    OTIMIZACAO_1_COTAR_TERCEIROS_DATA_ENTREGA = models.DateField(db_column="OTIMIZACAO_1_COTAR_TERCEIROS_DATA_ENTREGA", blank=True, null=True)
    OTIMIZACAO_1_COTAR_TERCEIROS_RESPONSAVEL = models.CharField(db_column="OTIMIZACAO_1_COTAR_TERCEIROS_RESPONSAVEL", max_length=150, blank=True, null=True)

    OTIMIZACAO_1_1_PROJETO_SOLUCAO_2KM_DATA_INICIO = models.DateField(db_column="OTIMIZACAO_1_1_PROJETO_SOLUCAO_2KM_DATA_INICIO", blank=True, null=True)
    OTIMIZACAO_1_1_PROJETO_SOLUCAO_2KM_DATA_ENTREGA = models.DateField(db_column="OTIMIZACAO_1_1_PROJETO_SOLUCAO_2KM_DATA_ENTREGA", blank=True, null=True)
    OTIMIZACAO_1_1_PROJETO_SOLUCAO_2KM_RESPONSAVEL = models.CharField(db_column="OTIMIZACAO_1_1_PROJETO_SOLUCAO_2KM_RESPONSAVEL", max_length=150, blank=True, null=True)

    OTIMIZACAO_2_CONSULTA_REGIONAL_DATA_INICIO = models.DateField(db_column="OTIMIZACAO_2_CONSULTA_REGIONAL_DATA_INICIO", blank=True, null=True)
    OTIMIZACAO_2_CONSULTA_REGIONAL_DATA_ENTREGA = models.DateField(db_column="OTIMIZACAO_2_CONSULTA_REGIONAL_DATA_ENTREGA", blank=True, null=True)
    OTIMIZACAO_2_CONSULTA_REGIONAL_RESPONSAVEL = models.CharField(db_column="OTIMIZACAO_2_CONSULTA_REGIONAL_RESPONSAVEL", max_length=150, blank=True, null=True)

    OTIMIZACAO_2_1_CONSULTA_CAPACITY_DATA_INICIO = models.DateField(db_column="OTIMIZACAO_2_1_CONSULTA_CAPACITY_DATA_INICIO", blank=True, null=True)
    OTIMIZACAO_2_1_CONSULTA_CAPACITY_DATA_ENTREGA = models.DateField(db_column="OTIMIZACAO_2_1_CONSULTA_CAPACITY_DATA_ENTREGA", blank=True, null=True)
    OTIMIZACAO_2_1_CONSULTA_CAPACITY_RESPONSAVEL = models.CharField(db_column="OTIMIZACAO_2_1_CONSULTA_CAPACITY_RESPONSAVEL", max_length=150, blank=True, null=True)

    FECHAR_SEV_DATA_INICIO = models.DateField(db_column="FECHAR_SEV_DATA_INICIO", blank=True, null=True)
    FECHAR_SEV_DATA_ENTREGA = models.DateField(db_column="FECHAR_SEV_DATA_ENTREGA", blank=True, null=True)
    FECHAR_SEV_RESPONSAVEL = models.CharField(db_column="FECHAR_SEV_RESPONSAVEL", max_length=150, blank=True, null=True)

    CREATED_AT = models.DateTimeField(db_column="CREATED_AT", blank=True, null=True)

    class Meta:
        managed = _MANAGED
        db_table = "PROJETOS_ESTRATEGICOS"
        verbose_name = "Projeto Estratégico"
        verbose_name_plural = "Projetos Estratégicos"
        ordering = ["-DATA_SOLICITACAO", "-ID"]

    def __str__(self):
        return self.PROJETO or f"#{self.ID}"