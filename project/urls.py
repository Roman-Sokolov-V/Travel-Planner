from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ProjectViewSet, ProjectPlaceViewSet

app_name = 'project'

router = DefaultRouter()
router.register(r'projects', ProjectViewSet, basename='project')
router.register(r'project-places', ProjectPlaceViewSet, basename='projectplace')

urlpatterns = [
    path('', include(router.urls)),
]