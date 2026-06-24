from django import forms
from .models import CustomUser

class LoginForm(forms.Form):
    email = forms.EmailField(
        label="E-mail",
        widget=forms.EmailInput(attrs={"class": "form-input", "placeholder": "seu.email@claro.com.br", "autofocus": True}),
    )
    password = forms.CharField(
        label="Senha",
        widget=forms.PasswordInput(attrs={"class": "form-input", "placeholder": "Sua senha"}),
    )

class UserCreateForm(forms.ModelForm):
    password = forms.CharField(label="Senha inicial", widget=forms.PasswordInput(attrs={"class": "form-input"}))
    password_confirm = forms.CharField(label="Confirmar senha", widget=forms.PasswordInput(attrs={"class": "form-input"}))

    class Meta:
        model = CustomUser
        fields = ["email", "first_name", "last_name", "is_active"]
        widgets = {
            "email": forms.EmailInput(attrs={"class": "form-input", "placeholder": "usuario@claro.com.br"}),
            "first_name": forms.TextInput(attrs={"class": "form-input", "placeholder": "Nome"}),
            "last_name": forms.TextInput(attrs={"class": "form-input", "placeholder": "Sobrenome"}),
        }

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("password") and cleaned.get("password_confirm"):
            if cleaned["password"] != cleaned["password_confirm"]:
                self.add_error("password_confirm", "As senhas nao coincidem.")
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user

class UserEditForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ["email", "first_name", "last_name", "is_active"]
        widgets = {
            "email": forms.EmailInput(attrs={"class": "form-input"}),
            "first_name": forms.TextInput(attrs={"class": "form-input"}),
            "last_name": forms.TextInput(attrs={"class": "form-input"}),
        }

class ChangePasswordForm(forms.Form):
    current_password = forms.CharField(label="Senha atual", widget=forms.PasswordInput(attrs={"class": "form-input"}))
    new_password = forms.CharField(label="Nova senha", widget=forms.PasswordInput(attrs={"class": "form-input"}))
    new_password_confirm = forms.CharField(label="Confirmar nova senha", widget=forms.PasswordInput(attrs={"class": "form-input"}))

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("new_password") and cleaned.get("new_password_confirm"):
            if cleaned["new_password"] != cleaned["new_password_confirm"]:
                self.add_error("new_password_confirm", "As senhas nao coincidem.")
        return cleaned

class AdminResetPasswordForm(forms.Form):
    new_password = forms.CharField(label="Nova senha", widget=forms.PasswordInput(attrs={"class": "form-input"}))
    new_password_confirm = forms.CharField(label="Confirmar nova senha", widget=forms.PasswordInput(attrs={"class": "form-input"}))

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("new_password") and cleaned.get("new_password_confirm"):
            if cleaned["new_password"] != cleaned["new_password_confirm"]:
                self.add_error("new_password_confirm", "As senhas nao coincidem.")
        return cleaned
