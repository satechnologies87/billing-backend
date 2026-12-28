from rest_framework import serializers

from .models import (
    Material, MaterialCategory, MaterialEntry, Supplier, Unit,
)


class UnitSerializer(serializers.ModelSerializer):
    class Meta:
        model = Unit
        fields = ["id", "name", "short_name"]


class MaterialCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = MaterialCategory
        fields = ["id", "name", "description", "is_active"]
        read_only_fields = ["id"]


class MaterialSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    unit_short = serializers.CharField(source="unit.short_name", read_only=True)

    class Meta:
        model = Material
        fields = [
            "id", "name", "category", "category_name",
            "unit", "unit_short",
            "default_unit_price", "is_active",
        ]
        read_only_fields = ["id"]


class SupplierSerializer(serializers.ModelSerializer):
    class Meta:
        model = Supplier
        fields = ["id", "name", "phone", "address", "is_active"]
        read_only_fields = ["id"]


class MaterialEntrySerializer(serializers.ModelSerializer):
    material_name = serializers.CharField(source="material.name", read_only=True)
    category_id   = serializers.IntegerField(source="material.category_id", read_only=True)
    category_name = serializers.CharField(source="material.category.name", read_only=True)
    unit_short    = serializers.CharField(source="material.unit.short_name", read_only=True)
    supplier_name = serializers.CharField(source="supplier.name", read_only=True, default=None)

    class Meta:
        model = MaterialEntry
        fields = [
            "id", "project",
            "material", "material_name", "category_id", "category_name",
            "supplier", "supplier_name",
            "date", "quantity", "unit_price", "amount", "unit_short",
            "status", "note",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "project", "amount", "created_at", "updated_at"]