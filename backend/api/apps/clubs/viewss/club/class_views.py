"""
Club class-based views: list/create/detail, settings, media, application
forms and roles.

Thin views: validate input with a serializer, call one service method,
serialize the result. Authorization lives in the services (ClubPolicy via
`service.authorize(...)`); a denied action raises PermissionDenied, which
the API exception handler renders.
"""
from collections.abc import Sequence
from typing import Any

from django.conf import settings
from django.db.models import QuerySet
from core.policies.public_access import PublicReadOnly
from rest_framework import generics, permissions, serializers, status
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import GenericViewSet

from core.mixins import PrivateResponseMixin, ServiceMixin
from core.pagination import StandardResultsSetPagination
from core.response.api_response import ApiResponse
from apps.clubs.dtos import ClubListFilters
from apps.clubs.dtos.club_create import ClubCreateDTO, ClubUpdateSettingsDTO
from apps.clubs.models import Club, Role
from apps.clubs.models.club.department_templates import DepartmentTemplate
from apps.clubs.schema import club_list_schema
from apps.clubs.serializer import (
    ClubAvatarUploadSerializer,
    ClubBannerUploadSerializer,
    ClubCreateSerializer,
    ClubDetailSerializer,
    ClubSerializer,
    ClubUpdateSerializer,
)
from apps.clubs.serializer.club.club import ClubPrivateSerializer, DepartmentTemplateSerializer
from apps.clubs.serializer.club.club_details import ClubPreferenceSerializer
from apps.clubs.serializer.club.settings import (
    ClubJoiningSerializer,
    ClubModulesUpdateSerializer,
    ClubPreferenceUpdateSerializer,
    ClubProfileUpdateSerializer,
    ClubSettingsSerializer,
    ClubStatusUpdateSerializer,
)
from apps.clubs.serializer.forms import FormCreateSerializer, FormRetrieveSerializer, FormSerializers
from apps.clubs.serializer.membership.m_serializers import MembershipSerializer
from apps.clubs.serializer.role_serializers import RoleAssignSerializer, RoleDetailSerializer, RoleSerializer
from apps.clubs.serializers import RoleCreateUpdateSerializer
from apps.clubs.services.club.club_service import ClubService
from apps.clubs.services.role_service import RoleService
from core.views.base import current_user

__all__ = [
    # club
    "DepartmentTemplateListView",
    "ClubListCreateView",
    "ClubRetrieveUpdateDestroyAPIView",
    "ClubSettingsViewset",
    "ClubMediaUploadView",
    # application forms
    "AF_ListCreateAPIView",
    "AF_RetrieveAPIView",
    # roles
    "ListCreateRoleAPIView",
    "RetreiveRoleAPIView",
    "RoleMembersAPIView",
    "AssignRoleAPIView",
    # club posts
    "ClubPostRemoveAPIView",
]


# ===========================================================================
# Club
# ===========================================================================

class DepartmentTemplateListView(generics.ListAPIView):
    """GET /clubs/department-templates/"""
    queryset = DepartmentTemplate.objects.all()
    serializer_class = DepartmentTemplateSerializer


class ClubListCreateView(ServiceMixin[ClubService], generics.ListCreateAPIView[Club]):
    """
    GET  /clubs/ -> clubs visible to the viewer (public, plus closed/secret ones they joined).
         Query params: search, privacy, origin, joined=true
    POST /clubs/ -> create a club (signed-in users).
    """
    service_class = ClubService
    pagination_class = StandardResultsSetPagination

    def get_serializer_class(self) -> type[ClubCreateSerializer] | type[ClubSerializer]:
        return ClubCreateSerializer if self.request.method == "POST" else ClubSerializer

    def get_permissions(self) -> Sequence[permissions.BasePermission]:
        if self.request.method == "POST":
            return [permissions.IsAuthenticated()]
        return [permissions.AllowAny()]

    def get_queryset(self) -> QuerySet[Club]:
        return self.get_service().exclude_secret_clubs()

    @club_list_schema
    def list(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        filters = ClubListFilters(
            joined=request.query_params.get("joined", "").lower() == "true",
            search=request.query_params.get("search"),
            privacy=request.query_params.get("privacy"),
            origin=request.query_params.get("origin"),
        )
        service = self.get_service()
        clubs = service.list_clubs(
            viewer=current_user(request), filters=filters)

        page = self.paginate_queryset(clubs)
        return self.get_paginated_response(self.get_serializer(page, many=True).data)

    def create(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        service = self.get_service()
        owner = service.require_actor()
        club = service.create_club(
            owner=owner, dto=ClubCreateDTO.from_validated_data(serializer.validated_data))
        club = service.get_club_detail(club.pk, viewer=owner)

        return Response(self.get_serializer(club).data, status=status.HTTP_201_CREATED)


class ClubRetrieveUpdateDestroyAPIView(
    ServiceMixin[ClubService],
    PrivateResponseMixin[Club],
    generics.RetrieveUpdateDestroyAPIView[Club],
):
    """
    GET    /clubs/<pk>/ or /clubs/<slug>/ -> details (private clubs get a preview)
    PUT    /clubs/<pk>/                  -> club.settings
    DELETE /clubs/<pk>/                  -> owner only
    """
    service_class = ClubService
    # Visitors can read the club page (see core.policies.public_access).
    permission_classes = [PublicReadOnly]
    private_detail_message = "This club is private"
    private_serializer_class = ClubPrivateSerializer

    def get_queryset(self) -> QuerySet[Club]:
        # Secret clubs included: the service shows them to members and 404s everyone else.
        return self.get_service().repository.get_queryset()

    def get_serializer_class(self) -> type[serializers.BaseSerializer[Club]]:
        if self.request.method in ("PUT", "PATCH"):
            return ClubUpdateSerializer
        return ClubDetailSerializer

    def retrieve(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        club = self.get_object()
        if not self.get_service().can_see_full_club(club):
            return self.get_private_payload(club, request)
        return Response(self.get_serializer(club).data)

    def update(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        club = self.get_object()
        serializer = self.get_serializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        updated = self.get_service().update_settings(
            club.pk, dto=ClubUpdateSettingsDTO.for_club(club, serializer.validated_data))
        return Response(self.get_serializer(updated).data, status=status.HTTP_200_OK)

    def destroy(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        self.get_service().delete_club(self.get_object())
        return Response(status=status.HTTP_204_NO_CONTENT)


class ClubSettingsViewset(ServiceMixin[ClubService], GenericViewSet[Club]):
    """
    GET   /clubs/<pk>/settings/                   -> the whole settings page (club.settings)
    GET   /clubs/<pk>/settings/joining/           -> privacy, scope, access, application
    PATCH /clubs/<pk>/settings/joining/              options and leaving (club.settings)
    GET   /clubs/<pk>/settings/preferences/       -> notifications (club.settings)
    PATCH /clubs/<pk>/settings/preferences/       -> notifications (club.settings)
    PATCH /clubs/<pk>/settings/profile/           -> name, about, rules, category, public posts (club.settings)
    PATCH /clubs/<pk>/settings/status/            -> active / paused (owner only)
    GET   /clubs/<pk>/settings/modules/           -> modules and unit word (any member)
    PATCH /clubs/<pk>/settings/modules/           -> switch Units, rename units (club.settings)
    Media lives at /clubs/<pk>/settings/media/ (ClubMediaUploadView).
    """
    service_class = ClubService
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self) -> QuerySet[Club]:
        return self.get_service().repository.get_queryset()

    def _club(self) -> Club:
        return self.get_service().get_club(self.kwargs["pk"])

    def list(self, request: Request, pk=None) -> Response:
        club = self.get_service().settings_overview(self._club())
        return Response(ClubSettingsSerializer(club, context={"request": request}).data)

    @action(detail=False, methods=["get", "patch"], url_path="preferences",
            serializer_class=ClubPreferenceUpdateSerializer)
    def preferences(self, request: Request, pk=None) -> Response:
        service = self.get_service()
        club = self._club()
        if request.method == "GET":
            service.authorize(service.policy_for(club).can_edit_settings())
            return Response(ClubPreferenceSerializer(service.preferences(club)).data)

        serializer = self.get_serializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        prefs = service.update_preferences(
            club, dict(serializer.validated_data))
        return Response(ClubPreferenceSerializer(prefs).data, status=status.HTTP_200_OK)

    @action(detail=False, methods=["get", "patch"], url_path="joining",
            serializer_class=ClubJoiningSerializer)
    def joining(self, request: Request, pk=None) -> Response:
        service = self.get_service()
        club = self._club()
        if request.method == "GET":
            return Response(ClubJoiningSerializer(service.joining(club)).data)

        serializer = self.get_serializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        club = service.update_joining(club, dict(serializer.validated_data))
        return Response(ClubJoiningSerializer(club).data, status=status.HTTP_200_OK)

    @action(detail=False, methods=["get", "patch"], url_path="modules",
            serializer_class=ClubModulesUpdateSerializer)
    def modules(self, request: Request, pk=None) -> Response:
        from apps.clubs.modules import module_state
        service = self.get_service()
        club = self._club()
        if request.method == "GET":
            return Response(module_state(service.modules(club)))

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        club = service.update_modules(
            club,
            modules=serializer.validated_data.get("modules"),
            unit_label=serializer.validated_data.get("unit_label"),
        )
        return Response(module_state(club), status=status.HTTP_200_OK)

    @action(detail=False, methods=["patch"], url_path="profile", serializer_class=ClubProfileUpdateSerializer)
    def profile(self, request: Request, pk=None) -> Response:
        serializer = self.get_serializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        club = self.get_service().update_profile(
            self._club(), dict(serializer.validated_data))
        return Response(ClubSettingsSerializer(club, context={"request": request}).data, status=status.HTTP_200_OK)

    @action(detail=False, methods=["patch"], url_path="status", serializer_class=ClubStatusUpdateSerializer)
    def club_status(self, request: Request, pk=None) -> Response:
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        club = self.get_service().update_status(
            self._club(), serializer.validated_data["status"])
        return Response({"status": club.status, "paused_at": club.paused_at}, status=status.HTTP_200_OK)


class ClubMediaUploadView(ServiceMixin[ClubService], APIView):
    """
    POST/PATCH /clubs/<pk>/settings/media/          -> upload `avatar` or `banner` (club.settings)
    DELETE     /clubs/<pk>/settings/media/?type=... -> clear avatar or banner (club.settings)
    """
    service_class = ClubService
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request: Request, pk: str) -> Response:
        return self._upload(request, pk)

    def patch(self, request: Request, pk: str) -> Response:
        return self._upload(request, pk)

    def _upload(self, request: Request, pk: str) -> Response:
        kind = "avatar" if request.FILES.get(
            "avatar") else "banner" if request.FILES.get("banner") else None
        if kind is None:
            return Response(
                {"detail": 'Please provide either "avatar" or "banner" file.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer_cls = ClubAvatarUploadSerializer if kind == "avatar" else ClubBannerUploadSerializer
        serializer_cls(data=request.data).is_valid(raise_exception=True)

        service = self.get_service()
        club = service.get_club(pk)
        service.upload_media(club, request.FILES.get(kind), kind)

        from apps.media.selectors import current_media_url
        return Response(
            {
                "detail": f"{kind.capitalize()} updated successfully.",
                # The new file's URL (local /storage/... in dev, Cloudinary in prod).
                "url": current_media_url(club, kind),
            },
            status=status.HTTP_200_OK,
        )

    def delete(self, request: Request, pk: str) -> Response:
        media_type = request.query_params.get("type")
        if media_type not in ("avatar", "banner"):
            return Response(
                {"detail": 'Please provide "type" parameter as "avatar" or "banner".'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        service = self.get_service()
        service.clear_media(service.get_club(pk), media_type)
        return Response({"detail": f"{media_type.capitalize()} deleted successfully."}, status=status.HTTP_200_OK)


# ===========================================================================
# Application forms
# ===========================================================================

class AF_ListCreateAPIView(ServiceMixin[ClubService], generics.GenericAPIView):
    """
    GET  /clubs/<pk>/application-forms/ -> active form (with questions) or empty;
         for people who could apply, and for forms.manage
    POST /clubs/<pk>/application-forms/ -> create/replace the active form (forms.manage)
    """
    service_class = ClubService
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        return FormCreateSerializer if self.request.method == "POST" else FormSerializers

    def get(self, request: Request, pk: str) -> Response:
        service = self.get_service()
        form = service.get_club_form(service.get_club(pk))
        if form is None:
            return Response(status=status.HTTP_200_OK)
        return Response(FormSerializers(form, context={"request": request}).data, status=status.HTTP_200_OK)

    def post(self, request: Request, pk: str) -> Response:
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        service = self.get_service()
        form = service.set_club_form(
            service.get_club(pk),
            title=serializer.validated_data.get("title", ""),
            questions=serializer.validated_data.get("questions", []),
            created_by=service.require_actor(),
        )
        return Response(FormSerializers(form, context={"request": request}).data, status=status.HTTP_201_CREATED)


class AF_RetrieveAPIView(ServiceMixin[ClubService], generics.GenericAPIView):
    """GET /clubs/<pk>/application-forms/<form_pk>/ -> one form of this club."""
    service_class = ClubService
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = FormRetrieveSerializer

    def get(self, request: Request, pk: str, form_pk: int) -> Response:
        service = self.get_service()
        form = service.get_form(service.get_club(pk), form_pk)
        return Response({"data": self.get_serializer(form).data}, status=status.HTTP_200_OK)


# ===========================================================================
# Roles
# ===========================================================================

class _RoleViewMixin(ServiceMixin[RoleService]):
    service_class = RoleService
    permission_classes = [permissions.IsAuthenticated]

    def club(self) -> Club:
        return ClubService.from_request(self.request).get_club(self.kwargs["pk"])


class ListCreateRoleAPIView(_RoleViewMixin, generics.GenericAPIView):
    """
    GET  /clubs/<pk>/roles/?user_id= -> roles (anyone who can view the club)
    POST /clubs/<pk>/roles/          -> create a role (roles.manage + hierarchy)
    """

    def get_serializer_class(self):
        return RoleCreateUpdateSerializer if self.request.method == "POST" else RoleSerializer

    def get_queryset(self) -> QuerySet[Role]:
        return self.get_service().list_roles(club_pk=self.kwargs["pk"])

    def get(self, request: Request, pk: str) -> Response:
        club = self.club()
        roles = self.get_service().roles_for_club(
            club, user_id=request.query_params.get("user_id"))
        data = RoleSerializer(roles, many=True, context={
                              "request": request}).data
        return Response({
            "club_id": club.id,
            "club_name": club.name,
            "total_roles": len(data),
            "roles": data,
        })

    def post(self, request: Request, pk: str) -> Response:
        club = self.club()
        service = self.get_service()
        # Fail fast on permission before validating the body
        service.ensure_can_manage_roles(service.actor_membership(club))

        serializer = RoleCreateUpdateSerializer(
            data=request.data, context={"request": request, "club": club})
        serializer.is_valid(raise_exception=True)

        # scope ("club", "unit" or "any") is set once, on create
        role = service.create_role(
            club, {**serializer.validated_data, "scope": request.data.get("scope") or "club"})
        return Response({
            "club_id": club.id,
            "club_name": club.name,
            "role": RoleSerializer(role, context={"request": request}).data,
        }, status=status.HTTP_201_CREATED)


class RetreiveRoleAPIView(_RoleViewMixin, APIView):
    """
    GET   /clubs/<pk>/roles/<role_id>/ -> role details (roles.manage)
    PATCH /clubs/<pk>/roles/<role_id>/ -> edit a role (roles.manage + hierarchy)
    """
    serializer_class = RoleDetailSerializer

    def get(self, request: Request, pk: str, role_id: str) -> Response:
        role = self.get_service().role_detail(self.club(), role_id)
        return ApiResponse(RoleDetailSerializer(role, context={"request": request}).data)

    def patch(self, request: Request, pk: str, role_id: str) -> Response:
        service = self.get_service()
        role = service.role_detail(self.club(), role_id)

        serializer = RoleCreateUpdateSerializer(
            role, data=request.data, partial=True, context={"request": request, "club": role.club})
        serializer.is_valid(raise_exception=True)

        updated = service.update_role(role, serializer.validated_data)
        return ApiResponse(RoleDetailSerializer(updated, context={"request": request}).data,
                           message="Role updated successfully.")

    def delete(self, request: Request, pk: str, role_id: str) -> Response:
        service = self.get_service(request)
        service.delete_role(pk, role_id)
        return ApiResponse()


class RoleMembersAPIView(_RoleViewMixin, APIView):
    """GET /clubs/<pk>/roles/<role_id>/members/ -> members holding the role (roles.manage)"""

    def get(self, request: Request, pk: str, role_id: str) -> Response:
        members = self.get_service().role_members(self.club(), role_id)
        return ApiResponse(MembershipSerializer(members, many=True, context={"request": request}).data)


class AssignRoleAPIView(_RoleViewMixin, generics.GenericAPIView):
    """POST   /clubs/<pk>/roles/<role_id>/assign/ {member_ids, unit_id?} -> give the role
    DELETE /clubs/<pk>/roles/<role_id>/assign/ {member_ids, unit_id?} -> take it away
    Both: roles.assign, the role below yours, each member below you.
    With unit_id the role is given inside that unit (UnitService rules)."""
    serializer_class = RoleAssignSerializer

    def get_queryset(self) -> QuerySet[Role]:
        return self.get_service().list_roles(club_pk=self.kwargs["pk"])

    def post(self, request: Request, pk: str, role_id: str) -> Response:
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        unit_id = serializer.validated_data.get("unit_id")
        if unit_id:
            from apps.clubs.services.unit_service import UnitService
            result = UnitService.from_request(request).assign_role(
                pk, role_id, unit_id, serializer.validated_data["member_ids"])
            return ApiResponse(result, message="Role assigned.")

        result = self.get_service().assign_role(
            club_pk=str(self.club().pk),
            role_id=str(role_id),
            member_ids=serializer.validated_data["member_ids"],
        )
        return ApiResponse(result, message="Role assigned.")

    def delete(self, request: Request, pk: str, role_id: str) -> Response:
        """DELETE /clubs/<pk>/roles/<role_id>/assign/ {member_ids} -> take the role away."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        unit_id = serializer.validated_data.get("unit_id")
        if unit_id:
            from apps.clubs.services.unit_service import UnitService
            result = UnitService.from_request(request).unassign_role(
                pk, role_id, unit_id, serializer.validated_data["member_ids"])
            return ApiResponse(result, message="Role removed.")

        result = self.get_service().unassign_role(
            club_pk=str(self.club().pk),
            role_id=str(role_id),
            member_ids=serializer.validated_data["member_ids"],
        )
        return ApiResponse(result, message="Role removed.")


# ===========================================================================
# Club posts: moderation
# ===========================================================================

class ClubPostRemoveAPIView(APIView):
    """
    DELETE /clubs/<pk>/posts/<post_id>/ {reason}
      The author removes their own post (no reason needed). A moderator needs
      posts.manage, must outrank the author and must give a reason; the
      author gets an in-app notice with it.
    """
    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request: Request, pk: str, post_id: str) -> Response:
        from apps.posts.services import PostService
        club = ClubService.from_request(request).get_club(pk)
        reason = request.data.get("reason") if hasattr(
            request, "data") else None
        PostService.from_request(request).remove_club_post(
            club, post_id, reason=reason or request.query_params.get("reason"))
        return Response(status=status.HTTP_204_NO_CONTENT)
