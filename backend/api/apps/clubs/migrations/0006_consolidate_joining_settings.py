"""
One place for each joining setting.

Before the duplicate fields are dropped, their values are copied to the field
that stays, so nothing a club set is lost:

    Club.join_mode                   -> dropped; joining always read `access`
    ClubPreference.allow_public_posts -> Club.allow_public_posts (the settings
                                        page wrote the preference copy)

Then Club.join_mode, ClubPreference.allow_public_posts, .applications_enabled
(now follows access) and .preset (only used at creation) are removed.
"""
from django.db import migrations


def copy_to_kept_fields(apps, schema_editor):
    Club = apps.get_model("clubs", "Club")
    ClubPreference = apps.get_model("clubs", "ClubPreference")
    for club_id, allow in ClubPreference.objects.values_list("club_id", "allow_public_posts"):
        Club.objects.filter(pk=club_id).exclude(allow_public_posts=allow).update(allow_public_posts=allow)


class Migration(migrations.Migration):
    # Postgres can't ALTER a table with pending trigger events in the same
    # transaction as the copy, so the copy commits on its own first.
    atomic = False

    dependencies = [
        ("clubs", "0005_rename_departments_to_units"),
    ]

    operations = [
        migrations.RunPython(copy_to_kept_fields, migrations.RunPython.noop, atomic=True),
        migrations.RemoveField(model_name="club", name="join_mode"),
        migrations.RemoveField(model_name="clubpreference", name="allow_public_posts"),
        migrations.RemoveField(model_name="clubpreference", name="applications_enabled"),
        migrations.RemoveField(model_name="clubpreference", name="preset"),
    ]
