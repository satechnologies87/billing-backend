from django.shortcuts import render

from django.db.models import Count
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Project, ProjectImage
from .serializers import ProjectSerializer, ProjectImageSerializer


class ProjectViewSet(viewsets.ModelViewSet):
    serializer_class = ProjectSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_queryset(self):
        # Users only ever see their own projects
        return Project.objects.filter(created_by=self.request.user).prefetch_related("images")

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=["post"], url_path="images")
    def upload_images(self, request, pk=None):
        """POST multipart: images=<file>&images=<file> ..."""
        project = self.get_object()
        files = request.FILES.getlist("images")
        if not files:
            return Response({"detail": "No images sent."}, status=status.HTTP_400_BAD_REQUEST)
        created = [ProjectImage.objects.create(project=project, image=f) for f in files]
        return Response(ProjectImageSerializer(created, many=True, context={"request": request}).data,
                        status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"], url_path="summary")
    def summary(self, request):
        """Feeds the portfolio dashboard cards."""
        qs = self.get_queryset()
        by_status = {r["status"]: r["n"] for r in qs.values("status").annotate(n=Count("id"))}
        return Response({
            "total_projects": qs.count(),
            "active_projects": by_status.get("active", 0),
            "on_hold_projects": by_status.get("on_hold", 0),
            "completed_projects": by_status.get("completed", 0),
        })