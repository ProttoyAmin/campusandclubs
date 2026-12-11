from django.db.models import QuerySet

from core.repositories import BaseRepository

from ..models import LoginRecord, User


class LoginRecordRepository(BaseRepository[LoginRecord]):
    model = LoginRecord

    def for_user(self, user: User) -> QuerySet[LoginRecord]:
        return self.filter(user=user)
