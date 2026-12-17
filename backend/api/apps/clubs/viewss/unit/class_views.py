"""
Units (the club's departments, teams...). Thin views over UnitService,
which holds every permission and rank rule.

    GET    /clubs/<pk>/units/                           tree (?archived=1 adds archived)
    POST   /clubs/<pk>/units/                           create (units.manage)
    GET    /clubs/<pk>/units/<unit_id>/                 one unit
    PATCH  /clubs/<pk>/units/<unit_id>/                 rename, recolour, move
    DELETE /clubs/<pk>/units/<unit_id>/                 archive it and everything under it
    GET    /clubs/<pk>/units/<unit_id>/members/         members with their unit roles
    POST   /clubs/<pk>/units/<unit_id>/members/         {user_ids} add
    DELETE /clubs/<pk>/units/<unit_id>/members/<uid>/   remove
    PUT    /clubs/<pk>/units/<unit_id>/lead/            {user_id | null}

Unit roles are given through the role endpoint with a unit:
POST/DELETE /clubs/<pk>/roles/<role_id>/assign/ {member_ids, unit_id}.
"""
from rest_framework import permissions, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.mixins import ServiceMixin
from core.response.api_response import ApiResponse
from apps.clubs.serializer.unit import (
    UnitLeadSerializer,
    UnitMemberRowSerializer,
    UnitMembersInSerializer,
    UnitSerializer,
    UnitWriteSerializer,
)
from apps.clubs.services.unit_service import UnitService
from apps.clubs import units as unit_rules

__all__ = [
    "UnitListCreateAPIView",
    "UnitDetailAPIView",
    "UnitMembersAPIView",
    "UnitMemberRemoveAPIView",
    "UnitLeadAPIView",
]


class _UnitViewMixin(ServiceMixin[UnitService]):
    service_class = UnitService
    permission_classes = [permissions.IsAuthenticated]

    def unit_payload(self, club_pk, unit_id) -> dict:
        """One unit, shaped like a row of the list."""
        data = self.get_service().list_units(club_pk, include_archived=True)
        unit = next((u for u in data["units"] if u.pk == int(unit_id)), None)
        return UnitSerializer(unit, context=self._context(data)).data if unit else None

    def _context(self, data: dict) -> dict:
        return {"request": self.request, "leads": data["leads"],
                "viewer_permissions": data["viewer_permissions"]}


class UnitListCreateAPIView(_UnitViewMixin, APIView):
    def get(self, request: Request, pk: str) -> Response:
        archived = request.query_params.get("archived") in ("1", "true", "yes")
        data = self.get_service().list_units(pk, include_archived=archived)
        return ApiResponse({
            "unit_label": data["unit_label"],
            "max_depth": unit_rules.UNIT_MAX_DEPTH,
            "units": UnitSerializer(data["units"], many=True, context=self._context(data)).data,
        })

    def post(self, request: Request, pk: str) -> Response:
        serializer = UnitWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        unit = self.get_service().create_unit(pk, serializer.validated_data)
        return ApiResponse(self.unit_payload(pk, unit.pk), message="Unit created.",
                           status_code=status.HTTP_201_CREATED)


class UnitDetailAPIView(_UnitViewMixin, APIView):
    def get(self, request: Request, pk: str, unit_id: str) -> Response:
        payload = self.unit_payload(pk, unit_id)
        if payload is None:
            from rest_framework.exceptions import NotFound
            raise NotFound("Unit not found.")
        return ApiResponse(payload)

    def patch(self, request: Request, pk: str, unit_id: str) -> Response:
        serializer = UnitWriteSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        unit = self.get_service().update_unit(pk, unit_id, serializer.validated_data)
        return ApiResponse(self.unit_payload(pk, unit.pk), message="Unit updated.")

    def delete(self, request: Request, pk: str, unit_id: str) -> Response:
        count = self.get_service().archive_unit(pk, unit_id)
        return ApiResponse({"archived": count}, message="Unit archived.")


class UnitMembersAPIView(_UnitViewMixin, APIView):
    def get(self, request: Request, pk: str, unit_id: str) -> Response:
        _, rows = self.get_service().unit_members(pk, unit_id)
        return ApiResponse(UnitMemberRowSerializer(rows, many=True, context={"request": request}).data)

    def post(self, request: Request, pk: str, unit_id: str) -> Response:
        serializer = UnitMembersInSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = self.get_service().add_members(pk, unit_id, serializer.validated_data["user_ids"])
        return ApiResponse(result, message="Members added.")


class UnitMemberRemoveAPIView(_UnitViewMixin, APIView):
    def delete(self, request: Request, pk: str, unit_id: str, user_id: str) -> Response:
        self.get_service().remove_member(pk, unit_id, user_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class UnitLeadAPIView(_UnitViewMixin, APIView):
    def put(self, request: Request, pk: str, unit_id: str) -> Response:
        serializer = UnitLeadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user_id = serializer.validated_data["user_id"]
        self.get_service().set_lead(pk, unit_id, str(user_id) if user_id else None)
        return ApiResponse(self.unit_payload(pk, unit_id),
                           message="Lead updated." if user_id else "Lead cleared.")
