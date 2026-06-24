from django.contrib import admin
from .models import Contato, CapacityFunil, CapacityFixa, CapacitySdhNet, CustoNfv

@admin.register(Contato)
class ContatoAdmin(admin.ModelAdmin):
    list_display = ("ID", "PROVEDOR", "CONTATO")
    search_fields = ("PROVEDOR", "CONTATO")

@admin.register(CapacityFunil)
class CapacityFunilAdmin(admin.ModelAdmin):
    list_display = ("SITE", "BANDA")
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False

@admin.register(CapacityFixa)
class CapacityFixaAdmin(admin.ModelAdmin):
    list_display = ("SIGLA_EMBRATEL", "UF", "FACILIDADE", "TECNOLOGIA", "TOTAL")
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False

@admin.register(CapacitySdhNet)
class CapacitySdhNetAdmin(admin.ModelAdmin):
    list_display = ("ESTACAO_ENTREGA", "NUVEM_ABORDADO", "REDE", "TECNOLOGIA", "CAPACITY_MB")
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False

@admin.register(CustoNfv)
class CustoNfvAdmin(admin.ModelAdmin):
    list_display = ("FACILIDADE", "NOVO_ACESSO_200M", "NOVO_ACESSO_500M", "NOVO_ACESSO_1G", "ACESSO_ABORDADO")
