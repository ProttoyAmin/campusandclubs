from apps.clubs.dtos.decisions import JoinDecision, Decision, LeaveDecision
from apps.clubs.models import (
    Club,
    Visibility,
    Membership,
    JoinMode,
    MembershipScope,
    MembershipApplication,
)
from apps.clubs.models.permission import PermissionCodename
from apps.accounts.models import User
from .membership_policy import MembershipAwarePolicy
from .strategies.scopes.registry import MembershipScopeRegistry


class ClubPolicy(MembershipAwarePolicy[User, Club]):

    # strategies = {
    #     "PUBLIC" :
    # }

    def get_membership(self) -> Membership | None:
        return Membership.objects.filter(user=self.actor, club=self.record).first()

    def membership_exists(self) -> bool:
        return Membership.objects.filter(user=self.actor, club=self.record, left_at__isnull=True).exists()

    def _check_scope(self, actor: User, club: Club) -> tuple[bool, str]:

        strategy = MembershipScopeRegistry.resolve(
            self.record.scope
        )

        strategy.evaluate(self.actor, self.record)

        if club.scope == MembershipScope.OPEN:
            return True, ""

        if club.scope == MembershipScope.EXCLUSIVE:
            if getattr(actor, "institute_id", None) == club.origin.id:
                return True, ""
            return False, "This club is exclusive to members of a specific institute."

        if club.scope == MembershipScope.INTRA:
            if actor.affiliations.count() > 0:
                return True, ""
            return False, "This club requires a verified institute affiliation."

        return False, "Unknown membership scope."

    def _is_member(self) -> bool:
        return self.membership_exists()

    def _has_active_permissions(self, actor, club) -> bool:
        membership = Membership.objects.filter(
            club=club, user=actor, left_at__isnull=True
        ).prefetch_related("roles").first()

        if not membership:
            return False

        return bool(membership.user_permissions())

    def can_view(self) -> Decision:
        club = self.record

        # if self.actor.is_superuser:
        #     return Decision(True, "")

        if self.actor == club.owner:
            return Decision(True, "")

        if self._is_member():
            return Decision(True, "")

        # if not self.actor.is_authenticated:
        #     return Decision(False, "You must be logged in to view this club.")

        if club.privacy == Visibility.PUBLIC:
            return Decision(True, "")

        if club.privacy == Visibility.PRIVATE:
            return Decision(self._is_member(), "This is a private club and you are not a member.")

        return Decision(False, "You do not have permission to view this club.")

    # only owner can edit/delete for now

    def can_edit(self) -> Decision:
        return Decision(self.actor == self.record.owner, "Only club owners can edit the club")

    def can_edit_roles(self) -> Decision:
        if self.actor == self.record.owner:
            return Decision(True, "")

        if self._is_member():
            if self.has_permission(PermissionCodename.MANAGE_ROLES):
                return Decision(True, "")
        return Decision(False, "You don't have permission to edit roles in this club.")

    def can_manage_member(self) -> Decision:
        if self.actor == self.record.owner:
            return Decision(True, "")

        if self._is_member():
            if self.has_permission(PermissionCodename.MANAGE_MEMBERS):
                return Decision(True, "")

        return Decision(False, "You don't have permission to manage this club.")

    def can_delete(self) -> Decision:
        return Decision(self.actor == self.record.owner, "Only club owners can perform this action")

    def can_join(self) -> JoinDecision:
        club, actor = self.record, self.actor

        if self._is_member():
            return JoinDecision(False, False, "You are already a member of this club.")

        # SECRET clubs and invite-only clubs never allow self-service joining.
        if club.privacy == Visibility.SECRET or club.join_mode == JoinMode.INVITE_ONLY:
            return JoinDecision(False, False, "This club is invite-only. Ask an admin to invite you.")

        scope_ok, scope_reason = self._check_scope(actor, club)
        if not scope_ok:
            return JoinDecision(False, False, scope_reason)

        if club.join_mode == JoinMode.INSTANT:
            return JoinDecision(True, False, "You can join instantly.")

        if club.join_mode == JoinMode.APPLICATION:
            return JoinDecision(True, True, "This club is taking submissions to join. Submit an application from the url below to apply for membership.")

        return JoinDecision(False, False, "Joining is not currently available for this club.")

    def can_leave(self) -> LeaveDecision:
        if not self._is_member():
            return LeaveDecision(allowed=False, reason={
                "code": "not_a_member",
                "message": "You are not a member of this club."
            })

        if self.actor == self.record.owner:
            return LeaveDecision(allowed=False, reason={
                "code": "is_owner",
                "message": "Club owners cannot leave their own clubs. Transfer ownership or delete the club instead."
            })

        if self._has_active_permissions(self.actor, self.record):
            return LeaveDecision(allowed=False, reason={
                "code": "has_permissioned_roles",
                "message": "You cannot leave with roles assigned to this club. Ask the owner to remove the assigned roles."
            })

        return LeaveDecision(True, {})

    def can_review_application(self) -> Decision:
        """Only members with manage_members permission may approve/reject."""
        if self.actor == self.record.owner:
            return Decision(allowed=True, reason="")

        if not self.membership_exists():
            return Decision(allowed=False, reason="You are not a member of this club.")

        membership = self.get_membership()
        print(membership)
        if membership and membership.has_permission(PermissionCodename.MANAGE_APPLICATIONS):
            print("has permission")
            return Decision(allowed=True, reason="")
        return Decision(allowed=False, reason="You don't have permission to review applications.")

    def can_manage_forms(self) -> Decision:
        """Owners and members with manage_members can create/edit the club's application form."""
        return self.can_review_application()

    def can_create_invite(self) -> Decision:
        if self.actor == self.record.owner:
            return Decision(True, "")

        if not self._is_member():
            return Decision(False, "You are not a member. Go away.")

        membership = self.get_membership()

        if membership and membership.has_permission(PermissionCodename.CREATE_INVITES):
            return Decision(True, "")

        return Decision(False, "You don't have permissions to create invites.")

    def can_create_application(self) -> Decision:
        if not self.membership_exists():
            return Decision(allowed=False, reason="You are not a member of this club.")

        if self.actor.id == self.record.owner.id:
            return Decision(allowed=True, reason="")

        membership = self.get_membership()
        if membership and membership.has_permission(PermissionCodename.MANAGE_MEMBERS):
            return Decision(allowed=True, reason="")
        return Decision(allowed=False, reason="You don't have permission to create applications.")

    def can_withdraw(self, application: MembershipApplication, user: User) -> Decision:
        from apps.clubs.models.membership.form.enums import ApplicationStatus
        if application.applicant.id != user.id:
            return Decision(allowed=False, reason="This isn't your application.")
        if application.status != ApplicationStatus.PENDING:
            return Decision(allowed=False, reason="Only a pending application can be withdrawn.")
        return Decision(allowed=True, reason="")
