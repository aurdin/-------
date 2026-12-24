from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
import config.admin_site  # noqa: F401


urlpatterns = [
    path("admin/", admin.site.urls),
    path("i18n/", include("django.conf.urls.i18n")),
    path("api/prices/", include("apps.prices.urls")),
    path("api/", include("apps.accounts.urls")),
    path("api/", include("apps.cart.urls")),
    path("api/", include("apps.orders.urls")),
    path("api/", include("apps.stock.urls")),
    path("api/", include("apps.catalog.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

