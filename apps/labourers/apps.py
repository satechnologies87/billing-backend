from django.apps import AppConfig
from django.db.models.signals import post_migrate


def seed_departments(sender, **kwargs):
    from .models import Department, DEFAULT_DEPARTMENTS
    for name in DEFAULT_DEPARTMENTS:
        Department.objects.get_or_create(name=name)


class LabourersConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.labourers"

    def ready(self):
        # Departments are created automatically after `migrate`
        post_migrate.connect(seed_departments, sender=self)