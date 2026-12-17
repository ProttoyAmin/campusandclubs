"""Keeps club-wide RoleAssignments in step with Membership.roles.

Every existing writer (assign_role, invites, club creation, leaving the
club...) goes through `membership.roles`. Mirroring here means none of them
has to change while the code moves over to assignments.
"""
from django.db.models.signals import m2m_changed
from django.dispatch import receiver

from apps.clubs.models import Membership, RoleAssignment


@receiver(m2m_changed, sender=Membership.roles.through)
def mirror_club_wide_roles(sender, instance, action, reverse, model, pk_set, **kwargs):
    if action not in ("post_add", "post_remove", "post_clear", "pre_clear"):
        return
    if reverse:
        # role.memberships.add(...) etc.: `instance` is the Role.
        role = instance
        if action == "post_add":
            RoleAssignment.objects.bulk_create(
                [RoleAssignment(membership_id=pk, role=role) for pk in pk_set],
                ignore_conflicts=True)
        elif action == "post_remove":
            RoleAssignment.objects.filter(
                role=role, membership_id__in=pk_set, unit__isnull=True).delete()
        elif action == "pre_clear":
            RoleAssignment.objects.filter(role=role, unit__isnull=True).delete()
        return

    membership = instance
    if action == "post_add":
        RoleAssignment.objects.bulk_create(
            [RoleAssignment(membership=membership, role_id=pk) for pk in pk_set],
            ignore_conflicts=True)
    elif action == "post_remove":
        RoleAssignment.objects.filter(
            membership=membership, role_id__in=pk_set, unit__isnull=True).delete()
    elif action == "pre_clear":
        RoleAssignment.objects.filter(membership=membership, unit__isnull=True).delete()
