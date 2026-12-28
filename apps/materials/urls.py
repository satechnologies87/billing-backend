from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    MaterialCategoryViewSet, MaterialEntryViewSet,
    MaterialViewSet, SupplierViewSet, UnitViewSet,
)

# Global catalog → /api/materials/units/ , /api/materials/categories/ , ...
catalog_router = DefaultRouter()
catalog_router.register(r"units",      UnitViewSet,             basename="material-units")
catalog_router.register(r"categories", MaterialCategoryViewSet, basename="material-categories")
catalog_router.register(r"catalog",    MaterialViewSet,         basename="materials")
catalog_router.register(r"suppliers",  SupplierViewSet,         basename="suppliers")

# Project-scoped → /api/projects/{project_pk}/materials/ ...
project_router = DefaultRouter()
project_router.register(r"materials", MaterialEntryViewSet, basename="project-materials")

urlpatterns = [
    path("materials/", include(catalog_router.urls)),
    path("projects/<int:project_pk>/", include(project_router.urls)),
]