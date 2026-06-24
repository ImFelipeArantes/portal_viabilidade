from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required

def admin_required(view_func):
    @wraps(view_func)
    @login_required
    def wrapper(request, *args, **kwargs):
        if not request.user.is_superuser:
            messages.error(request, "Acesso restrito a administradores.")
            return redirect("home")
        return view_func(request, *args, **kwargs)
    return wrapper

def permission_required(interface, action):
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapper(request, *args, **kwargs):
            if request.user.is_superuser:
                return view_func(request, *args, **kwargs)
            field_name = f"can_{action}"
            has_perm = request.user.interface_permissions.filter(
                interface=interface, **{field_name: True}
            ).exists()
            if not has_perm:
                messages.error(request, "Voce nao tem permissao para realizar esta acao.")
                return redirect("home")
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator
