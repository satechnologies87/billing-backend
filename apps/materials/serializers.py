from decimal import Decimal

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
    created_by = serializers.HiddenField(default=serializers.CurrentUserDefault())
    category_name = serializers.CharField(source="category.name", read_only=True)
    unit_short = serializers.CharField(source="unit.short_name", read_only=True)

    class Meta:
        model = Material
        fields = [
            "id", "created_by", "name", "category", "category_name",
            "unit", "unit_short",
            "default_unit_price", "is_active",
        ]
        read_only_fields = ["id"]

    def validate_default_unit_price(self, value):
        if value < Decimal("0"):
            raise serializers.ValidationError("Default unit price cannot be negative.")
        return value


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

    def validate_material(self, material):
        request = self.context.get("request")
        if request and material.created_by_id != request.user.id:
            raise serializers.ValidationError("Material not found.")
        return material

    def validate_supplier(self, supplier):
        request = self.context.get("request")
        if supplier and request and supplier.created_by_id != request.user.id:
            raise serializers.ValidationError("Supplier not found.")
        return supplier

    def validate_quantity(self, value):
        if value <= Decimal("0"):
            raise serializers.ValidationError("Quantity must be greater than 0.")
        return value

    def validate_unit_price(self, value):
        if value < Decimal("0"):
            raise serializers.ValidationError("Unit price cannot be negative.")
        return value
