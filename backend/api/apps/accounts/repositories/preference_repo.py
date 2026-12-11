from typing import Any

from core.repositories import BaseRepository

from ..models import User, UserPreference


class UserPreferenceRepository(BaseRepository[UserPreference]):
    model = UserPreference

    def for_user(self, user: User) -> UserPreference:
        """The user's preferences, created with the defaults on first use."""
        return self.get_or_create(user=user)

    def set(self, user: User, **fields: Any) -> UserPreference:
        """Save the given fields (and updated_at) only when something changed."""
        preference = self.for_user(user)
        changed = [name for name, value in fields.items() if getattr(preference, name) != value]
        if changed:
            for name in changed:
                setattr(preference, name, fields[name])
            preference.save(update_fields=[*changed, "updated_at"])
        return preference
