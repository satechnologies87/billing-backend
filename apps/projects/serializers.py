from rest_framework import serializers
from .models import Project, ProjectImage


class ProjectImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectImage
        fields = ["id", "image", "caption", "created_at"]


class ProjectSerializer(serializers.ModelSerializer):
    images = ProjectImageSerializer(many=True, read_only=True)
    # Placeholders until Labourer/Procurement apps exist; swap for real aggregates later
    labourer_count = serializers.SerializerMethodField()
    total_spent = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = [
            "id", "name", "owner_name", "owner_contact", "address", "map_link",
            "start_date", "end_date", "budget", "status", "notes",
            "images", "labourer_count", "total_spent", "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def get_labourer_count(self, obj):
        return obj.assignments.filter(is_active=True).count()

    def get_total_spent(self, obj):
        from django.db.models import Sum
        from apps.labourers.models import WagePayment
        total = WagePayment.objects.filter(assignment__project=obj).aggregate(t=Sum("amount"))["t"]
        return total or 0