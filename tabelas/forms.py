from django import forms
from .models import Contato, CustoNfv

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
