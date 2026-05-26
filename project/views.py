from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiResponse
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


@extend_schema_view(
    list=extend_schema(summary="Get list of all travel projects"),
    create=extend_schema(summary="Create a new travel project", description="Can accept an array of external place IDs to import them in a single request."),
    retrieve=extend_schema(summary="Get details of a specific project"),
    update=extend_schema(summary="Full update of a project"),
    partial_update=extend_schema(summary="Partial update of a project"),
    destroy=extend_schema(
        summary="Delete a travel project",
        description="A project cannot be deleted if any of its places have already been marked as visited.",
        responses={
            24: None,
            400: OpenApiResponse(description="Validation error (e.g., project has visited places)")
        }
    ),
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

    @extend_schema(
        summary="Add a single place to an existing project",
        description="Validates the external ID against the Art Institute of Chicago API before adding.",
        request=AddPlaceToProjectSerializer,
        responses={
            201: ProjectPlaceSerializer,
            400: OpenApiResponse(
                description="Validation Error (limit exceeded, place already exists, or invalid external ID)")
        }
    )
    @action(detail=True, methods=['post'], url_path='add-place')
    def add_place(self, request, pk=None):
        project = self.get_object()
        serializer = AddPlaceToProjectSerializer(data=request.data)
        if serializer.is_valid(raise_exception=True):
            project_place = serializer.save(project=project)
            return Response(ProjectPlaceSerializer(project_place).data, status=status.HTTP_201_CREATED)

    @extend_schema(
        summary="List all places associated with a project",
        responses={200: ProjectPlaceSerializer(many=True)}
    )
    @action(detail=True, methods=['get'], url_path='places')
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

@extend_schema_view(
    retrieve=extend_schema(summary="Get a single place details within a project (notes/visited status)"),
    partial_update=extend_schema(summary="Update notes or mark a place as visited"),
    update=extend_schema(summary="Full update of a place-project relation"),
)
class ProjectPlaceViewSet(viewsets.ModelViewSet):
    """
    ViewSet to control specific locations INSIDE the project.
    Closes: Getting one spot in the project, updating notes, marking as visited.
    """
    queryset = ProjectPlace.objects.all()
    serializer_class = ProjectPlaceSerializer
    http_method_names = ['get', 'patch', 'put']
