# apps/clubs/models/department_template.py
from django.db import models


class DepartmentTemplate(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        db_table = "department_templates"

    def __str__(self) -> str:
        return self.name
