from django.db import models
from django.db.models import UniqueConstraint


class Project(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(null=True, blank=True)
    start_date = models.DateField(null=True, blank=True)
    is_completed = models.BooleanField(default=False)

class Place(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='places')
    visited = models.BooleanField(default=False)
    external_id = models.IntegerField()
    notes = models.TextField(null=True, blank=True)

    class Meta:
        constraints = [UniqueConstraint(fields=['external_id', 'project'], name='unique_external_id')]
