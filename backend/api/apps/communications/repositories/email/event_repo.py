from apps.communications.models import EmailEvent, InboundEmail
from core.repositories import BaseRepository


class EmailEventRepository(BaseRepository[EmailEvent]):
    model = EmailEvent


class InboundEmailRepository(BaseRepository[InboundEmail]):
    model = InboundEmail
