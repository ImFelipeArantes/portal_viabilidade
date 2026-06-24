from django.urls import path
from . import views

urlpatterns = [
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("alterar-senha/", views.change_password_view, name="change_password"),
    path("usuarios/", views.user_list_view, name="user_list"),
    path("usuarios/novo/", views.user_create_view, name="user_create"),
    path("usuarios/<int:pk>/editar/", views.user_edit_view, name="user_edit"),
    path("usuarios/<int:pk>/toggle/", views.user_toggle_active_view, name="user_toggle_active"),
    path("usuarios/<int:pk>/permissoes/", views.user_permissions_view, name="user_permissions"),
    path("usuarios/<int:pk>/resetar-senha/", views.admin_reset_password_view, name="admin_reset_password"),
]
