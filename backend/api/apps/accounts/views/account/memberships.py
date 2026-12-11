from rest_framework.request import Request
from rest_framework.response import Response

from apps.institutes.serializers.affiliates.affiliates_serializer import InstituteAffiliateForUserSerializer

from ...schema.account import my_affiliations_schema, my_clubs_schema
from ...serializers.user import UserClubMembershipSerializer
from ...services import UserService
from .base import AccountAPIView


class MyClubsView(AccountAPIView[UserService]):
    service_class = UserService

    @my_clubs_schema
    def get(self, request: Request) -> Response:
        memberships = self.get_service().my_memberships()
        return Response(UserClubMembershipSerializer(memberships, many=True, context={"request": request}).data)


class MyAffiliationsView(AccountAPIView[UserService]):
    service_class = UserService

    @my_affiliations_schema
    def get(self, request: Request) -> Response:
        affiliations = self.get_service().my_affiliations()
        return Response(InstituteAffiliateForUserSerializer(affiliations, many=True, context={"request": request}).data)
