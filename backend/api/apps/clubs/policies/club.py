from apps.clubs.dtos.decisions import JoinDecision, Decision, LeaveDecision
from apps.clubs.models import (
    Club,
    ClubAccess,
    Visibility,
    Membership,
    ClubStatus,
    MembershipScope,
    MembershipApplication,
)
from apps.clubs.permission_registry import REGISTRY, PermissionCodename as P, Tier

GOVERNANCE_PERMISSIONS = tuple(c for c, d in REGISTRY.items() if d.tier is Tier.GOVERNANCE)
from apps.accounts.models import User
from .membership_policy import MembershipAwarePolicy
from .strategies.scopes.registry import MembershipScopeRegistry
import logging
from functools import cached_property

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

    def check_scope(self) -> Decision:
        """Does the actor fit the club's membership scope (open / intra / exclusive)?
        Delegates to the scope strategy (see strategies/scopes)."""
        return MembershipScopeRegistry.resolve(self.record.scope).evaluate(self.actor, self.record)

    def _is_member(self) -> bool:
        return self.membership_exists()

    # ---- Sanctions on the actor ----------------------------------------

    @cached_property
    def active_ban(self):
        """The actor's active ban in this club, or None."""
        from apps.clubs.repositories.membership.sanction_repo import MemberSanctionRepository
        return MemberSanctionRepository().active_ban(self.club, self.actor)

    @cached_property
    def active_timeout(self):
        """The actor's running timeout in this club, or None."""
        from apps.clubs.repositories.membership.sanction_repo import MemberSanctionRepository
        return MemberSanctionRepository().active_timeout(self.club, self.actor)

    def _ban_message(self) -> str:
        ban = self.active_ban
        reason = f" Reason: {ban.reason}" if ban and ban.reason else ""
        return f"You are banned from this club.{reason}"

    def _timeout_block(self) -> Decision | None:
        """A denial while the actor is timed out (the owner never is)."""
        if self.is_owner:
            return None
        timeout = self.active_timeout
        if timeout is None:
            return None
        until = timeout.expires_at.strftime("%Y-%m-%d %H:%M UTC")
        return Decision(False, f"You are timed out in this club until {until}.")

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

    # ---- Membership ----------------------------------------------------

    def can_access_member_area(self) -> Decision:
        """Members-only pages: member search and details, the roles list."""
        if self.is_owner or self.is_member:
            return Decision(True, "")
        return Decision(False, "Only members of this club can do this.")

    # ---- Governance ----------------------------------------------------

    def can_view_permissions(self) -> Decision:
        """The club's permission list: anyone holding a Governance permission."""
        if self.is_owner:
            return Decision(True, "")
        if not self.is_member:
            return Decision(False, "You are not a member of this club.")
        if any(self.has_permission(p) for p in GOVERNANCE_PERMISSIONS):
            return Decision(True, "")
        return Decision(False, "Only members with a governance permission can view the club's permissions.")

    def can_edit_settings(self) -> Decision:
        """Club info, privacy, access, preferences and media."""
        return self.require(P.CLUB_SETTINGS, "You don't have permission to change this club's settings.")

    def can_email_members(self) -> Decision:
        """Email the club's members (and see emails the club sent). Granted by
        "Send emails", which "Manage members" and "Administrator" imply.
        It allows nothing else: kicking, banning and timeouts keep their own
        permissions."""
        return self.require(P.EMAILS_SEND, "You need the \"Send emails\" permission to email members.")

    def can_view_all_club_emails(self) -> Decision:
        """See every email the club sent, not only your own: the owner and
        members with "Manage members" or "Administrator". Someone with only
        "Send emails" sees just the emails they sent."""
        if self.has_permission(P.MEMBERS_MANAGE) or self.has_permission(P.CLUB_ADMIN):
            return Decision(True, "")
        return Decision(False, "Only club admins can see emails other members sent.")

    def can_change_status(self) -> Decision:
        """Pause or reactivate the club: the owner only."""
        return Decision(self.is_owner, "Only the club owner can pause or reactivate the club.")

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

    def _can_act_on(self, permission, target_user, target: Membership | None, verb: str) -> Decision:
        """Shared rule for kick / ban / timeout: the permission, never yourself
        or the owner, and the target (when a member) must rank below you."""
        decision = self.require(permission)
        if not decision.allowed:
            return decision
        if target_user.pk == getattr(self.actor, "pk", None):
            return Decision(False, f"You can't {verb} yourself.")
        if target_user.pk == self.club.owner_id:
            return Decision(False, f"The club owner can't be {verb}ned." if verb == "ban"
                            else f"You can't {verb} the club owner.")
        if target is not None and not self.is_owner and not self.membership.outranks(target):
            return Decision(False, f"You can only {verb} members who rank below you.")
        return Decision(True, "")

    def can_kick(self, target: Membership) -> Decision:
        return self._can_act_on(P.MEMBERS_KICK, target.user, target, "kick")

    def can_timeout(self, target: Membership) -> Decision:
        return self._can_act_on(P.MEMBERS_KICK, target.user, target, "time out")

    def can_ban(self, user, target: Membership | None) -> Decision:
        """`target` is the user's active membership, or None for a non-member."""
        return self._can_act_on(P.MEMBERS_BAN, user, target, "ban")

    def can_view_sanctions(self) -> Decision:
        """The club's moderation log and ban list (members.kick; ban implies it)."""
        return self.require(P.MEMBERS_KICK, "You don't have permission to see this club's moderation log.")

    def can_revoke_sanction(self, sanction) -> Decision:
        """Unban needs members.ban; lifting a timeout needs members.kick."""
        from apps.clubs.models.enums import SanctionType
        if sanction.type == SanctionType.BAN:
            return self.require(P.MEMBERS_BAN, "You don't have permission to unban people.")
        return self.require(P.MEMBERS_KICK, "You don't have permission to lift timeouts.")

    def can_create_invite(self) -> Decision:
        """Create invite links only."""
        return self.require(P.INVITES_CREATE, "You don't have permission to create invites.")

    def can_customize_invites(self) -> Decision:
        """Invites beyond the default (custom expiry, max uses, message, a
        role): roles.assign. Everyone else gets the 30-day default only."""
        return self.require(
            P.ROLES_ASSIGN,
            "You can only create the default invite (30 days, no role). "
            "Custom invites need the \"Assign roles\" permission.")

    def can_manage_invites(self) -> Decision:
        """See the invites page and all invites, pause, revoke or delete them."""
        return self.require(P.INVITES_MANAGE, "You don't have permission to manage this club's invites.")

    def can_manage_invite(self, invite, creator: Membership | None) -> Decision:
        """Pause, resume or remove one invite: invites.manage, and the invite
        is your own or its creator ranks below you (same rule as kicking).
        The owner manages every invite; nobody else touches the owner's.
        `creator` is the creator's active membership in this club, or None
        when they left (their invites are fair game then)."""
        decision = self.can_manage_invites()
        if not decision.allowed:
            return decision
        if self.is_owner or invite.created_by_id == getattr(self.actor, "pk", None):
            return Decision(True, "")
        if invite.created_by_id == self.club.owner_id:
            return Decision(False, "Only the club owner can change invites the owner created.")
        if creator is None or self.membership.outranks(creator):
            return Decision(True, "")
        return Decision(False, "You can only change invites made by members who rank below you.")

    # ---- Content -------------------------------------------------------

    def can_create_post(self) -> Decision:
        return self._timeout_block() or self.require(
            P.POSTS_CREATE, "You don't have permission to post in this club.")

    def can_comment(self) -> Decision:
        """Comment on a post of this club: anyone who isn't timed out here."""
        return self._timeout_block() or Decision(True, "")

    def can_moderate_post(self, post) -> Decision:
        """Remove someone else's club post: posts.manage, and the author must
        rank below you (the owner's posts can only be removed by the owner)."""
        decision = self.require(P.POSTS_MANAGE, "You don't have permission to remove posts in this club.")
        if not decision.allowed:
            return self._moderate_unit_post(post, decision)
        if self.is_owner:
            return decision
        if post.author_id == self.club.owner_id:
            return Decision(False, "You can't remove the club owner's posts.")
        author = Membership.objects.filter(
            club=self.club, user_id=post.author_id, left_at__isnull=True).first()
        if author is not None and not self.membership.outranks(author):
            return Decision(False, "You can only remove posts by members who rank below you.")
        return Decision(True, "")

    def _moderate_unit_post(self, post, denied: Decision) -> Decision:
        """A post filed under a unit: "Manage posts" inside that unit (its lead
        or a unit role) is enough, if the author ranks below you there."""
        unit = getattr(post, "unit", None) if getattr(post, "unit_id", None) else None
        if unit is None or self.membership is None:
            return denied
        from apps.clubs import units as unit_rules
        if post.author_id == self.club.owner_id:
            return denied
        if not unit_rules.has_permission_in(self.membership, unit, P.POSTS_MANAGE):
            return denied
        author = Membership.objects.filter(
            club=self.club, user_id=post.author_id, left_at__isnull=True).select_related("club").first()
        if author is not None and author.pk != self.membership.pk and not unit_rules.outranks_in(
                self.membership, author, unit):
            return Decision(False, "You can only remove posts by members who rank below you in this unit.")
        return Decision(True, "")

    def can_manage_posts(self) -> Decision:
        return self.require(P.POSTS_MANAGE, "You don't have permission to manage posts in this club.")

    def can_create_event(self) -> Decision:
        return self._timeout_block() or self.require(
            P.EVENTS_CREATE, "You don't have permission to create events in this club.")

    def can_join_event(self) -> Decision:
        return self._timeout_block() or Decision(True, "")

    def can_manage_events(self) -> Decision:
        return self.require(P.EVENTS_MANAGE, "You don't have permission to manage events in this club.")

    def can_view_member(self) -> Decision:
        """Any active member (the owner included) can view other members' details."""
        return self.can_access_member_area()

    def can_delete(self) -> Decision:
        return Decision(self.actor == self.record.owner, "Only club owners can perform this action")

    def can_join(self) -> JoinDecision:
        """
        Self-service joining, checked in this order:
          1. already an active member -> no
          2. club not active          -> no
          3. secret or invite-only    -> invite only
          4. scope (open / intra / exclusive) must fit
          5. access: instant -> join now; application -> apply
        """
        club = self.record

        if not getattr(self.actor, "is_authenticated", False):
            return JoinDecision(False, False, "Sign in to join this club.")

        if self._is_member():
            return JoinDecision(False, False, "You are already a member of this club.")

        # A ban blocks joining and applying until an admin unbans you.
        if self.active_ban is not None:
            return JoinDecision(False, False, self._ban_message())

        if club.status != ClubStatus.ACTIVE:
            return JoinDecision(False, False, "This club isn't accepting members right now.")

        # SECRET clubs and invite-only clubs never allow self-service joining.
        if club.privacy == Visibility.SECRET or club.access == ClubAccess.INVITE_ONLY:
            return JoinDecision(False, False, "This club is invite-only. Ask an admin to invite you.")

        scope = self.check_scope()
        if not scope.allowed:
            return JoinDecision(False, False, scope.reason)

        if club.access == ClubAccess.INSTANT:
            return JoinDecision(True, False, "You can join instantly.")

        if club.access == ClubAccess.APPLICATION:
            return JoinDecision(True, True, "This club is taking submissions to join. Submit an application from the url below to apply for membership.")

        return JoinDecision(False, False, "Joining is not currently available for this club.")

    def can_accept_invite(self) -> Decision:
        """An invite skips `access` (that's its point) but never the scope:
        exclusive clubs still need the origin, intra clubs an affiliation."""
        club = self.record

        if self._is_member():
            return Decision(False, f"You are already a member of {club.name}.")

        # Invites don't lift a ban; only an unban does.
        if self.active_ban is not None:
            return Decision(False, self._ban_message())

        if club.status != ClubStatus.ACTIVE:
            return Decision(False, "This club isn't accepting members right now.")

        return self.check_scope()

    # ---- Leaving -------------------------------------------------------

    def _assigned_role_names(self) -> list[str]:
        """Roles given to the actor (never @everyone, which isn't assigned)."""
        membership = self.membership
        if membership is None:
            return []
        return list(membership.roles.filter(is_everyone=False).values_list("name", flat=True))

    def _leave_basics(self) -> LeaveDecision | None:
        """Rules shared by leaving and asking to leave."""
        if not self._is_member():
            return LeaveDecision(allowed=False, reason={
                "code": "not_a_member",
                "message": "You are not a member of this club."
            })

        if self.is_owner:
            return LeaveDecision(allowed=False, reason={
                "code": "is_owner",
                "message": "Club owners cannot leave their own clubs. Transfer ownership or delete the club instead."
            })
        return None

    def can_leave(self) -> LeaveDecision:
        """Leave right now (clubs without leave requests): only without assigned roles."""
        blocked = self._leave_basics()
        if blocked:
            return blocked

        roles = self._assigned_role_names()
        if roles:
            return LeaveDecision(allowed=False, reason={
                "code": "has_roles",
                "message": (
                    f"You still have roles in this club ({', '.join(roles)}). "
                    "Ask an admin to remove them before you leave."
                ),
            })

        return LeaveDecision(True, {})

    def can_request_leave(self) -> LeaveDecision:
        """Ask to leave (clubs with leave_application=True): roles are fine,
        the reviewer's approval removes them."""
        blocked = self._leave_basics()
        return blocked or LeaveDecision(True, {})

    def can_review_leaves(self) -> Decision:
        """See the club's leave requests."""
        return self.require(P.LEAVES_REVIEW, "You don't have permission to review leave requests.")

    def can_review_leave(self, application) -> Decision:
        """Approve or reject one leave request: leaves.review, not your own,
        and you must outrank the member (the owner always does)."""
        decision = self.can_review_leaves()
        if not decision.allowed:
            return decision

        if application.applicant_id == getattr(self.actor, "pk", None):
            return Decision(False, "You can't review your own leave request.")

        if self.is_owner:
            return Decision(True, "")

        if not self.membership.outranks(application.membership):
            return Decision(
                False,
                "You can only review leave requests from members who rank below you.",
            )
        return Decision(True, "")

    def can_withdraw_leave(self, application) -> Decision:
        from apps.clubs.models.enums import LeaveApplicationStatus
        if application.applicant_id != getattr(self.actor, "pk", None):
            return Decision(False, "This isn't your leave request.")
        if application.status != LeaveApplicationStatus.PENDING:
            return Decision(False, "Only a pending leave request can be withdrawn.")
        return Decision(True, "")

    def can_review_application(self) -> Decision:
        """See, approve and reject membership applications."""
        return self.require(P.APPLICATIONS_REVIEW, "You don't have permission to review applications.")

    def can_view_forms(self) -> Decision:
        """The active application form: people who could apply, and reviewers."""
        if self.can_join().allowed:
            return Decision(True, "")
        return self.require(P.FORMS_MANAGE, "You can't view this club's application form.")

    def can_manage_forms(self) -> Decision:
        """Create and edit the club's application forms."""
        return self.require(P.FORMS_MANAGE, "You don't have permission to manage application forms.")

    def can_create_application(self) -> Decision:
        return self.require(P.APPLICATIONS_REVIEW, "You don't have permission to create applications.")

    def can_withdraw(self, application: MembershipApplication, user: User) -> Decision:
        from apps.clubs.models.membership.form.enums import OPEN_APPLICATION_STATUSES
        if application.applicant.id != user.id:
            return Decision(allowed=False, reason="This isn't your application.")
        if application.status not in OPEN_APPLICATION_STATUSES:
            return Decision(allowed=False, reason="Only a pending application can be withdrawn.")
        return Decision(allowed=True, reason="")
