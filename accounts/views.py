from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Q
from .decorators import admin_required
from .forms import LoginForm, UserCreateForm, UserEditForm, ChangePasswordForm, AdminResetPasswordForm
from .models import CustomUser, InterfacePermission, INTERFACE_CHOICES

def login_view(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = LoginForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = authenticate(request, username=form.cleaned_data["email"], password=form.cleaned_data["password"])
        if user is not None:
            if user.is_active:
                login(request, user)
                return redirect(request.GET.get("next", "home"))
            else:
                messages.error(request, "Sua conta esta desativada. Contate o administrador.")
        else:
            messages.error(request, "E-mail ou senha invalidos.")
    return render(request, "accounts/login.html", {"form": form})

def logout_view(request):
    logout(request)
    messages.info(request, "Voce saiu do sistema.")
    return redirect("login")

@login_required
def change_password_view(request):
    form = ChangePasswordForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if not request.user.check_password(form.cleaned_data["current_password"]):
            messages.error(request, "Senha atual incorreta.")
        else:
            request.user.set_password(form.cleaned_data["new_password"])
            request.user.save()
            update_session_auth_hash(request, request.user)
            messages.success(request, "Senha alterada com sucesso!")
            return redirect("home")
    return render(request, "accounts/change_password.html", {"form": form})

@admin_required
def user_list_view(request):
    q = request.GET.get("q", "").strip()
    users = CustomUser.objects.all()
    if q:
        users = users.filter(Q(email__icontains=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q))
    users = users.order_by("first_name", "last_name")
    return render(request, "accounts/user_list.html", {"users": users, "q": q})

@admin_required
def user_create_view(request):
    form = UserCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        for code, _ in INTERFACE_CHOICES:
            InterfacePermission.objects.get_or_create(user=user, interface=code)
        messages.success(request, f"Usuario {user.email} criado com sucesso!")
        return redirect("user_permissions", pk=user.pk)
    return render(request, "accounts/user_form.html", {"form": form, "titulo": "Novo Usuario", "acao": "Criar Usuario"})

@admin_required
def user_edit_view(request, pk):
    user = get_object_or_404(CustomUser, pk=pk)
    form = UserEditForm(request.POST or None, instance=user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Usuario {user.email} atualizado.")
        return redirect("user_list")
    return render(request, "accounts/user_form.html", {"form": form, "titulo": f"Editar: {user.nome_completo}", "acao": "Salvar Alteracoes", "editing_user": user})

@admin_required
def user_toggle_active_view(request, pk):
    user = get_object_or_404(CustomUser, pk=pk)
    if user == request.user:
        messages.warning(request, "Voce nao pode desativar sua propria conta.")
    else:
        user.is_active = not user.is_active
        user.save()
        status = "ativado" if user.is_active else "desativado"
        messages.success(request, f"Usuario {user.email} {status}.")
    return redirect("user_list")

@admin_required
def user_permissions_view(request, pk):
    user = get_object_or_404(CustomUser, pk=pk)
    for code, _ in INTERFACE_CHOICES:
        InterfacePermission.objects.get_or_create(user=user, interface=code)
    permissions = user.interface_permissions.all().order_by("interface")
    if request.method == "POST":
        for perm in permissions:
            prefix = perm.interface
            perm.can_view = request.POST.get(f"{prefix}_view") == "on"
            perm.can_add = request.POST.get(f"{prefix}_add") == "on"
            perm.can_edit = request.POST.get(f"{prefix}_edit") == "on"
            perm.can_delete = request.POST.get(f"{prefix}_delete") == "on"
            perm.can_export = request.POST.get(f"{prefix}_export") == "on"
            perm.save()
        messages.success(request, f"Permissoes de {user.nome_completo} atualizadas!")
        return redirect("user_list")
    return render(request, "accounts/user_permissions.html", {"target_user": user, "permissions": permissions})

@admin_required
def admin_reset_password_view(request, pk):
    user = get_object_or_404(CustomUser, pk=pk)
    form = AdminResetPasswordForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user.set_password(form.cleaned_data["new_password"])
        user.save()
        messages.success(request, f"Senha de {user.email} redefinida com sucesso!")
        return redirect("user_list")
    return render(request, "accounts/reset_password.html", {"form": form, "target_user": user})
