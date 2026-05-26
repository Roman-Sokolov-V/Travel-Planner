from django.db import models
from django.db.models import UniqueConstraint
from rest_framework.exceptions import ValidationError


class Project(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(null=True, blank=True)
    start_date = models.DateField(null=True, blank=True)

    @property
    def is_completed(self):
        places_relations = self.projectplace_set.all()
        if not places_relations.exists():
            return False
        return not places_relations.filter(visited=False).exists()

    def can_be_deleted(self):
        return not self.projectplace_set.filter(visited=True).exists()

    def __str__(self):
        return self.name


class Place(models.Model):
    external_id = models.IntegerField(unique=True)
    title = models.CharField(max_length=255, null=True, blank=True) # Корисно зберегти назву для оптимізації
    projects = models.ManyToManyField(Project, through="ProjectPlace", related_name="places")

    def __str__(self):
        return f"Place API ID: {self.external_id}"


class ProjectPlace(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE)
    place = models.ForeignKey(Place, on_delete=models.CASCADE)
    visited = models.BooleanField(default=False)
    notes = models.TextField(null=True, blank=True)

    class Meta:
        constraints = [
            UniqueConstraint(fields=['project', 'place'], name='unique_project_place')
        ]

    def clean(self):
        if not self.pk:
            current_count = ProjectPlace.objects.filter(project=self.project).count()
            if current_count >= 10:
                raise ValidationError("A project cannot contain more than 10 places.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.project.name} - {self.place.external_id}"