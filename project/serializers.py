import requests
from rest_framework import serializers
from django.db import transaction

from .models import Project, Place, ProjectPlace

# Базовий URL для Art Institute of Chicago API
ARTIC_API_URL = "https://api.artic.edu/api/v1/artworks/"


class ProjectPlaceSerializer(serializers.ModelSerializer):
    """
    Serializer for the connection between the Project and the Place.
    Used to update notes and visit status.
    """
    external_id = serializers.IntegerField(source='place.external_id', read_only=True)

    class Meta:
        model = ProjectPlace
        fields = ['id', 'external_id', 'visited', 'notes']
        read_only_fields = ['id', 'external_id']


class PlaceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Place
        fields = ['external_id', 'title']


class ProjectSerializer(serializers.ModelSerializer):
    places = ProjectPlaceSerializer(source='projectplace_set', many=True, read_only=True)
    import_places = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
        required=False
    )
    is_completed = serializers.BooleanField(read_only=True)

    class Meta:
        model = Project
        fields = ['id', 'name', 'description', 'start_date', 'is_completed', 'places', 'import_places']
        read_only_fields = ['id', 'is_completed', 'places']

    def validate_import_places(self, value):
        """
        Validation of an array of places before creating a project
        """
        if len(value) > 10:
            raise serializers.ValidationError("A project cannot contain more than 10 places.")
        if len(value) < 1:
            raise serializers.ValidationError("A project must contain at least 1 place.")
        if len(value) != len(set(value)):
            raise serializers.ValidationError("Duplicate external IDs are not allowed within the same project.")
        return value

    def create(self, validated_data):
        """
        Custom creation of a project together with places (Requirement: "in one single request")
        """
        import_places = validated_data.pop('import_places', [])
        with transaction.atomic():
            project = Project.objects.create(**validated_data)

            for ext_id in import_places:
                self._validate_place_via_api(ext_id)
                place, _ = Place.objects.get_or_create(external_id=ext_id)
                ProjectPlace.objects.create(project=project, place=place)

        return project

    def _validate_place_via_api(self, external_id):
        """
        Helper method for verifying the existence of an object in a third-party API
        """
        try:
            response = requests.get(f"{ARTIC_API_URL}{external_id}", timeout=5)
            if response.status_code != 200:
                raise serializers.ValidationError(
                    f"Place with external ID {external_id} does not exist in the Art Institute API."
                )
        except requests.RequestException:
            raise serializers.ValidationError("Third-party API is temporarily unavailable.")


class AddPlaceToProjectSerializer(serializers.Serializer):
    """
    Serializer to add ONE location to an existing project
    """
    external_id = serializers.IntegerField()
    notes = serializers.CharField(required=False, allow_blank=True)

    def validate_external_id(self, value):
        # Перевірка через API
        try:
            response = requests.get(f"{ARTIC_API_URL}{value}", timeout=5)
            if response.status_code != 200:
                raise serializers.ValidationError(f"External ID {value} not found in Art Institute API.")
        except requests.RequestException:
            raise serializers.ValidationError("Third-party API error.")
        return value

    def save(self, project):
        external_id = self.validated_data['external_id']
        notes = self.validated_data.get('notes', '')

        if project.projectplace_set.count() >= 10:
            raise serializers.ValidationError("A project cannot contain more than 10 places.")

        if project.projectplace_set.filter(place__external_id=external_id).exists():
            raise serializers.ValidationError("This place is already added to the project.")

        place, _ = Place.objects.get_or_create(external_id=external_id)
        return ProjectPlace.objects.create(project=project, place=place, notes=notes)