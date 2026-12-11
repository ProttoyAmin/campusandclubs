from apps.clubs.models.enums import JoinMethod
from apps.clubs.serializer.membership.form.application import FormSubmissionOutSerializer
from apps.accounts.serializers.user.profile import UserMinimalSerializer
from rest_framework.request import Request
from apps.clubs.models import Membership, Role, MembershipApplication
from rest_framework import serializers

from apps.clubs.serializers import RoleSerializer


class MembershipMinimalSerializer(serializers.ModelSerializer):
    member = serializers.SerializerMethodField()

    class Meta:
        model = Membership
        fields = [
            "id",
            "member",
        ]

    def get_member(self, obj: Membership):
        return UserMinimalSerializer(obj.user).data


class MembershipApplicationSerializer(serializers.ModelSerializer):
    """Used for list/detail responses for admins reviewing applications."""

    applicant = UserMinimalSerializer(read_only=True)
    submission = FormSubmissionOutSerializer(read_only=True)

    class Meta:
        model = MembershipApplication
        fields = [
            "id",
            "club",
            "applicant",
            "message",
            "submission",
            "status",
            "reviewed_by",
            "reviewed_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

# class MembershipApplicationResponseSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = MembershipApplicationResponse
#         fields = ['id', 'application', 'question', 'answer']


class MembershipSerializer(serializers.ModelSerializer):
    username = serializers.CharField(
        source='user.username', read_only=True)
    # email = serializers.EmailField(
    #     source='user.professional_email', read_only=True)
    email = serializers.SerializerMethodField()
    user_id = serializers.UUIDField(source='user.id', read_only=True)
    avatar = serializers.SerializerMethodField()

    # CHANGE: roles is now a list
    roles = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Role.objects.all(),
        required=False
    )
    role_details = RoleSerializer(source='roles', many=True, read_only=True)
    role_names = serializers.SerializerMethodField()
    primary_role = serializers.PrimaryKeyRelatedField(
        queryset=Role.objects.all(),
        required=False,
        allow_null=True
    )
    primary_role_details = RoleSerializer(
        source='primary_role', read_only=True)

    joined_method = serializers.SerializerMethodField()

    class Meta:
        model = Membership
        fields = [
            'id', 'user_id', 'username', 'email', 'avatar',
            'roles', 'role_details', 'role_names', 'joined_method',
            'primary_role', 'primary_role_details', 'joined_at'
        ]

    def _get_request(self) -> Request | None:
        return self.context.get('request')

    def get_joined_method(self, obj: Membership):
        if obj.joined_method == JoinMethod.INVITE:
            from apps.clubs.models import Invite, InviteUsage

            invite = Invite.objects.filter(club=obj.club).first()
            invite_usage = InviteUsage.objects.filter(
                invite=invite, user=obj.user).first()

            if invite_usage:
                return invite_usage.invite.code

        return None

    def get_email(self, obj: Membership):
        from allauth.account.models import EmailAddress

        email_address = EmailAddress.objects.filter(
            user=obj.user, primary=True).first()
        if email_address:
            return email_address.email

    def get_avatar(self, obj: Membership):
        if obj.user.avatar:
            return obj.user.avatar
        return None

    def get_role_names(self, obj):
        return obj.role_names

    def validate(self, attrs):
        """Validate that primary_role is in roles list"""
        primary_role = attrs.get('primary_role')
        roles = attrs.get('roles', [])

        if primary_role and primary_role not in roles:
            # Add primary role to roles if not already there
            if 'roles' in attrs:
                attrs['roles'].append(primary_role)

        return attrs

    def create(self, validated_data):
        roles = validated_data.pop('roles', [])
        primary_role = validated_data.pop('primary_role', None)

        membership = Membership.objects.create(**validated_data)

        # Add roles
        if roles:
            membership.roles.set(roles)

        # Set primary role
        if primary_role:
            membership.primary_role = primary_role
            membership.save()
        elif roles:
            # Set first role as primary if no primary specified
            membership.primary_role = roles[0]
            membership.save()

        return membership

    def update(self, instance, validated_data):
        roles = validated_data.pop('roles', None)
        primary_role = validated_data.pop('primary_role', None)

        # Update other fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        # Update roles if provided
        if roles is not None:
            instance.roles.set(roles)

        # Update primary role if provided
        if primary_role is not None:
            instance.primary_role = primary_role

        instance.save()
        return instance


class MemberListSerializer(MembershipSerializer):
    """A row of /clubs/<pk>/members/ with moderation info for the row actions.
    The view passes `timeouts` {user_id: expires_at} and `leave_requests`
    {membership_id: request_id} in the context (one query each per page)."""
    timed_out_until = serializers.SerializerMethodField()
    pending_leave_request = serializers.SerializerMethodField()
    #: {"top", "total"}, compared top first, like role ranks. Higher = more powerful.
    rank = serializers.SerializerMethodField()
    is_owner = serializers.SerializerMethodField()
    #: Highest-ranked role other than @everyone: {"id", "name", "color", "rank"} or null.
    top_role = serializers.SerializerMethodField()

    class Meta(MembershipSerializer.Meta):
        fields = [*MembershipSerializer.Meta.fields, 'timed_out_until', 'pending_leave_request', 'rank', 'is_owner', 'top_role']

    def get_top_role(self, obj: Membership):
        return self.context.get('top_roles', {}).get(obj.pk)

    def get_rank(self, obj: Membership) -> dict:
        ranks = self.context.get('ranks')
        if ranks is not None and obj.pk in ranks:
            return ranks[obj.pk]
        rank = obj.rank  # fallback: one query
        return {'top': rank.top, 'total': rank.total}

    def get_is_owner(self, obj: Membership) -> bool:
        owner_id = self.context.get('owner_id')
        if owner_id is None:
            owner_id = obj.club.owner_id
        return obj.user_id == owner_id

    def get_timed_out_until(self, obj: Membership):
        return self.context.get('timeouts', {}).get(obj.user_id)

    def get_pending_leave_request(self, obj: Membership):
        request_id = self.context.get('leave_requests', {}).get(obj.pk)
        return str(request_id) if request_id else None

