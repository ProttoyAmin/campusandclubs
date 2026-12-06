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
from core.views import PolicyMixin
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
from apps.clubs.models.membership.form.enums import ApplicationStatus
from apps.taxonomy.models import Form
from ...services.application_service import ApplicationService
from apps.communications.services.email.email_service import EmailService
from apps.clubs.utils.cache import bump_clubs_list_version

logger = logging.getLogger(__name__)


class ClubService(PolicyMixin[ClubPolicy, Club], BaseService[Club, ClubRepository]):
    """Club service class for managing club operations"""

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

    def update_settings(self, pk: UUID, dto: ClubUpdateSettingsDTO) -> Club:
        club = self._get_object(pk)

        allowed = _ALLOWED_JOIN_MODES.get(club.privacy, ())
        if dto.join_mode not in allowed:
            raise ValidationError(
                {
                    "detail": (
                        f"'{dto.join_mode}' is not valid for a "
                        f"'{club.privacy}' club. Allowed: {', '.join(allowed)}."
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
                origin=dto.origin,
            )

            for department_template in department_templates:
                ClubDepartment.objects.create(
                    club=club,
                    name=department_template.name,
                )

            if dto.avatar:
                self.upload_media(club, dto.avatar, "avatar")

            if dto.banner:
                self.upload_media(club, dto.banner, "banner")

            ClubPreference.objects.create(
                club=club
            )

            permissions = ClubPermission.objects.all()

            self.role_repository.get_or_create_everyone_role(club)
            role = self.role_repository.get_or_create_default_owner_role(
                club, permissions=permissions)
            membership = self.membership_repository.create(
                user=owner, club=club)
            self.membership_repository.add_role(
                membership, role)

        bump_clubs_list_version()
        return club

    def get_club_detail(self, club_pk, viewer: User) -> Club:
        return self.repository.with_list_annotations(self.repository.get_queryset().filter(pk=club_pk), viewer).get()

    def join_club(self, club: Club, user: User) -> Membership:

        existing = self.membership_repository.filter(
            club=club, user=user).first()

        if existing:
            if existing.left_at is None:
                raise ValidationError(
                    {"detail": "You are already an active member of this club."})
            return self.rejoin(existing)

        return self.membership_repository.create_membership(club, user)

    @staticmethod
    def rejoin(membership: Membership) -> Membership:
        with transaction.atomic():
            membership.left_at = None
            # TODO: Re-add default role to membership

            # membership.roles.
            # membership.primary_role = default_role
            membership.full_clean()
            membership.save(update_fields=["left_at"])
        return membership

    def leave_club(self, club: Club, actor: User):
        from apps.clubs.models import ClubPreference

        decision = self.get_policy(actor, club).can_leave()

        preferences = ClubPreference.objects.filter(club=club).first()

        if preferences and preferences.leave_application:
            ...    # TODO: Implement leave application

        if decision.allowed:
            membership = self.membership_repository.get_queryset().get(
                club=club, user=actor, left_at__isnull=True
            )
            return self.membership_repository.leave(membership)

        raise ValidationError({"detail": decision.reason})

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

        if self.membership_application_repository.application_exists(club, user):
            raise ValidationError(
                {"detail": "You already have a pending application for this club."}
            )

        if not club.preferences.allow_reapplication and self.membership_application_repository.application_exists(club, user, status=ApplicationStatus.REJECTED):
            raise ValidationError(
                {"detail": "This club isn't taking re-applications."}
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
        policy = self.get_policy(created_by, club)
        decision = policy.can_manage_forms()
        if not decision.allowed:
            raise ValidationError({"detail": decision.reason})

        existing: Form | None = self.form_repository.filter(
            content_type=ContentType.objects.get_for_model(club), is_active=True).first()

        if existing:
            # raise ValidationError({"detail": 'ALREADY EXISTS'})
            existing.is_active = False
            existing.save()

        return self.form_repository.create_form_for(
            target=club,
            title=title,
            created_by=created_by,
            questions=questions,
        )

    def get_club_form(self, club: Club) -> Form | None:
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

    def get_membership_applications(self, club: Club) -> QuerySet[MembershipApplication]:
        return self.membership_application_repository.get_membership_applications(club)

    def approve_application(self, application: MembershipApplication, reviewer: User) -> MembershipApplication:
        now = timezone.now()
        if application.status != ApplicationStatus.PENDING:
            raise ValidationError(
                {"detail": "Only a pending application can be approved."})

        application.status = ApplicationStatus.APPROVED
        application.approved_at = now
        application.reviewed_by = self.actor
        application.reviewed_at = now
        application.save(
            update_fields=["status", "approved_at", "reviewed_by", "reviewed_at"])

        # default_role = self.role_repository.get_or_create_default_member_role(
        #     application.club)

        membership = self.membership_repository.create(
            user=application.applicant,
            club=application.club,
            application=application
        )
        # if default_role:
        #     membership.add_role(default_role, set_as_primary=True)

        email = self.email_service.send_club_email(
            sender=reviewer,
            club=application.club,
            target_users=[application.applicant],
            subject=f'Application approved for {application.club.name}',
        )

        if not email:
            logger.error(
                f"Unable to send email for application {application.id}")

        return application

    def reject_application(self, application: MembershipApplication, reviewer: User) -> MembershipApplication:
        now = timezone.now()

        if application.status != ApplicationStatus.PENDING:
            raise ValidationError(
                {"detail": "Only a pending application can be rejected."})

        application.status = ApplicationStatus.REJECTED
        application.rejected_at = now
        application.reviewed_by = reviewer
        application.reviewed_at = now
        application.save(
            update_fields=["status", "rejected_at", "reviewed_by", "reviewed_at"])
        return application

    def withdraw_application(self, application: MembershipApplication) -> MembershipApplication:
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
        return self.membership_repository.list_for_club(
            club,
            role_name=role_name,
            search=search,
            sort_by=sort_by,
            order=order,
        )
