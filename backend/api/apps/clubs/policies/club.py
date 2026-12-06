from apps.clubs.dtos.decisions import JoinDecision, Decision, LeaveDecision
from apps.clubs.models import (
    Club,
    Visibility,
    Membership,
    JoinMode,
    MembershipScope,
    MembershipApplication,
)
from apps.clubs.permission_registry import PermissionCodename as P
from apps.accounts.models import User
from .membership_policy import MembershipAwarePolicy
from .strategies.scopes.registry import MembershipScopeRegistry
import logging

logger = logging.getLogger(__name__)
    

class ClubPolicy(MembershipAwarePolicy[User, Club]):

    # strategies = {
    #     "PUBLIC" :
    # }

    def get_club(self) -> Club:
        return self.record

    def get_membership(self) -> Membership | None:
        """The actor's active membership (cached for this policy)."""
        return self.membership

    def membership_exists(self) -> bool:
        return self.is_member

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
        # Only roles the member was given count; @everyone doesn't block leaving.
        return self.has_active_permissions()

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

    # ---- Governance ----------------------------------------------------

    def can_edit_settings(self) -> Decision:
        """Club info, privacy, access and media."""
        return self.require(P.CLUB_SETTINGS, "You don't have permission to change this club's settings.")

    def can_edit_roles(self) -> Decision:
        """Create, edit and delete roles, and see role details."""
        return self.require(P.ROLES_MANAGE, "You don't have permission to manage roles in this club.")

    def can_assign_roles(self) -> Decision:
        return self.require(P.ROLES_ASSIGN, "You don't have permission to assign roles in this club.")

    # ---- People --------------------------------------------------------

    def can_manage_member(self) -> Decision:
        return self.require(P.MEMBERS_MANAGE, "You don't have permission to manage members of this club.")

    def can_kick_member(self) -> Decision:
        return self.require(P.MEMBERS_KICK, "You don't have permission to remove members from this club.")

    def can_create_invite(self) -> Decision:
        """Create invite links only."""
        return self.require(P.INVITES_CREATE, "You don't have permission to create invites.")

    def can_manage_invites(self) -> Decision:
        """See the invites page and all invites, pause, revoke or delete them."""
        return self.require(P.INVITES_MANAGE, "You don't have permission to manage this club's invites.")

    # ---- Content -------------------------------------------------------

    def can_create_post(self) -> Decision:
        return self.require(P.POSTS_CREATE, "You don't have permission to post in this club.")

    def can_manage_posts(self) -> Decision:
        return self.require(P.POSTS_MANAGE, "You don't have permission to manage posts in this club.")

    def can_create_event(self) -> Decision:
        return self.require(P.EVENTS_CREATE, "You don't have permission to create events in this club.")

    def can_manage_events(self) -> Decision:
        return self.require(P.EVENTS_MANAGE, "You don't have permission to manage events in this club.")

    def can_view_member(self) -> Decision:
        """Any active member (the owner included) can view other members' details."""
        if self.is_owner or self.is_member:
            return Decision(True, "")
        return Decision(False, "Only members of this club can view member details.")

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
        """See, approve and reject membership applications."""
        return self.require(P.APPLICATIONS_REVIEW, "You don't have permission to review applications.")

    def can_manage_forms(self) -> Decision:
        """Create and edit the club's application forms."""
        return self.require(P.FORMS_MANAGE, "You don't have permission to manage application forms.")

    def can_create_application(self) -> Decision:
        return self.require(P.APPLICATIONS_REVIEW, "You don't have permission to create applications.")

    def can_withdraw(self, application: MembershipApplication, user: User) -> Decision:
        from apps.clubs.models.membership.form.enums import ApplicationStatus
        if application.applicant.id != user.id:
            return Decision(allowed=False, reason="This isn't your application.")
        if application.status != ApplicationStatus.PENDING:
            return Decision(allowed=False, reason="Only a pending application can be withdrawn.")
        return Decision(allowed=True, reason="")
