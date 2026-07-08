from django.urls import path
from . import views
from .orcamento_views import orcamento_view
from .projetos_views import (
    projetos_estrategicos_view,
    projeto_create,
    projeto_update,
    projeto_delete,
)

urlpatterns = [
    path("", views.home, name="home"),

    path("contatos/", views.contatos_list, name="contatos_list"),
    path("contatos/novo/", views.contatos_create, name="contatos_create"),
    path("contatos/<int:pk>/editar/", views.contatos_update, name="contatos_update"),
    path("contatos/<int:pk>/excluir/", views.contatos_delete, name="contatos_delete"),
    path("contatos/exportar/", views.contatos_export, name="contatos_export"),

    path("capacity-funil/", views.capacity_funil_list, name="capacity_funil_list"),
    path("capacity-funil/exportar/", views.capacity_funil_export, name="capacity_funil_export"),

    path("capacity-fixa/", views.capacity_fixa_list, name="capacity_fixa_list"),
    path("capacity-fixa/exportar/", views.capacity_fixa_export, name="capacity_fixa_export"),

    path("capacity-sdhnet/", views.capacity_sdhnet_list, name="capacity_sdhnet_list"),
    path("capacity-sdhnet/exportar/", views.capacity_sdhnet_export, name="capacity_sdhnet_export"),

    path("custos-nfv/", views.custos_nfv_list, name="custos_nfv_list"),
    path("custos-nfv/novo/", views.custos_nfv_create, name="custos_nfv_create"),
    path("custos-nfv/<str:pk>/editar/", views.custos_nfv_update, name="custos_nfv_update"),
    path("custos-nfv/<str:pk>/excluir/", views.custos_nfv_delete, name="custos_nfv_delete"),
    path("custos-nfv/exportar/", views.custos_nfv_export, name="custos_nfv_export"),

    path("busca-inteligente/", views.busca_inteligente, name="busca_inteligente"),

    path("orcamento/", orcamento_view, name="orcamento"),

    # Soluções Estratégicas
    path("solucoes-estrategicas/", projetos_estrategicos_view, name="projetos_estrategicos"),
    path("solucoes-estrategicas/novo/", projeto_create, name="projeto_create"),
    path("solucoes-estrategicas/<int:pk>/editar/", projeto_update, name="projeto_update"),
    path("solucoes-estrategicas/<int:pk>/excluir/", projeto_delete, name="projeto_delete"),
]