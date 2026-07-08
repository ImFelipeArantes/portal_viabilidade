from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("painel-cortex/", include("painel_cortex.urls")),
    path("", include("tabelas.urls")),
]