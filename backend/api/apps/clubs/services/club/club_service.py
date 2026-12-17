import json
from django.contrib.contenttypes.models import ContentType
from apps.clubs.services.role_service import RoleService
from apps.clubs.dtos.club_create import ClubUpdateSettingsDTO
from apps.clubs.models import MembershipScope, ClubAccess
from apps.clubs.models.club.club import _ALLOWED_ACCESS
from rest_framework.exceptions import PermissionDenied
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



def _first_message(exc) -> str:
    """The first readable message in a DRF ValidationError/PermissionDenied."""
    detail = getattr(exc, "detail", exc)
    while isinstance(detail, (dict, list)) and detail:
        detail = next(iter(detail.values())) if isinstance(detail, dict) else detail[0]
    return str(detail)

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

    def _get_object(self, pk: int) -> Club:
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

    def get_club(self, pk: int | str) -> Club:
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

    def update_settings(self, pk: int, dto: ClubUpdateSettingsDTO) -> Club:
        club = self._get_object(pk)
        self.authorize(self.policy_for(club).can_edit_settings())
        if dto.status != club.status:
            self._check_status_change(club, dto.status)

        allowed = _ALLOWED_ACCESS.get(dto.privacy, ())
        if dto.access not in allowed:
            raise ValidationError(
                {
                    "detail": (
                        f"'{dto.access}' is not valid for a "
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

    # ---------- Settings page ----------

    def settings_overview(self, club: Club) -> Club:
        """Everything the settings page shows (club.settings)."""
        self.authorize(self.policy_for(club).can_edit_settings())
        self.preferences(club)  # make sure the row exists
        return club

    def update_preferences(self, club: Club, data: dict):
        """Notification settings (club.settings)."""
        self.authorize(self.policy_for(club).can_edit_settings())
        prefs = self.preferences(club)
        for field, value in data.items():
            setattr(prefs, field, value)
        if data:
            prefs.save(update_fields=[*data.keys(), "updated_at"])
        return prefs

    # ---------- Joining: who sees the club, who can join and how ----------

    #: Joining settings stored on ClubPreference; the rest live on Club
    JOINING_PREF_FIELDS = ("application_decision", "allow_reapplication",
                           "requires_interview", "leave_application")

    def joining(self, club: Club) -> Club:
        """Settings > Joining (club.settings)."""
        self.authorize(self.policy_for(club).can_edit_settings())
        self.preferences(club)  # make sure the row exists
        return club

    def update_joining(self, club: Club, data: dict) -> Club:
        """Privacy, scope, access, the application options and leaving,
        saved together so their rules are checked together (club.settings).

        Switching away from applications keeps the ones still waiting: they
        stay in the queue and can be decided (see modules.enabled_modules)."""
        from apps.clubs.modules import forget_modules
        self.authorize(self.policy_for(club).can_edit_settings())

        privacy = data.get("privacy", club.privacy)
        access = data.get("access", club.access)
        scope = data.get("scope", club.scope)

        allowed = _ALLOWED_ACCESS.get(privacy, ())
        if access not in allowed:
            labels = ", ".join(ClubAccess(m).label for m in allowed)
            raise ValidationError({"access": (
                f"A {Visibility(privacy).label.lower()} club can only use: {labels}.")})
        if not club.origin and scope != MembershipScope.OPEN:
            raise ValidationError({"scope": (
                "Only clubs with an institute can limit who joins. This club is open to everyone.")})

        with transaction.atomic():
            club_fields = [f for f in ("privacy", "access", "scope")
                           if f in data and getattr(club, f) != data[f]]
            if club_fields:
                club = self.repository.update(club, **{f: data[f] for f in club_fields})
                bump_clubs_list_version()

            prefs = self.preferences(club)
            pref_fields = [f for f in self.JOINING_PREF_FIELDS
                           if f in data and getattr(prefs, f) != data[f]]
            for f in pref_fields:
                setattr(prefs, f, data[f])
            if pref_fields:
                prefs.save(update_fields=[*pref_fields, "updated_at"])
        forget_modules(club)
        return club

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
        from apps.clubs.models import ClubUnit, ClubPreference, ClubPreset, Role
        from apps.clubs.modules import PRESETS
        from apps.clubs.permission_registry import Module

        logger.info(f"Creating club with data: {dto}")
        preset = PRESETS.get(dto.preset) or PRESETS[ClubPreset.SIMPLE]

        with transaction.atomic():

            department_templates = dto.departments
            logger.info(f"Department templates: {department_templates}")

            club = self.repository.create(
                owner=owner,
                name=dto.name,
                about=dto.about,
                privacy=dto.privacy,
                scope=dto.scope,
                access=dto.access,
                origin=dto.origin,
            )

            modules = set(preset.modules)
            # Picked department templates need Units, whatever the preset says.
            if department_templates:
                modules.add(Module.UNITS)

            for department_template in department_templates:
                ClubUnit.objects.create(
                    club=club,
                    name=department_template.name,
                )

            if dto.avatar:
                self._store_media(club, dto.avatar, "avatar")

            if dto.banner:
                self._store_media(club, dto.banner, "banner")

            ClubPreference.objects.create(
                club=club,
                requires_interview=preset.requires_interview,
                leave_application=preset.leave_application,
                units_enabled=Module.UNITS in modules,
                unit_label=preset.unit_label,
            )

            # Unit-only permissions (unit.lead) don't belong on a club-wide role
            from apps.clubs.permission_registry import REGISTRY, Scope
            permissions = ClubPermission.objects.filter(
                codename__in=[c for c, d in REGISTRY.items() if Scope.CLUB in d.scopes])

            self.role_repository.get_or_create_everyone_role(club)
            role = self.role_repository.get_or_create_default_owner_role(
                club, permissions=permissions)

            for seed in preset.roles:
                seeded = Role.objects.create(
                    club=club, name=seed.name, color=seed.color, scope=seed.scope)
                seeded.permissions.set(
                    ClubPermission.objects.filter(codename__in=[str(c) for c in seed.permissions]))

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
            # Joining another way (instant, invite) settles any application
            # still open, so it doesn't sit in the reviewers' queue.
            open_apps = club.applications.filter(
                applicant=user, status__in=OPEN_APPLICATION_STATUSES)
            if application is not None:
                open_apps = open_apps.exclude(pk=application.pk)
            open_apps.update(status=ApplicationStatus.APPROVED, approved_at=timezone.now())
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

    # ---------- Reviewing applications ----------
    #
    #   pending ──interview──> interview_scheduled ──approve──> approved (member)
    #      │                                                 ╲
    #      └──────────────approve (no interview needed)──────> approved
    #   pending / interview_scheduled ──reject──> rejected
    #
    # With interviews on (requires_interview), a pending application must go
    # through the interview before it can be approved.

    BULK_ACTIONS = ("approve", "interview", "reject")

    def bulk_review(self, club: Club, action: str, application_ids: list,
                    *, unit_ids: list | None = None) -> dict:
        """Apply one review action to many applications. Each one is checked
        on its own: the ones that can't take the action are skipped with the
        reason, the rest go through.

        Returns {"done": [ids], "skipped": [{"id", "reason"}]}."""
        if action not in self.BULK_ACTIONS:
            raise ValidationError({"action": f"Use one of: {', '.join(self.BULK_ACTIONS)}."})
        self.authorize(self.policy_for(club).can_review_application())
        reviewer = self.require_actor()
        units = self._units_for_placement(club, unit_ids) if action == "approve" else []

        applications = list(club.applications.filter(id__in=application_ids)
                            .select_related("applicant", "club"))
        found = {a.pk for a in applications}
        skipped = [{"id": int(i), "reason": "Not found in this club."}
                   for i in dict.fromkeys(application_ids) if int(i) not in found]
        done = []
        # TODO(celery): run this loop in a task; each approval sends an email.
        for application in applications:
            try:
                if action == "approve":
                    self.approve_application(application, reviewer, units=units)
                elif action == "interview":
                    self.interview_application(application, reviewer)
                else:
                    self.reject_application(application, reviewer)
                done.append(application.pk)
            except (ValidationError, PermissionDenied) as exc:
                skipped.append({"id": application.pk, "reason": _first_message(exc)})
        return {"done": done, "skipped": skipped}

    def bulk_approve(self, club: Club, application_ids: list) -> int:
        """Kept for older callers; see bulk_review."""
        return len(self.bulk_review(club, "approve", application_ids)["done"])

    def bulk_reject(self, club: Club, application_ids: list) -> int:
        """Kept for older callers; see bulk_review."""
        return len(self.bulk_review(club, "reject", application_ids)["done"])

    def _units_for_placement(self, club: Club, unit_ids: list | None) -> list:
        """Units a reviewer picked to place an approved applicant in. Optional:
        an empty pick places nobody. Needs Units on and, for each unit, the
        right to change who is in it (units.assign, or members.manage there)."""
        if not unit_ids:
            return []
        from apps.clubs.models import ClubUnit
        from apps.clubs.modules import is_enabled
        from apps.clubs.permission_registry import Module
        from apps.clubs.services.unit_service import UnitService
        if not is_enabled(club, Module.UNITS):
            raise ValidationError({"unit_ids": "Turn on Units in Settings > Modules first."})
        units = list(ClubUnit.objects.filter(club=club, pk__in=unit_ids, archived_at__isnull=True))
        if len(units) != len(set(map(int, unit_ids))):
            raise ValidationError({"unit_ids": "Some of these units don't exist or are archived."})
        unit_service = UnitService(actor=self.require_actor())
        actor = unit_service.actor_membership(club)
        for unit in units:
            unit_service._require_assign_in(actor, unit)
        return units

    def interview_application(self, application: MembershipApplication, reviewer: User) -> MembershipApplication:
        """pending -> interview_scheduled (the club interviews applicants)."""
        from apps.clubs.modules import is_enabled
        from apps.clubs.permission_registry import Module
        self.authorize(self.policy_for(application.club).can_review_application())
        if application.status != ApplicationStatus.PENDING:
            raise ValidationError({"detail": "Only a pending application can move to interview."})
        if not is_enabled(application.club, Module.INTERVIEWS):
            raise ValidationError({"detail": (
                "This club doesn't interview applicants. Turn on interviews in Settings > Joining.")})
        # TODO: interview scheduling (date, interviewer, notification).
        application.status = ApplicationStatus.INTERVIEW_SCHEDULED
        application.reviewed_by = reviewer
        application.reviewed_at = timezone.now()
        application.save(update_fields=["status", "reviewed_by", "reviewed_at"])
        ClubNotifier.interview_scheduled(application, reviewer)
        return application

    def approve_application(self, application: MembershipApplication, reviewer: User,
                            *, units: list | None = None,
                            unit_ids: list | None = None) -> MembershipApplication:
        """Approve and admit the applicant, optionally placing them in units.

        With interviews on, a pending application has to go through the
        interview first (interview_application)."""
        self.authorize(self.policy_for(
            application.club).can_review_application())

        if application.status not in OPEN_APPLICATION_STATUSES:
            raise ValidationError(
                {"detail": "Only a pending application can be approved."})

        prefs = self.preferences(application.club)
        if application.status == ApplicationStatus.PENDING and prefs.requires_interview:
            raise ValidationError({"detail": (
                "This club interviews applicants first. Move the application to interview.")})

        if units is None:
            units = self._units_for_placement(application.club, unit_ids)

        with transaction.atomic():
            application = self._admit_application(application, reviewer=reviewer)
            if units:
                from apps.clubs.models import UnitMembership
                membership = self.membership_repository.get_queryset().get(
                    club=application.club, user=application.applicant)
                for unit in units:
                    UnitMembership.objects.get_or_create(membership=membership, unit=unit)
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
        """The approval email (on top of the in-app notice). It is queued and
        sent after the approval commits (by Celery when EMAIL_SEND_ASYNC is
        on); a failure is logged, never raised, so the approval stands."""
        try:
            self.email_service.send_membership_approval(application, reviewer)
        except Exception:
            logger.exception("Approval email failed for application %s", application.id)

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

    _MEDIA_ROLES = {"avatar": "avatar", "banner": "banner"}

    def _store_media(self, club: Club, file: UploadedFile | None, kind: str) -> Club:
        """Upload a new avatar/banner through MediaService (local disk in dev,
        Cloudinary in prod). The newest one is shown; older ones are kept so
        they can be picked again."""
        from apps.media.services import MediaService

        role = self._MEDIA_ROLES.get(kind)
        if file is None or role is None:
            return club
        MediaService(actor=self.actor).upload(file, targets=club, role=role)
        return club

    def clear_media(self, club: Club, kind: str) -> Club:
        """Stop showing the club's avatar or banner. The rows are soft-removed;
        the files stay in storage."""
        from apps.media.services import MediaService
        self.authorize(self.policy_for(club).can_edit_settings(),
                       "You do not have permission to delete club media.")
        role = self._MEDIA_ROLES.get(kind)
        if role is None:
            return club
        MediaService(actor=self.actor).remove_role(club, role)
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
            self.membership_repository.filter(club=club, left_at__isnull=True,
                                              user__deactivated_at__isnull=True)
            .filter(
                Q(user__username__icontains=query)
                | Q(user__name__icontains=query)
                | Q(user__email__icontains=query)
            )
            .select_related("user", "club", "primary_role")
            .prefetch_related("roles")
            .order_by("user__username")
        )

    # ---------- Posts ----------

    def list_posts(self, club: Club, *, media_only: bool = False, unit_id=None):
        """Club posts for anyone who can view the club; `unit_id` keeps the
        posts filed under that unit and the units under it."""
        decision = self.policy_for(club).can_view()
        if not decision.allowed and club.privacy == Visibility.SECRET:
            # Same as the club page: secret clubs don't exist for outsiders.
            from rest_framework.exceptions import NotFound
            raise NotFound("Club not found.")
        self.authorize(decision, "This is a private club. Join to view posts")
        from apps.posts.repository import PostRepository
        repo = PostRepository()
        posts = repo.club_roots(club)
        if media_only:
            posts = posts.filter(media__isnull=False).distinct()
        if unit_id:
            from apps.clubs import units as unit_rules
            from apps.clubs.models import ClubUnit
            unit = ClubUnit.objects.filter(club=club, pk=unit_id).first()
            ids = ({unit.pk} | unit_rules.descendant_ids(unit)) if unit else set()
            posts = posts.filter(unit_id__in=ids)
        posts = repo.cards(posts)
        return posts

    # ---------- Permissions catalogue ----------

    def club_permissions(self, club: Club):
        """Every permission a role in this club can hold, for governance
        members. Permissions of modules that are off are left out."""
        from apps.clubs.modules import enabled_modules
        from apps.clubs.permission_registry import REGISTRY, is_available
        self.authorize(self.policy_for(club).can_view_permissions())
        modules = enabled_modules(club)
        codenames = [c for c in REGISTRY if is_available(c, modules)]
        return ClubPermission.objects.filter(codename__in=codenames).order_by("weight", "codename")

    # ---------- Modules ----------

    def modules(self, club: Club) -> Club:
        """The club's modules and unit word. Any member can read them (the
        frontend hides pages with them)."""
        self.authorize(self.policy_for(club).can_access_member_area())
        return club

    def update_modules(self, club: Club, *, modules: dict[str, bool] | None = None,
                       unit_label: str | None = None) -> Club:
        """Switch feature modules (only Units for now) and rename units
        (club.settings). Applications, interviews and leave requests follow
        the joining settings instead (update_joining). Nothing is deleted: a
        module that is off only hides its pages, refuses its endpoints and
        makes its permissions grant nothing."""
        from apps.clubs.modules import FEATURE_FIELDS, forget_modules, preferences_of

        self.authorize(self.policy_for(club).can_edit_settings())
        prefs = preferences_of(club)
        modules = {str(k): bool(v) for k, v in (modules or {}).items()}

        unknown = set(modules) - {str(m) for m in FEATURE_FIELDS}
        if unknown:
            raise ValidationError({"modules": (
                f"These can't be switched here: {', '.join(sorted(unknown))}. "
                "Applications, interviews and leave requests follow Settings > Joining.")})

        changed: list[str] = []
        for module, on in modules.items():
            field = FEATURE_FIELDS[module]
            if getattr(prefs, field) != on:
                setattr(prefs, field, on)
                changed.append(field)

        if unit_label is not None:
            label = unit_label.strip()
            if not label:
                raise ValidationError({"unit_label": "Give units a name, such as Departments or Teams."})
            if label != prefs.unit_label:
                prefs.unit_label = label
                changed.append("unit_label")

        if changed:
            prefs.save(update_fields=[*changed, "updated_at"])
            forget_modules(club)
        return club
