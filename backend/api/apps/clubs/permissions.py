# apps/clubs/permissions.py
from rest_framework import permissions
from rest_framework.request import Request
from .models import Membership
from .models.permission import PermissionCodename

from core.policies.utils import current_user

def get_club_from_obj(obj):
    if hasattr(obj, "members"):
        return obj
    if hasattr(obj, "club"):
        return obj.club
    raise ValueError("Object has no club relation")

class IsSuperUserOnly(permissions.BasePermission):
    """
    Custom permission to only allow access to users with the is_superuser=True flag.
    """
    message = "You must be a Superuser to access this endpoint."

    def has_permission(self, request: Request, view):
        # 1. Check if the user is authenticated (set by the JWT).
        user = current_user(request)
        if not user.is_authenticated:
            return False

        # 2. The core check: Is the user a superuser?
        return user.is_superuser


class IsClubMember(permissions.BasePermission):
    """
    Allow access only to club members
    """

    def has_object_permission(self, request: Request, view, obj):
        # obj can be Club or a related model (Post, Event)
        club = get_club_from_obj(obj)
        if club.owner == request.user:
            return True
        club = get_club_from_obj(obj)
        return Membership.objects.filter(user=request.user, club=club).exists()


class IsClubAdminOrModerator(permissions.BasePermission):
    """
    Allow access only to users with can_manage_members permission or club owner
    """

    def has_object_permission(self, request: Request, view, obj) -> bool:
        club = obj if hasattr(obj, 'members') else obj.club

        # Check if user is the club owner
        if club.owner == request.user:
            return True

        # Check if user has can_manage_members permission through any role
        membership = Membership.objects.filter(
            user=request.user, club=club).select_related('club').first()
        return membership and membership.has_permission(PermissionCodename.MANAGE_MEMBERS) if membership else False


class IsClubAdmin(permissions.BasePermission):
    """
    Allow access only to club owner or users with can_manage_settings permission
    """

    def has_object_permission(self, request: Request, view, obj) -> bool:
        club = obj if hasattr(obj, 'members') else obj.club

        # Check if user is the club owner
        if club.owner == request.user:
            return True

        # Check if user has can_manage_settings permission through any role
        membership = Membership.objects.filter(
            user=request.user, club=club).select_related('club').first()
        return membership and membership.has_permission(PermissionCodename.MANAGE_SETTINGS) if membership else False


class IsAuthorOrClubMod(permissions.BasePermission):
    """
    Allow edit access to content author, club owner, or users with can_manage_posts permission
    """

    def has_object_permission(self, request: Request, view, obj) -> bool:
        # Safe methods allowed for all club members
        if request.method in permissions.SAFE_METHODS:
            return Membership.objects.filter(user=request.user, club=obj.club).exists()

        # Author can edit their own content
        if hasattr(obj, 'author') and obj.author == request.user:
            return True

        # Creator can edit their own content
        if hasattr(obj, 'creator') and obj.creator == request.user:
            return True

        club = obj.club

        # Check if user is the club owner
        if club.owner == request.user:
            return True

        # Check if user has can_manage_posts permission through any role
        membership = Membership.objects.filter(
            user=request.user, club=club).select_related('club').first()
        return membership and membership.has_permission(PermissionCodename.MANAGE_POSTS) if membership else False



class HasRolePermission(permissions.BasePermission):
    """
    Checks if a user has a specific permission in a club.
    Subclass and set `permission_name` to a PermissionCodename.
    """
    permission_name: str | None = None  # e.g. PermissionCodename.MANAGE_EVENTS

    def has_object_permission(self, request: Request, view, obj) -> bool:
        if not request.user.is_authenticated or not self.permission_name:
            return False

        club = get_club_from_obj(obj)

        membership = Membership.objects.filter(
            user=request.user, club=club).select_related('club').first()
        if membership is None:
            return request.user == club.owner

        return membership.has_permission(self.permission_name)
