from django.shortcuts import get_object_or_404


class ProjectScopedViewSetMixin:
    """
    For any module nested under /api/projects/{project_pk}/...
    - limits the queryset to the selected project (owner-only)
    - attaches the project automatically on create

    Class options:
      project_field  : lookup path to the project, default "project".
                       Use "assignment__project" for models that reach it via a FK.
      inject_project : set False when the model has no direct `project` column.
    """
    project_field = "project"
    inject_project = True

    def get_project(self):
        from apps.projects.models import Project
        if not hasattr(self, "_project"):
            self._project = get_object_or_404(
                Project, pk=self.kwargs["project_pk"], created_by=self.request.user
            )
        return self._project

    def get_queryset(self):
        return super().get_queryset().filter(**{self.project_field: self.get_project()})

    def perform_create(self, serializer):
        if self.inject_project:
            serializer.save(project=self.get_project())
        else:
            serializer.save()