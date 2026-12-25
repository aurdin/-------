from django.urls import path

from apps.catalog.views import (
    CatalogFiltersView,
    ProductBusinessCodeDetailView,
    ProductDetailView,
    ProductListView,
)


urlpatterns = [
    path("products/", ProductListView.as_view(), name="product-list"),
    path("products/<int:pk>/", ProductDetailView.as_view(), name="product-detail"),
    path(
        "catalog/products/<str:business_code>/",
        ProductBusinessCodeDetailView.as_view(),
        name="product-detail-by-business-code",
    ),
    path("catalog/filters/", CatalogFiltersView.as_view(), name="catalog-filters"),
]
