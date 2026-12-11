from datetime import datetime
from typing import Any, Iterable

from django.db.models import QuerySet

from core.repositories import BaseRepository

from ..models import User, UserSession


class UserSessionRepository(BaseRepository[UserSession]):
    model = UserSession

    def upsert(self, *, session_key: str | None, user: User, **fields: Any) -> UserSession:
        return UserSession.objects.update_or_create(
            session_key=session_key, defaults={"user": user, **fields}
        )[0]

    def for_user(self, user: User) -> QuerySet[UserSession]:
        return self.filter(user=user)

    def get_for_user(self, user: User, session_id: Any) -> UserSession | None:
        return self.filter(user=user, id=session_id).first()

    def touch(self, session_key: str, *, seen_at: datetime, **fields: Any) -> int:
        """Mark a session as used now. Returns the rows updated (0 or 1)."""
        return self.filter(session_key=session_key).update(last_seen_at=seen_at, **fields)

    def delete_keys(self, user: User, session_keys: Iterable[str]) -> None:
        self.filter(user=user, session_key__in=list(session_keys)).delete()

    @staticmethod
    def flush(session_key: str) -> None:
        UserSession.objects.filter(session_key=session_key).delete()
