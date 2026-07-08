from django.urls import path
from . import views

urlpatterns = [
    path("", views.home_view, name="painel_cortex_home"),
    path("<str:tipo>/", views.tabela_view, name="painel_cortex_tabela"),
    path("<str:tipo>/filtros/", views.filtros_api, name="painel_cortex_filtros"),
    path("<str:tipo>/exportar/", views.exportar_view, name="painel_cortex_exportar"),
]