"""
Rename departments to units without touching the data.

makemigrations can't see this as a rename (the related names change too), so
it would drop and recreate the tables. This migration renames everything in
place instead: models, tables, fields, related names and constraints.
"""
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("clubs", "0004_rename_left_at_clubdepartment_archived_at_and_more"),
    ]

    operations = [
        # Constraints name the old fields; drop them first, add them back last.
        migrations.RemoveConstraint(model_name="clubdepartment", name="unique_department_name_per_club"),
        migrations.RemoveConstraint(model_name="membershipdepartment", name="unique_member_department"),

        migrations.RenameModel(old_name="ClubDepartment", new_name="ClubUnit"),
        migrations.RenameModel(old_name="MembershipDepartment", new_name="UnitMembership"),
        migrations.AlterModelTable(name="clubunit", table="club_units"),
        migrations.AlterModelTable(name="unitmembership", table="unit_memberships"),

        migrations.RenameField(model_name="unitmembership", old_name="department", new_name="unit"),
        migrations.RenameField(model_name="membership", old_name="departments", new_name="units"),
        migrations.RenameField(model_name="membershipperiod", old_name="departments_snapshot", new_name="units_snapshot"),

        migrations.AlterField(
            model_name="clubunit", name="club",
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="units", to="clubs.club"),
        ),
        migrations.AlterField(
            model_name="clubunit", name="head",
            field=models.OneToOneField(
                blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                related_name="headed_unit", to="clubs.membership",
                help_text="Deprecated: the lead is now a Lead role assignment in the unit "
                          "(backfill_unit_leads copies it). Removed in a later phase.",
            ),
        ),
        migrations.AlterField(
            model_name="unitmembership", name="membership",
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="unit_memberships", to="clubs.membership"),
        ),

        migrations.AddConstraint(
            model_name="clubunit",
            constraint=models.UniqueConstraint(fields=("club", "name"), name="unique_unit_name_per_club"),
        ),
        migrations.AddConstraint(
            model_name="unitmembership",
            constraint=models.UniqueConstraint(fields=("membership", "unit"), name="unique_unit_membership"),
        ),
    ]
