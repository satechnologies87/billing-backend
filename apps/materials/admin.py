from django.contrib import admin

from .models import (
    Material, MaterialCategory, MaterialEntry, Supplier, Unit,
)


@admin.register(Unit)
class UnitAdmin(admin.ModelAdmin):
    list_display = ("name", "short_name")
    search_fields = ("name",)


@admin.register(MaterialCategory)
class MaterialCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name",)


@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "unit", "default_unit_price", "is_active")
    list_filter = ("category", "is_active")
    search_fields = ("name",)
    list_select_related = ("category", "unit")


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "is_active")
    search_fields = ("name", "phone")


@admin.register(MaterialEntry)
class MaterialEntryAdmin(admin.ModelAdmin):
    list_display = ("date", "project", "material", "quantity", "unit_price", "amount", "status")
    list_filter = ("status", "material__category", "date")
    search_fields = ("material__name", "note")
    date_hierarchy = "date"
    list_select_related = ("project", "material__category", "supplier")