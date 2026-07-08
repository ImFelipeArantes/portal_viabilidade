from django import forms
from .models import Contato, CustoNfv, ProjetoEstrategico


class ContatoForm(forms.ModelForm):
    class Meta:
        model = Contato
        fields = ["PROVEDOR", "CONTATO"]
        widgets = {
            "PROVEDOR": forms.Textarea(attrs={"class": "form-input", "rows": 2, "placeholder": "Informe o provedor"}),
            "CONTATO": forms.Textarea(attrs={"class": "form-input", "rows": 3, "placeholder": "Informe o contato"}),
        }


class CustoNfvForm(forms.ModelForm):
    class Meta:
        model = CustoNfv
        fields = "__all__"
        widgets = {
            "FACILIDADE": forms.TextInput(attrs={"class": "form-input", "placeholder": "Ex: FO EDD ETH"}),
            "NOVO_ACESSO_200M": forms.NumberInput(attrs={"class": "form-input", "placeholder": "Custo ate 200M", "step": "0.01"}),
            "NOVO_ACESSO_500M": forms.NumberInput(attrs={"class": "form-input", "placeholder": "Custo ate 500M", "step": "0.01"}),
            "NOVO_ACESSO_1G": forms.NumberInput(attrs={"class": "form-input", "placeholder": "Custo ate 1G", "step": "0.01"}),
            "ACESSO_ABORDADO": forms.NumberInput(attrs={"class": "form-input", "placeholder": "Custo acesso abordado", "step": "0.01"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields["FACILIDADE"].disabled = True


# ============================================================
# Helper: campo de data que funciona com <input type="date">
# (renderiza em ISO YYYY-MM-DD e aceita ambos os formatos)
# ============================================================
class ISODateField(forms.DateField):
    widget = forms.DateInput(
        attrs={"class": "form-input", "type": "date"},
        format="%Y-%m-%d",
    )
    input_formats = ["%Y-%m-%d", "%d/%m/%Y"]


# ============================================================
# Formulário Projeto Estratégico
# ============================================================
class ProjetoEstrategicoForm(forms.ModelForm):
    TIPO_CHOICES = [
        ("", "--- Selecione ---"),
        ("CARDAPIO", "Cardápio"),
        ("DEMANDA PROJETIZADA", "Demanda Projetizada"),
        ("COTACAO COM PROVEDORES", "Cotação com Provedores"),
    ]

    TIPO_PROJETO = forms.ChoiceField(
        choices=TIPO_CHOICES,
        widget=forms.Select(attrs={"class": "form-input"}),
        label="Tipo de Projeto",
    )

    # Sobrescreve todos os campos de data para usar ISODateField
    DATA_SOLICITACAO = ISODateField(required=False, label="Data Solicitação")

    CARDAPIO_DATA_INICIO = ISODateField(required=False)
    CARDAPIO_DATA_ENTREGA = ISODateField(required=False)

    PRECIFICACAO_DATA_INICIO = ISODateField(required=False)
    PRECIFICACAO_DATA_ENTREGA = ISODateField(required=False)

    OTIMIZACAO_1_COTAR_TERCEIROS_DATA_INICIO = ISODateField(required=False)
    OTIMIZACAO_1_COTAR_TERCEIROS_DATA_ENTREGA = ISODateField(required=False)

    OTIMIZACAO_1_1_PROJETO_SOLUCAO_2KM_DATA_INICIO = ISODateField(required=False)
    OTIMIZACAO_1_1_PROJETO_SOLUCAO_2KM_DATA_ENTREGA = ISODateField(required=False)

    OTIMIZACAO_2_CONSULTA_REGIONAL_DATA_INICIO = ISODateField(required=False)
    OTIMIZACAO_2_CONSULTA_REGIONAL_DATA_ENTREGA = ISODateField(required=False)

    OTIMIZACAO_2_1_CONSULTA_CAPACITY_DATA_INICIO = ISODateField(required=False)
    OTIMIZACAO_2_1_CONSULTA_CAPACITY_DATA_ENTREGA = ISODateField(required=False)

    FECHAR_SEV_DATA_INICIO = ISODateField(required=False)
    FECHAR_SEV_DATA_ENTREGA = ISODateField(required=False)

    class Meta:
        model = ProjetoEstrategico
        exclude = ["CREATED_AT"]
        widgets = {
            "PROJETO": forms.TextInput(attrs={"class": "form-input", "placeholder": "Nome do projeto/cliente"}),
            "TOTAL_ENDERECOS": forms.NumberInput(attrs={"class": "form-input", "placeholder": "Ex: 1188", "min": 0}),
            "CODIGO_CONSULTORIA": forms.TextInput(attrs={"class": "form-input", "placeholder": "Ex: 202606480"}),
            "TEMPO_CONTRATO_MESES": forms.NumberInput(attrs={"class": "form-input", "placeholder": "Ex: 24", "min": 0}),

            "CARDAPIO_RESPONSAVEL": forms.TextInput(attrs={"class": "form-input", "placeholder": "Nome do responsável"}),
            "PRECIFICACAO_RESPONSAVEL": forms.TextInput(attrs={"class": "form-input", "placeholder": "Nome do responsável"}),
            "OTIMIZACAO_1_COTAR_TERCEIROS_RESPONSAVEL": forms.TextInput(attrs={"class": "form-input", "placeholder": "Nome do responsável"}),
            "OTIMIZACAO_1_1_PROJETO_SOLUCAO_2KM_RESPONSAVEL": forms.TextInput(attrs={"class": "form-input", "placeholder": "Nome do responsável"}),
            "OTIMIZACAO_2_CONSULTA_REGIONAL_RESPONSAVEL": forms.TextInput(attrs={"class": "form-input", "placeholder": "Nome do responsável"}),
            "OTIMIZACAO_2_1_CONSULTA_CAPACITY_RESPONSAVEL": forms.TextInput(attrs={"class": "form-input", "placeholder": "Nome do responsável"}),
            "FECHAR_SEV_RESPONSAVEL": forms.TextInput(attrs={"class": "form-input", "placeholder": "Nome do responsável"}),
        }

    def clean_TIPO_PROJETO(self):
        valor = self.cleaned_data.get("TIPO_PROJETO", "")
        return valor.strip().upper() if valor else valor

    def clean(self):
        cleaned = super().clean()
        pares = [
            ("CARDAPIO_DATA_INICIO", "CARDAPIO_DATA_ENTREGA", "Cardápio"),
            ("PRECIFICACAO_DATA_INICIO", "PRECIFICACAO_DATA_ENTREGA", "Precificação"),
            ("OTIMIZACAO_1_COTAR_TERCEIROS_DATA_INICIO", "OTIMIZACAO_1_COTAR_TERCEIROS_DATA_ENTREGA", "Cotar Terceiros"),
            ("OTIMIZACAO_1_1_PROJETO_SOLUCAO_2KM_DATA_INICIO", "OTIMIZACAO_1_1_PROJETO_SOLUCAO_2KM_DATA_ENTREGA", "Solução 2Km"),
            ("OTIMIZACAO_2_CONSULTA_REGIONAL_DATA_INICIO", "OTIMIZACAO_2_CONSULTA_REGIONAL_DATA_ENTREGA", "Consulta Regional"),
            ("OTIMIZACAO_2_1_CONSULTA_CAPACITY_DATA_INICIO", "OTIMIZACAO_2_1_CONSULTA_CAPACITY_DATA_ENTREGA", "Consulta Capacity"),
            ("FECHAR_SEV_DATA_INICIO", "FECHAR_SEV_DATA_ENTREGA", "Fechar SEV"),
        ]
        for ini, ent, label in pares:
            d1 = cleaned.get(ini)
            d2 = cleaned.get(ent)
            if d1 and d2 and d2 < d1:
                self.add_error(ent, f"Data de entrega de '{label}' não pode ser anterior à data de início.")
        return cleaned