from rest_framework.routers import DefaultRouter
from .views import ProjectViewSet

router = DefaultRouter()
router.register("projects", ProjectViewSet, basename="project")

urlpatterns = router.urls

# Nested modules (labourers, procurement...) register on a NestedDefaultRouter:
#   from rest_framework_nested.routers import NestedDefaultRouter
#   nested = NestedDefaultRouter(router, "projects", lookup="project")
#   nested.register("labourers", LabourerViewSet, basename="project-labourers")
#   urlpatterns += nested.urls