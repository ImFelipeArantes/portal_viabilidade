from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, InterfacePermission

class InterfacePermissionInline(admin.TabularInline):
    model = InterfacePermission
    extra = 0

@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    model = CustomUser
    list_display = ("email", "first_name", "last_name", "is_active", "is_superuser")
    list_filter = ("is_active", "is_superuser")
    search_fields = ("email", "first_name", "last_name")
    ordering = ("email",)
    inlines = [InterfacePermissionInline]
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Informacoes pessoais", {"fields": ("first_name", "last_name")}),
        ("Permissoes", {"fields": ("is_active", "is_staff", "is_superuser")}),
        ("Datas", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": ("email", "first_name", "last_name", "password1", "password2")}),
    )

@admin.register(InterfacePermission)
class InterfacePermissionAdmin(admin.ModelAdmin):
    list_display = ("user", "interface", "can_view", "can_add", "can_edit", "can_delete", "can_export")
    list_filter = ("interface",)
    search_fields = ("user__email",)
