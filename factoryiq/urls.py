"""
Root URL configuration for Nexgile – FactoryIQ.
"""
from django.contrib import admin
from django.urls import include, path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("accounts/", include("apps.accounts.urls")),
    path("programs/", include("apps.programs.urls")),
    path("production/", include("apps.production.urls")),
    path("quality/", include("apps.quality.urls")),
    path("supply-chain/", include("apps.supply_chain.urls")),
    path("after-sales/", include("apps.after_sales.urls")),
    path("collaboration/", include("apps.collaboration.urls")),
    path("admin/", admin.site.urls),
]

handler403 = "apps.accounts.views.custom_403"
handler404 = "apps.accounts.views.custom_404"
