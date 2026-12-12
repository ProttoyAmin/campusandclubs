from rest_framework import serializers

STATES = [("none", "None"), ("requested", "Requested"), ("following", "Following")]


class RelationshipSerializer(serializers.Serializer):
    """The signed-in user's relationship with one person.

    `following`: me → them, `followed_by`: them → me, each "none",
    "requested" (waiting for approval) or "following".
    """
    user_id = serializers.UUIDField()
    following = serializers.ChoiceField(choices=STATES)
    followed_by = serializers.ChoiceField(choices=STATES)
    is_mutual = serializers.BooleanField()
    is_blocked = serializers.BooleanField(help_text="You blocked them.")
    can_follow = serializers.BooleanField()
