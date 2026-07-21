from django.urls import path
from . import views

urlpatterns = [
    path("", views.home_view, name="painel_cortex_home"),
    path("<str:tipo>/", views.tabela_view, name="painel_cortex_tabela"),
    path("<str:tipo>/snapshot.json", views.snapshot_view, name="painel_cortex_snapshot"),
    path("<str:tipo>/regenerar/", views.forcar_regeneracao_view, name="painel_cortex_regenerar"),
    path("<str:tipo>/exportar/", views.exportar_view, name="painel_cortex_exportar"),
]
