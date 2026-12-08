import json
from django.contrib.contenttypes.models import ContentType
from apps.clubs.services.role_service import RoleService
from apps.clubs.dtos.club_create import ClubPrivacyJoinModeDTO
from apps.clubs.dtos.club_create import ClubUpdateSettingsDTO
from apps.clubs.models import MembershipScope
from apps.clubs.models.club.club import _ALLOWED_JOIN_MODES
from rest_framework.exceptions import PermissionDenied
from uuid import UUID
from apps.clubs.repositories.form.f_submission_repo import FormSubmissionRepository
from apps.taxonomy.models import FormQuestion, FormSubmission
from typing import Iterable
import cloudinary
from apps.clubs.policies.club import ClubPolicy
from apps.clubs.dtos.club_create import ClubCreateDTO
from apps.clubs.models.permission import ClubPermission
from core.mixins import PolicyMixin
import logging
from django.contrib.auth.models import AnonymousUser
from django.utils import timezone
from typing import Optional
from django.db import transaction
from django.db.models import QuerySet
from django.views.generic.dates import timezone_today
from rest_framework.exceptions import ValidationError

from apps.clubs.models import Membership
from apps.clubs.repositories.form import FormRepository
from core.services import BaseService
from apps.clubs.models import Club, Visibility, MembershipApplication
from apps.clubs.repositories.club.club_repo import ClubRepository
from apps.communications.repositories import EmailRepository
from apps.clubs.dtos import ClubListFilters
from apps.clubs.repositories.role.role_repo import RoleRepository
from apps.clubs.repositories import MembershipRepository, MembershipApplicationRepository

from apps.accounts.models import User
from django.core.files.uploadedfile import UploadedFile
from django.core.cache import cache
from hashlib import md5
from apps.clubs.models.membership.form.enums import ApplicationStatus, OPEN_APPLICATION_STATUSES
from apps.clubs.models.enums import ApplicationDecision, JoinMethod
from apps.taxonomy.models import Form
from ...services.application_service import ApplicationService
from apps.communications.services.email.email_service import EmailService
from apps.clubs.utils.cache import bump_clubs_list_version
from apps.clubs.services.notifier import ClubNotifier

logger = logging.getLogger(__name__)


class ClubService(PolicyMixin[ClubPolicy, Club], BaseService[Club, ClubRepository]):
    """
    Club use cases. Every public method that acts for a user checks
    `ClubPolicy` first via `self.authorize(self.policy_for(club).can_...())`,
    so views only validate input, call one method and serialize the result.
    """

    repository_class = ClubRepository
    policy_class = ClubPolicy

    def __init__(
        self,
        actor: Optional[User] = None,
        repository: Optional[ClubRepository] = None,
    ) -> None:
        super().__init__(actor, repository)
        self.role_repository = RoleRepository()
        self.membership_repository = MembershipRepository()
        self.membership_application_repository = MembershipApplicationRepository()
        self.form_repository = FormRepository()
        self.form_submission_repository = FormSubmissionRepository()
        self.application_service = ApplicationService(
            self.actor, self.membership_application_repository)
        self._email_repo = EmailRepository()
        self.email_service = EmailService(self.actor, self._email_repo)

    def _get_object(self, pk: UUID) -> Club:
        return self.repository.get_queryset().filter(pk=pk).get()

    def _clubs_list_key(self, viewer: User, filters: ClubListFilters) -> str:
        from ...utils.cache import get_clubs_list_version

        version = get_clubs_list_version()
        viewer_part = f"user:{viewer.id}" if viewer.is_authenticated else "anon"

        filter_data = {
            "joined": filters.joined,
            "search": filters.search or "",
            "privacy": str(filters.privacy) if filters.privacy else "",
            "origin": str(filters.origin) if filters.origin else "",
        }
        filter_hash = md5(json.dumps(
            filter_data, sort_keys=True).encode()).hexdigest()[:10]
        return f"clubs:list:v:{version}:{viewer_part}:{filter_hash}"

    def exclude_secret_clubs(self) -> QuerySet[Club]:
        return self.repository.get_queryset().exclude(privacy=Visibility.SECRET).order_by("-created_at")

    def list_clubs(self, viewer: User, filters: ClubListFilters | None = None) -> QuerySet[Club]:
        if filters is None:
            filters = ClubListFilters()

        cache_key = self._clubs_list_key(viewer, filters)
        cached = cache.get(cache_key)

        if cached is not None:
            logger.info("Cache HIT!!")
            return cached

        logger.info("Cache Miss")

        clubs = (
            self.repository.joined_by(viewer)
            if filters.joined
            else self.repository.visible_to(viewer)
        )

        if filters.search:
            clubs = self.repository.search(clubs, filters.search)

        if filters.privacy in Visibility.values:
            clubs = clubs.filter(privacy=filters.privacy)

        if filters.origin:
            clubs = clubs.filter(origin=filters.origin)

        clubs = self.repository.with_list_annotations(clubs, viewer)

        cache.set(cache_key, list(clubs), timeout=60 * 5)
        logger.info("Clubs list cached for 5 minutes.")

        return clubs

    # ---------- Club: view / edit / delete ----------

    def get_club(self, pk: UUID | str) -> Club:
        """Any non-deleted club by id (no visibility check)."""
        from rest_framework.exceptions import NotFound
        club = self.repository.get_queryset().filter(pk=pk).first()
        if club is None:
            raise NotFound("Club not found.")
        return club

    def can_see_full_club(self, club: Club) -> bool:
        """True: show the club. False: show the private preview.
        Secret clubs don't exist (404) for non-members; anything else denied is a 403."""
        decision = self.policy_for(club).can_view()
        if decision.allowed:
            return True
        if club.privacy == Visibility.SECRET:
            from rest_framework.exceptions import NotFound
            raise NotFound("Club not found.")
        if club.privacy == Visibility.PRIVATE:
            return False
        self.authorize(decision)
        return False

    def delete_club(self, club: Club) -> None:
        self.authorize(self.policy_for(club).can_delete())
        club.delete()
        bump_clubs_list_version()

    def update_settings(self, pk: UUID, dto: ClubUpdateSettingsDTO) -> Club:
        club = self._get_object(pk)
        self.authorize(self.policy_for(club).can_edit_settings())
        if dto.status != club.status:
            self._check_status_change(club, dto.status)

        allowed = _ALLOWED_JOIN_MODES.get(dto.privacy, ())
        if dto.join_mode not in allowed:
            raise ValidationError(
                {
                    "detail": (
                        f"'{dto.join_mode}' is not valid for a "
                        f"'{dto.privacy}' club. Allowed: {', '.join(allowed)}."
                    )
                }
            )

        if not club.origin and dto.scope != MembershipScope.OPEN:
            raise ValidationError(
                {
                    "detail": (
                        f"'{dto.scope}' is not valid for a local club. "
                        f"Allowed: {MembershipScope.OPEN}."
                    )
                }
            )

        return self.repository.update_club_settings(pk, dto)

    def update_privacy_join_mode(self, club: Club, dto: ClubPrivacyJoinModeDTO) -> Club:
        self.authorize(self.policy_for(club).can_edit_settings())

        allowed = _ALLOWED_JOIN_MODES.get(dto.privacy, ())
        if dto.access not in allowed:
            raise ValidationError(
                {
                    "detail": (
                        f"'{dto.access}' is not valid for a "
                        f"'{dto.privacy}' club. Allowed: {', '.join(allowed)}."
                    )
                }
            )

        return self.repository.update_club_privacy_join_mode(club, dto)

    def update_scope(self, club: Club, scope: MembershipScope) -> Club:
        self.authorize(self.policy_for(club).can_edit_settings())
        if not club.origin and scope != MembershipScope.OPEN:
            raise ValidationError(
                {
                    "detail": (
                        f"'{scope}' is not valid for a local club. "
                        f"Allowed: {MembershipScope.OPEN}."
                    )
                }
            )

        return self.repository.update_club_scope(club, scope)

    # ---------- Settings page ----------

    def settings_overview(self, club: Club) -> Club:
        """Everything the settings page shows (club.settings)."""
        self.authorize(self.policy_for(club).can_edit_settings())
        self.preferences(club)  # make sure the row exists
        return club

    def update_preferences(self, club: Club, data: dict):
        self.authorize(self.policy_for(club).can_edit_settings())
        prefs = self.preferences(club)
        for field, value in data.items():
            setattr(prefs, field, value)
        if data:
            prefs.save(update_fields=[*data.keys(), "updated_at"])
        return prefs

    def update_profile(self, club: Club, data: dict) -> Club:
        """Name, about, rules and category (club.settings)."""
        self.authorize(self.policy_for(club).can_edit_settings())
        if "name" in data:
            data["name"] = data["name"].strip()
            if not data["name"]:
                raise ValidationError({"name": "The club needs a name."})
        if data:
            club = self.repository.update(club, **data)
            bump_clubs_list_version()
        return club

    def _check_status_change(self, club: Club, status) -> None:
        from apps.clubs.models import ClubStatus
        self.authorize(self.policy_for(club).can_change_status())
        if status not in (ClubStatus.ACTIVE, ClubStatus.PAUSED):
            raise ValidationError(
                {"status": "Clubs can only be set to active or paused. Archiving and suspension are done by the platform."})

    def update_status(self, club: Club, status) -> Club:
        """Pause or reactivate the club (owner only). Paused clubs take no new members."""
        from apps.clubs.models import ClubStatus
        self._check_status_change(club, status)
        if club.status == status:
            return club
        club = self.repository.update(
            club, status=status, paused_at=timezone.now() if status == ClubStatus.PAUSED else None)
        bump_clubs_list_version()
        return club

    def create_club(self, owner: User, dto: ClubCreateDTO) -> Club:
        from apps.clubs.models import ClubDepartment, ClubPreference

        logger.info(f"Creating club with data: {dto}")

        with transaction.atomic():

            department_templates = dto.departments
            logger.info(f"Department templates: {department_templates}")

            club = self.repository.create(
                owner=owner,
                name=dto.name,
                about=dto.about,
                privacy=dto.privacy,
                scope=dto.scope,
                join_mode=dto.join_mode,
                access=dto.join_mode,  # `access` is what joining reads
                origin=dto.origin,
            )

            for department_template in department_templates:
                ClubDepartment.objects.create(
                    club=club,
                    name=department_template.name,
                )

            if dto.avatar:
                self._store_media(club, dto.avatar, "avatar")

            if dto.banner:
                self._store_media(club, dto.banner, "banner")

            ClubPreference.objects.create(
                club=club
            )

            permissions = ClubPermission.objects.all()

            self.role_repository.get_or_create_everyone_role(club)
            role = self.role_repository.get_or_create_default_owner_role(
                club, permissions=permissions)
            # admit() also opens the owner's first membership period
            membership = self.membership_repository.admit(
                club, owner, join_method=JoinMethod.SELF)
            self.membership_repository.add_role(
                membership, role)

        bump_clubs_list_version()
        return club

    def get_club_detail(self, club_pk, viewer: User) -> Club:
        return self.repository.with_list_annotations(self.repository.get_queryset().filter(pk=club_pk), viewer).get()

    # ---------- Membership: preferences, join, admit ----------

    def preferences(self, club: Club):
        """The club's preferences; created with defaults for clubs that have none."""
        from apps.clubs.models import ClubPreference
        prefs, _ = ClubPreference.objects.get_or_create(club=club)
        return prefs

    def join(self, club: Club) -> Membership | None:
        """Join `club` as the actor. Returns None when the club needs an
        application instead (the caller points the user to apply/)."""
        from apps.clubs.models.enums import JoinMethod
        user = self.require_actor()
        decision = self.policy_for(club).can_join()
        self.authorize(decision)
        if decision.requires_application:
            return None
        return self.admit(club, user, join_method=JoinMethod.SELF)

    def has_application_form(self, club: Club) -> bool:
        return self.form_repository.get_active_form(club) is not None

    def admit(
        self,
        club: Club,
        user: User,
        *,
        join_method,
        application: MembershipApplication | None = None,
    ) -> Membership:
        """
        The one way someone becomes a member (instant join, approved
        application, accepted invite). No policy check here: callers check first.

        Creates or reactivates the membership and makes sure the club has
        its @everyone role, which every active member gets automatically.
        """
        with transaction.atomic():
            self.role_repository.get_or_create_everyone_role(club)
            membership = self.membership_repository.admit(
                club, user, join_method=join_method, application=application)
        bump_clubs_list_version()
        return membership

    def join_club(self, club: Club, user: User) -> Membership:
        """Kept for older callers: admits `user` with no policy check. Use `join()` for user requests."""
        from apps.clubs.models.enums import JoinMethod
        if self.membership_repository.filter(club=club, user=user, left_at__isnull=True).exists():
            raise ValidationError(
                {"detail": "You are already an active member of this club."})
        return self.admit(club, user, join_method=JoinMethod.SELF)

    def leave_club(self, club: Club, actor: User | None = None):
        """Leave `club` as the actor (or file a leave request when the club
        requires one). Kept for older callers; see LeaveService."""
        from apps.clubs.services.membership.leave_service import LeaveService
        return LeaveService(actor=actor or self.require_actor()).leave(club)

    def apply_to_club(
        self,
        club: Club,
        user: User,
        *,
        message: str | None = None,
        answers: Iterable[dict] | None = None,
    ) -> MembershipApplication:
        """Submit an application to join ``club``.

        If the club has an active form, ``answers`` must be supplied with
        entries for every required question; answers are validated against
        the form's question set and persisted onto a new FormSubmission.
        If there is no form, a freeform ``message`` is allowed.
        """
        from apps.taxonomy.models import FormQuestion

        decision = self.policy_for(club).can_join()
        self.authorize(decision)
        if not decision.requires_application:
            raise ValidationError(
                {"detail": "This club is instant-join; use POST /clubs/<pk>/join/ instead."})

        prefs = self.preferences(club)

        if self.membership_application_repository.open_application_exists(club, user):
            raise ValidationError(
                {"detail": "You already have an application in progress for this club."}
            )

        if not prefs.allow_reapplication and self.membership_application_repository.application_exists(
                club, user, status=ApplicationStatus.REJECTED):
            raise ValidationError(
                {"detail": "This club doesn't accept re-applications after a rejection."}
            )

        active_form = self.form_repository.get_active_form(club)

        submission: FormSubmission | None = None

        answers_list = list(answers or [])

        if active_form is not None:
            submission = self._submit_form(active_form, user, answers_list)
        else:
            # Without a form we don't accept structured answers.
            if any((a.get("answer") or "").strip() for a in answers_list) or any(
                a.get("question_id") for a in answers_list
            ):
                raise ValidationError(
                    {"answers": "This club does not have an application form."}
                )

        with transaction.atomic():
            application = (
                self.membership_application_repository.create_membership_application(
                    club,
                    user,
                    message=message,
                    submission=submission,
                )
            )

            # Auto-accept: admitted now, nobody reviewed it (reviewed_by stays
            # empty) and the interview step is skipped on purpose.
            if prefs.application_decision == ApplicationDecision.AUTO_ACCEPT:
                application = self._admit_application(application, reviewer=None)
                ClubNotifier.application_approved(application, reviewer=None)

        return application

    # ------------------------------------------------------------------ #
    # Form management (for club admins)
    # ------------------------------------------------------------------ #
    def set_club_form(
        self,
        club: Club,
        *,
        title: str,
        questions: list[dict],
        created_by: User,
    ) -> Form:
        """Create (or replace) the club's active application form."""
        self.authorize(self.policy_for(club).can_manage_forms())
        if not questions:
            raise ValidationError({"questions": "A form needs at least one question."})

        # create_form_for deactivates this club's previous active form (only
        # this club's: it filters by content type *and* object id).
        return self.form_repository.create_form_for(
            target=club,
            title=title,
            created_by=created_by,
            questions=questions,
        )

    def get_club_form(self, club: Club) -> Form | None:
        """The active form, for people who could apply and for reviewers."""
        self.authorize(self.policy_for(club).can_view_forms())
        return self.form_repository.get_active_form(club)

    def get_form(self, club: Club, form_pk: int) -> Form:
        from rest_framework.exceptions import NotFound
        self.authorize(self.policy_for(club).can_view_forms())
        form = (
            Form.objects.filter(
                pk=form_pk,
                content_type=ContentType.objects.get_for_model(club),
                object_id=club.pk,
            ).prefetch_related("questions").first()
        )
        if form is None:
            raise NotFound("Form not found.")
        return form

    def get_application_form(self, club: Club) -> Form | None:
        """The form an applicant fills in on apply/."""
        self.authorize(self.policy_for(club).can_join())
        return self.form_repository.get_active_form(club)

    def _submit_form(
        self, form: Form, user: User, raw_answers: list[dict]
    ) -> FormSubmission:
        """Validate a user's answers against a form's questions."""
        if not form.is_active:
            raise ValidationError(
                {"detail": "This form is no longer accepting submissions."}
            )

        logger.info(f'raw answers {raw_answers}')

        questions = {
            str(q.id): q for q in form.questions.all()  # type: ignore
        }
        if not questions:
            raise ValidationError(
                {"detail": "This form has no questions configured yet."}
            )

        seen: set[str] = set()
        answer_pairs: list[tuple[FormQuestion, str]] = []
        for entry in raw_answers:
            qid = str(entry.get("question_id", ""))
            if not qid:
                raise ValidationError(
                    {"answers": "Every answer needs a question_id."})
            if qid in seen:
                raise ValidationError(
                    {"answers": f"Duplicate answer for question {qid}."}
                )
            seen.add(qid)
            question = questions.get(qid)
            if question is None:
                raise ValidationError(
                    {"answers": f"Question {qid} does not belong to this form."}
                )
            answer_text = (entry.get("answer") or "").strip()
            if question.required and not answer_text:
                raise ValidationError(
                    {"answers": f"Question '{question.question}' is required."}
                )
            answer_pairs.append((question, answer_text))

        # Enforce required questions even if omitted.
        missing = [
            q.question for q in questions.values()
            if q.required and str(q.id) not in seen
        ]
        if missing:
            raise ValidationError(
                {"answers":
                    f"Missing required questions: {', '.join(missing)}"}
            )

        return self.form_submission_repository.submit(
            form=form, respondent=user, answers=answer_pairs
        )

    def get_membership_applications(
        self, club: Club, *, status: str | None = None
    ) -> QuerySet[MembershipApplication]:
        self.authorize(self.policy_for(club).can_review_application())
        applications = self.membership_application_repository.get_membership_applications(club)
        if status:
            if status not in ApplicationStatus.values:
                raise ValidationError({"status": f"Use one of: {', '.join(ApplicationStatus.values)}."})
            applications = applications.filter(status=status)
        return applications

    def _find_application(self, club: Club, application_pk) -> MembershipApplication:
        """One application in `club`, or a 404. No policy check."""
        from rest_framework.exceptions import NotFound
        application = (
            MembershipApplication.objects.filter(club=club, pk=application_pk)
            .select_related("applicant", "club").first()
        )
        if application is None:
            raise NotFound("Application not found.")
        return application

    def get_application(self, club: Club, application_pk) -> MembershipApplication:
        """One application in `club`, for reviewers."""
        self.authorize(self.policy_for(club).can_review_application())
        return self._find_application(club, application_pk)

    def withdraw(self, club: Club, application_pk) -> MembershipApplication:
        """The applicant withdraws their own pending application."""
        return self.withdraw_application(self._find_application(club, application_pk))

    def bulk_approve(self, club: Club, application_ids: list) -> int:
        self.authorize(self.policy_for(club).can_review_application())
        applications = club.applications.filter(
            id__in=application_ids, status__in=OPEN_APPLICATION_STATUSES)
        if not applications.exists():
            from rest_framework.exceptions import NotFound
            raise NotFound("No open applications found.")
        # TODO(celery): run this loop in a task; each approval sends an email.
        approved = 0
        for application in applications:
            self.approve_application(application, self.require_actor())
            approved += 1
        return approved

    def bulk_reject(self, club: Club, application_ids: list) -> int:
        self.authorize(self.policy_for(club).can_review_application())
        applications = club.applications.filter(
            id__in=application_ids, status__in=OPEN_APPLICATION_STATUSES)
        if not applications.exists():
            from rest_framework.exceptions import NotFound
            raise NotFound("No open applications found.")
        # TODO(celery): bulk actions move to a task; notices are already queued on commit.
        reviewer = self.require_actor()
        rejected = list(applications.select_related("applicant", "club"))
        now = timezone.now()
        count = applications.update(
            status=ApplicationStatus.REJECTED,
            reviewed_by=reviewer,
            reviewed_at=now,
            rejected_at=now,
        )
        for application in rejected:
            ClubNotifier.application_rejected(application, reviewer)
        return count

    def approve_application(self, application: MembershipApplication, reviewer: User) -> MembershipApplication:
        """
        A reviewer approves an application:
          pending             -> interview_scheduled, if the club requires an interview
          pending             -> approved + member, otherwise
          interview_scheduled -> approved + member (the interview went well)
        """
        self.authorize(self.policy_for(
            application.club).can_review_application())
        now = timezone.now()

        if application.status not in OPEN_APPLICATION_STATUSES:
            raise ValidationError(
                {"detail": "Only a pending application can be approved."})

        prefs = self.preferences(application.club)
        if application.status == ApplicationStatus.PENDING and prefs.requires_interview:
            # TODO: interview scheduling (date, interviewer, notification).
            # For now the application just waits here; approving it again
            # admits the member.
            application.status = ApplicationStatus.INTERVIEW_SCHEDULED
            application.reviewed_by = reviewer
            application.reviewed_at = now
            application.save(update_fields=["status", "reviewed_by", "reviewed_at"])
            ClubNotifier.interview_scheduled(application, reviewer)
            return application

        with transaction.atomic():
            application = self._admit_application(application, reviewer=reviewer)
            ClubNotifier.application_approved(application, reviewer)
        self._send_approval_email(application, reviewer)
        return application

    def _admit_application(
        self, application: MembershipApplication, *, reviewer: User | None
    ) -> MembershipApplication:
        """Mark approved and make the applicant a member. reviewer=None means auto-accepted."""
        now = timezone.now()
        application.status = ApplicationStatus.APPROVED
        application.approved_at = now
        application.reviewed_by = reviewer
        application.reviewed_at = now if reviewer else None
        application.save(
            update_fields=["status", "approved_at", "reviewed_by", "reviewed_at"])

        self.admit(application.club, application.applicant,
                   join_method=JoinMethod.APPLICATION, application=application)
        return application

    def _send_approval_email(self, application: MembershipApplication, reviewer: User) -> None:
        """The approval email (on top of the in-app notice). Sent synchronously
        for now; a failure is logged, never raised, so the approval stands.
        TODO(celery): send from a task."""
        try:
            email = self.email_service.send_club_email(
                sender=reviewer,
                club=application.club,
                target_users=[application.applicant],
                subject=f'Application approved for {application.club.name}',
            )
        except Exception:
            logger.exception("Approval email failed for application %s", application.id)
            return
        if not email:
            logger.error(
                f"Unable to send email for application {application.id}")

    def reject_application(self, application: MembershipApplication, reviewer: User) -> MembershipApplication:
        self.authorize(self.policy_for(
            application.club).can_review_application())
        now = timezone.now()

        if application.status not in OPEN_APPLICATION_STATUSES:
            raise ValidationError(
                {"detail": "Only a pending application can be rejected."})

        application.status = ApplicationStatus.REJECTED
        application.rejected_at = now
        application.reviewed_by = reviewer
        application.reviewed_at = now
        application.save(
            update_fields=["status", "rejected_at", "reviewed_by", "reviewed_at"])
        ClubNotifier.application_rejected(application, reviewer)
        return application

    def withdraw_application(self, application: MembershipApplication) -> MembershipApplication:
        self.authorize(self.policy_for(application.club).can_withdraw(
            application, self.require_actor()))
        now = timezone.now()
        application.status = ApplicationStatus.WITHDRAWN
        application.withdrawn_at = now
        application.save(update_fields=["status", "withdrawn_at"])
        return application

    # ---------- Discovery / Stats ----------

    def recommend_for_user(self, user: User) -> QuerySet[Club]:
        """Delegate to repository so the recommendation algorithm lives
        next to the persistence layer that owns the underlying queries."""
        return self.repository.recommend_for_user(user)

    def trending_clubs(self) -> QuerySet[Club]:
        from django.utils import timezone
        from datetime import timedelta

        week_ago = timezone.now() - timedelta(days=7)
        return self.repository.trending(week_ago=week_ago)

    def search_clubs(self, query: str) -> QuerySet[Club]:
        return self.repository.search_public(query)

    def clubs_by_origin(self, origin: str) -> QuerySet[Club]:
        return self.repository.by_origin(origin)

    def get_club_stats(self, club: Club, *, since) -> dict:
        from apps.clubs.models import Event
        self.authorize(self.policy_for(club).can_view(),
                       "You must be a club member to view statistics.")
        from apps.posts.models import Post

        member_count = club.members.count()
        post_count = club.posts.count()
        event_count = club.events.count()

        roles_data = [
            {
                "role_id": str(role.id),
                "role_name": role.name,
                "user_count": role.user_count() if hasattr(role, "user_count") else 0,
                "color": role.color,
                "is_default": role.is_default,
            }
            for role in club.roles.all()
        ]

        recent_posts = Post.objects.filter(
            club=club, created_at__gte=since).count()
        recent_events = Event.objects.filter(
            club=club, created_at__gte=since).count()
        new_members = Membership.objects.filter(
            club=club, joined_at__gte=since).count()

        engagement_rate = 0
        if member_count > 0:
            engagement_rate = min(
                100, (recent_posts + recent_events) / member_count * 100)

        return {
            "member_count": member_count,
            "post_count": post_count,
            "event_count": event_count,
            "roles_data": roles_data,
            "recent_posts": recent_posts,
            "recent_events": recent_events,
            "new_members": new_members,
            "engagement_rate": round(engagement_rate, 2),
        }

    # ---------- Media ----------

    def upload_media(self, club: Club, file: UploadedFile | None, kind: str) -> Club:
        """Avatar/banner upload for people with club.settings."""
        self.authorize(self.policy_for(club).can_edit_settings(),
                       "You do not have permission to update club media.")
        return self._store_media(club, file, kind)

    def _store_media(self, club: Club, file: UploadedFile | None, kind: str) -> Club:
        from cloudinary import uploader
        from apps.media.models import Media, MediaRole
        from django.contrib.contenttypes.models import ContentType

        if file is None:
            return club

        role_map = {"avatar": MediaRole.AVATAR, "banner": MediaRole.BANNER}
        role = role_map.get(kind, MediaRole.OTHER)

        upload = uploader.upload(file, folder=f"clubs/{club.id}")

        Media.objects.create(
            content_type=ContentType.objects.get_for_model(club),
            object_id=club.id,
            file=upload['url'],
            role=role,
        )
        return club

    def clear_media(self, club: Club, kind: str) -> Club:
        """Remove the club's avatar or banner Media record (row only, no storage/Cloudinary deletion)."""
        from apps.media.models import Media, MediaRole
        self.authorize(self.policy_for(club).can_edit_settings(),
                       "You do not have permission to delete club media.")
        from django.contrib.contenttypes.models import ContentType

        role_map = {"avatar": MediaRole.AVATAR, "banner": MediaRole.BANNER}
        role = role_map.get(kind)
        if role is None:
            return club

        Media.objects.filter(
            content_type=ContentType.objects.get_for_model(club),
            object_id=club.id,
            role=role,
        ).delete()

        return club

    # ---------- Membership ----------

    def list_members(
        self,
        club: Club,
        *,
        role_name: str | None = None,
        search: str | None = None,
        sort_by: str = "joined_at",
        order: str = "desc",
    ) -> QuerySet[Membership]:
        self.authorize(self.policy_for(club).can_view(),
                       "You must be a club member to view members.")
        return self.membership_repository.list_for_club(
            club,
            role_name=role_name,
            search=search,
            sort_by=sort_by,
            order=order,
        )

    def search_members(self, club: Club, query: str) -> QuerySet[Membership]:
        """Members-only search by username, email or name."""
        from django.db.models import Q
        self.authorize(self.policy_for(club).can_access_member_area())
        return (
            self.membership_repository.filter(club=club, left_at__isnull=True)
            .filter(
                Q(user__username__icontains=query)
                | Q(user__first_name__icontains=query)
                | Q(user__last_name__icontains=query)
                | Q(user__email__icontains=query)
            )
            .select_related("user", "club", "primary_role")
            .prefetch_related("roles")
            .order_by("user__username")
        )

    # ---------- Posts ----------

    def list_posts(self, club: Club, *, media_only: bool = False):
        """Club posts for anyone who can view the club."""
        from apps.posts.models import Post
        decision = self.policy_for(club).can_view()
        if not decision.allowed and club.privacy == Visibility.SECRET:
            # Same as the club page: secret clubs don't exist for outsiders.
            from rest_framework.exceptions import NotFound
            raise NotFound("Club not found.")
        self.authorize(decision, "This is a private club. Join to view posts")
        posts = Post.objects.filter(
            club=club, deleted_at__isnull=True).select_related("author", "club")
        if media_only:
            posts = posts.filter(media__isnull=False)
        return posts

    # ---------- Permissions catalogue ----------

    def club_permissions(self, club: Club):
        """Every permission a role in this club can hold, for governance members."""
        self.authorize(self.policy_for(club).can_view_permissions())
        return ClubPermission.objects.all().order_by("weight", "codename")
