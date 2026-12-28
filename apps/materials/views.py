from decimal import Decimal

from django.db.models import Sum
from django.db.models.functions import Coalesce
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from common.mixins import ProjectScopedViewSetMixin
from .models import (
    Material, MaterialCategory, MaterialEntry, Supplier, Unit,
)
from .serializers import (
    MaterialCategorySerializer, MaterialEntrySerializer,
    MaterialSerializer, SupplierSerializer, UnitSerializer,
)

ZERO = Decimal("0.00")


# ---------- Global catalog (not project-scoped) ----------

class UnitViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Unit.objects.all()
    serializer_class = UnitSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None


class MaterialCategoryViewSet(viewsets.ModelViewSet):
    serializer_class = MaterialCategorySerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        return MaterialCategory.objects.filter(is_active=True).distinct()

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class MaterialViewSet(viewsets.ModelViewSet):
    serializer_class = MaterialSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = Material.objects.filter(created_by=self.request.user, is_active=True)
        if self.request.query_params.get("category"):
            qs = qs.filter(category_id=self.request.query_params["category"])
        return qs.select_related("category", "unit")

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class SupplierViewSet(viewsets.ModelViewSet):
    serializer_class = SupplierSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Supplier.objects.filter(created_by=self.request.user, is_active=True)

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


# ---------- Project-scoped entry log ----------

class MaterialEntryViewSet(ProjectScopedViewSetMixin, viewsets.ModelViewSet):
    """/api/projects/{project_pk}/materials/"""
    queryset = MaterialEntry.objects.all()
    serializer_class = MaterialEntrySerializer
    permission_classes = [IsAuthenticated]

    project_field = "project"
    inject_project = True

    def get_queryset(self):
        qs = super().get_queryset().select_related(
            "material__category", "material__unit", "supplier"
        )
        p = self.request.query_params
        if p.get("date"):
            qs = qs.filter(date=p["date"])
        if p.get("from"):
            qs = qs.filter(date__gte=p["from"])
        if p.get("to"):
            qs = qs.filter(date__lte=p["to"])
        if p.get("category"):
            qs = qs.filter(material__category_id=p["category"])
        if p.get("material"):
            qs = qs.filter(material_id=p["material"])
        if p.get("status"):
            qs = qs.filter(status=p["status"])
        return qs

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=False, methods=["get"])
    def summary(self, request, project_pk=None):
        """Dashboard numbers for this project's materials."""
        qs = self.get_queryset()
        total = qs.aggregate(t=Coalesce(Sum("amount"), ZERO))
        by_category = (
            qs.values("material__category__name")
              .annotate(total=Sum("amount"))
              .order_by("-total")
        )
        by_material = (
            qs.values("material__name", "material__unit__short_name")
              .annotate(
                  total_qty=Sum("quantity"),
                  total_amount=Sum("amount"),
              )
              .order_by("-total_amount")
        )
        return Response({
            "entries": qs.count(),
            "total_amount": total["t"],
            "by_category": list(by_category),
            "by_material": list(by_material),
        })