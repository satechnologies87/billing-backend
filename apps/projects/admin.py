from django.contrib import admin

# Register your models here.
from django.contrib import admin
from .models import Project, ProjectImage


class ProjectImageInline(admin.TabularInline):
    model = ProjectImage
    extra = 0


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ["name", "owner_name", "status", "created_by", "created_at"]
    inlines = [ProjectImageInline]