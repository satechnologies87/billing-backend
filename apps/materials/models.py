from django.conf import settings
from django.db import models


class Unit(models.Model):
    """Lookup: pcs, bag, kg, m2, m3, litre, ft ..."""
    name = models.CharField(max_length=30, unique=True)
    short_name = models.CharField(max_length=10)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.short_name or self.name


class MaterialCategory(models.Model):
    """Masonry, Electrical, Plumbing, Painting, Interior, Landscaping ..."""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="material_categories",
        null=True, blank=True,          # null so seed rows can have no owner
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "Material categories"

    def __str__(self):
        return self.name


class Material(models.Model):
    """Catalog entry: 'OPC Cement 50kg', 'Red Brick', ..."""
    name = models.CharField(max_length=150)
    category = models.ForeignKey(
        MaterialCategory, on_delete=models.PROTECT, related_name="materials"
    )
    unit = models.ForeignKey(Unit, on_delete=models.PROTECT, related_name="materials")
    default_unit_price = models.DecimalField(
        max_digits=14, decimal_places=2, default=0
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="materials",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["category__name", "name"]
        unique_together = ("created_by", "name")

    def __str__(self):
        return self.name


class Supplier(models.Model):
    name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="suppliers",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class MaterialEntry(models.Model):
    """One material purchase / delivery / usage on ONE project."""
    class Status(models.TextChoices):
        ORDERED   = "ordered",   "Ordered"
        DELIVERED = "delivered", "Delivered"
        USED      = "used",      "Used on site"
        RETURNED  = "returned",  "Returned"

    project = models.ForeignKey(
        "projects.Project",
        on_delete=models.CASCADE,
        related_name="material_entries",
    )
    material = models.ForeignKey(
        Material, on_delete=models.PROTECT, related_name="entries"
    )
    supplier = models.ForeignKey(
        Supplier, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="entries",
    )

    date = models.DateField()
    quantity = models.DecimalField(max_digits=14, decimal_places=2)
    unit_price = models.DecimalField(max_digits=14, decimal_places=2)
    amount = models.DecimalField(max_digits=14, decimal_places=2, editable=False)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.DELIVERED
    )
    note = models.TextField(blank=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="material_entries",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date", "-id"]
        indexes = [
            models.Index(fields=["project", "date"]),
            models.Index(fields=["project", "material"]),
        ]

    def save(self, *args, **kwargs):
        self.amount = (self.quantity or 0) * (self.unit_price or 0)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.material.name} x {self.quantity} on {self.date}"