from rest_framework.routers import SimpleRouter
from rest_framework_nested.routers import NestedSimpleRouter

from apps.projects.urls import router as projects_router
from .views import (
    AssignmentViewSet, AttendanceViewSet, DepartmentViewSet,
    LabourerViewSet, WagePaymentViewSet,
)

router = SimpleRouter()
router.register("departments", DepartmentViewSet, basename="department")
router.register("labourers", LabourerViewSet, basename="labourer")

# /api/projects/{project_pk}/workers|attendance|payments/
nested = NestedSimpleRouter(projects_router, "projects", lookup="project")
nested.register("workers", AssignmentViewSet, basename="project-workers")
nested.register("attendance", AttendanceViewSet, basename="project-attendance")
nested.register("payments", WagePaymentViewSet, basename="project-payments")

urlpatterns = router.urls + nested.urls