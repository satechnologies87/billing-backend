from django.db import migrations


DEFAULT_UNITS = [
    ("Piece", "pcs"),
    ("Bag", "bag"),
    ("Kilogram", "kg"),
    ("Litre", "L"),
    ("Square Metre", "m²"),
    ("Cubic Metre", "m³"),
    ("Foot", "ft"),
    ("Metre", "m"),
]

DEFAULT_CATEGORIES = [
    ("Masonry", "Bricks, cement, sand, steel, aggregate"),
    ("Electrical", "Wires, switches, conduits, DB boxes"),
    ("Plumbing", "Pipes, fittings, taps, tanks"),
    ("Painting", "Primer, putty, emulsion, enamel"),
    ("Interior", "Ply, laminate, hardware, false ceiling"),
    ("Landscaping", "Soil, plants, pavers, edging"),
]


def seed_units_and_categories(apps, schema_editor):
    Unit = apps.get_model("materials", "Unit")
    MaterialCategory = apps.get_model("materials", "MaterialCategory")

    for name, short_name in DEFAULT_UNITS:
        Unit.objects.get_or_create(name=name, defaults={"short_name": short_name})

    for name, description in DEFAULT_CATEGORIES:
        MaterialCategory.objects.get_or_create(
            name=name,
            defaults={"description": description, "is_active": True},
        )


def unseed_units_and_categories(apps, schema_editor):
    # Keep user-referenced data safe on reverse migration
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("materials", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_units_and_categories, unseed_units_and_categories),
    ]
