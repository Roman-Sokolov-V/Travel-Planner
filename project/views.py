from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError

from .models import Project, ProjectPlace
from .serializers import (
    ProjectSerializer,
    ProjectPlaceSerializer,
    AddPlaceToProjectSerializer
)


class ProjectViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing travel projects.
    Closes: Create, delete, update, display a list and detailed info.
    """
    queryset = Project.objects.all().prefetch_related('projectplace_set__place')
    serializer_class = ProjectSerializer

    def destroy(self, request, *args, **kwargs):
        """
        Requirement: A project cannot be deleted if at least one place has already been marked as visited.
        """
        project = self.get_object()
        if not project.can_be_deleted():
            raise ValidationError(
                {"detail": "Cannot delete a project if any of its places have already been visited."}
            )
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=['post'], url_path='add-place')
    def add_place(self, request, pk=None):
        """
        Requirement: Ability to add one place to an existing project.
        POST /api/projects/{id}/add-place/
        """
        project = self.get_object()
        serializer = AddPlaceToProjectSerializer(data=request.data)

        if serializer.is_valid(raise_exception=True):
            project_place = serializer.save(project=project)
            return Response(
                ProjectPlaceSerializer(project_place).data,
                status=status.HTTP_201_CREATED
            )

    @action(detail=True, methods=['get'], url_path='places')
    def list_places(self, request, pk=None):
        """
        Requirement: Ability to display all locations for a specific project.
        GET /api/projects/{id}/places/
        """
        project = self.get_object()
        places_relations = project.projectplace_set.all()
        serializer = ProjectPlaceSerializer(places_relations, many=True)
        return Response(serializer.data)


class ProjectPlaceViewSet(viewsets.ModelViewSet):
    """
    ViewSet to control specific locations INSIDE the project.
    Closes: Getting one spot in the project, updating notes, marking as visited.
    """
    queryset = ProjectPlace.objects.all()
    serializer_class = ProjectPlaceSerializer
    http_method_names = ['get', 'patch', 'put']
