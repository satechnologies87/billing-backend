from django.db import models

class BaseModel(models.Model):
    """Inherit from this in every new module's models."""
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True