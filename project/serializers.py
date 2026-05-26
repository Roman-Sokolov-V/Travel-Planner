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

