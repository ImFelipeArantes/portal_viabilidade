from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.utils import timezone
from .managers import CustomUserManager


class CustomUser(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField("E-mail", unique=True)
    first_name = models.CharField("Nome", max_length=100)
    last_name = models.CharField("Sobrenome", max_length=100)
    is_active = models.BooleanField("Ativo", default=True)
    is_staff = models.BooleanField("Acesso ao admin", default=False)
    date_joined = models.DateTimeField("Data de cadastro", default=timezone.now)

    objects = CustomUserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    class Meta:
        verbose_name = "Usuario"
        verbose_name_plural = "Usuarios"
        ordering = ["first_name", "last_name"]

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

    @property
    def nome_completo(self):
        return f"{self.first_name} {self.last_name}"


INTERFACE_CHOICES = [
    ("contatos", "Contatos"),
    ("capacity_funil", "Capacity Funil"),
    ("capacity_fixa", "Capacity Fixa"),
    ("capacity_sdhnet", "Capacity SDH/NET"),
    ("custos_nfv", "Custos Viabilidade"),
    ("busca_inteligente", "Busca Inteligente de Abordados"),
    ("orcamento", "Calculadora de Orçamento"),
    ("projetos_estrategicos", "Soluções Estratégicas"),
    ("painel_cortex", "Painel CORTEX"),
]

INTERFACE_DICT = dict(INTERFACE_CHOICES)


class InterfacePermission(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name="interface_permissions")
    interface = models.CharField("Interface", max_length=50, choices=INTERFACE_CHOICES)
    can_view = models.BooleanField("Visualizar", default=False)
    can_add = models.BooleanField("Incluir", default=False)
    can_edit = models.BooleanField("Editar", default=False)
    can_delete = models.BooleanField("Excluir", default=False)
    can_export = models.BooleanField("Exportar", default=False)

    class Meta:
        verbose_name = "Permissao de Interface"
        verbose_name_plural = "Permissoes de Interface"
        unique_together = ("user", "interface")
        ordering = ["user", "interface"]

    def __str__(self):
        return f"{self.user} - {self.get_interface_display()}"