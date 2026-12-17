from rest_framework.exceptions import ValidationError
from apps.clubs.models.enums import Visibility, ClubAccess
from apps.clubs.models.club.club import _ALLOWED_ACCESS


def allowed_access(privacy: Visibility, access: ClubAccess):
    allowed = _ALLOWED_ACCESS.get(privacy, ())
    if access not in allowed:
        raise ValidationError(
            {
                "access": {
                    "message": f"{access} is not valid for {privacy} clubs",
                    "allowed": f"{', '.join(allowed)}"
                }
            }
        )
