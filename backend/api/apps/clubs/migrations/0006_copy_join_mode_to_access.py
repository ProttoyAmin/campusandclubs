from django.db import migrations
from django.db.models import F


def copy_join_mode_to_access(apps, schema_editor):
    """0005 added `access` with default "instant" for every club; give each
    club the value it actually had in `join_mode`."""
    Club = apps.get_model("clubs", "Club")
    Club.objects.update(access=F("join_mode"))


class Migration(migrations.Migration):

    dependencies = [
        ("clubs", "0005_club_access"),
    ]

    operations = [
        migrations.RunPython(copy_join_mode_to_access, migrations.RunPython.noop),
    ]
