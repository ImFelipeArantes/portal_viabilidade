from .models import INTERFACE_CHOICES

def user_permissions(request):
    perms = {}
    actions = ["view", "add", "edit", "delete", "export"]
    if not hasattr(request, "user") or not request.user.is_authenticated:
        for code, _ in INTERFACE_CHOICES:
            perms[code] = {a: False for a in actions}
        return {"user_perms": perms}
    if request.user.is_superuser:
        for code, _ in INTERFACE_CHOICES:
            perms[code] = {a: True for a in actions}
        return {"user_perms": perms}
    user_perms_qs = request.user.interface_permissions.all()
    perm_map = {}
    for p in user_perms_qs:
        perm_map[p.interface] = {
            "view": p.can_view, "add": p.can_add, "edit": p.can_edit,
            "delete": p.can_delete, "export": p.can_export,
        }
    for code, _ in INTERFACE_CHOICES:
        perms[code] = perm_map.get(code, {a: False for a in actions})
    return {"user_perms": perms}
