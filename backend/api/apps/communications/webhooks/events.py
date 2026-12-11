"""Typed views of Anymail's webhook events.

Anymail hands receivers loosely-typed objects (`AnymailTrackingEvent`,
`AnymailInboundEvent`) whose attributes vary by provider. The receivers in
signals.py turn them into these frozen dataclasses first, so everything
past that point works with checked, known fields.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional

from anymail.inbound import AnymailInboundMessage
from anymail.signals import AnymailInboundEvent, AnymailTrackingEvent

from apps.communications.models import EmailEventType, EmailProvider


def _provider(esp_name: str) -> EmailProvider:
    try:
        return EmailProvider(esp_name.lower())
    except ValueError:
        return EmailProvider.OTHER


def _event_type(value: Optional[str]) -> EmailEventType:
    try:
        return EmailEventType(value or "unknown")
    except ValueError:
        return EmailEventType.UNKNOWN


def _jsonable(value: Any) -> Any:
    return json.loads(json.dumps(value, default=str))


@dataclass(frozen=True, slots=True)
class TrackingEvent:
    provider: EmailProvider
    event_type: EmailEventType
    esp_event_type: str
    event_id: Optional[str]
    message_id: Optional[str]
    recipient: str
    timestamp: Optional[datetime]
    reject_reason: str
    description: str
    mta_response: str
    click_url: str
    user_agent: str
    tags: tuple[str, ...]
    metadata: dict[str, str]
    raw: dict[str, Any]

    @property
    def email_id(self) -> Optional[str]:
        return self.metadata.get("email_id")

    @property
    def recipient_id(self) -> Optional[str]:
        return self.metadata.get("recipient_id")

    @classmethod
    def from_anymail(cls, event: AnymailTrackingEvent, esp_name: str) -> "TrackingEvent":
        raw = event.esp_event if isinstance(event.esp_event, dict) else {
            "payload": event.esp_event}
        message_id = event.message_id if isinstance(
            event.message_id, str) else None
        return cls(
            provider=_provider(esp_name),
            event_type=_event_type(event.event_type),
            esp_event_type=str(raw.get("type", "")),
            event_id=event.event_id or None,
            message_id=message_id,
            recipient=(event.recipient or "").lower(),
            timestamp=event.timestamp,
            reject_reason=event.reject_reason or "",
            description=event.description or "",
            mta_response=event.mta_response or "",
            click_url=event.click_url or "",
            user_agent=event.user_agent or "",
            tags=tuple(str(t) for t in (event.tags or [])),
            metadata={str(k): str(v)
                      for k, v in (event.metadata or {}).items()},
            raw=_jsonable(raw),
        )


@dataclass(frozen=True, slots=True)
class InboundAttachment:
    filename: str
    content_type: str
    size: int
    content_id: str = ""
    inline: bool = False


@dataclass(frozen=True, slots=True)
class InboundMessage:
    provider: EmailProvider
    event_id: Optional[str]
    provider_email_id: Optional[str]
    timestamp: Optional[datetime]
    from_address: str
    from_name: str
    to: tuple[str, ...]
    cc: tuple[str, ...]
    reply_to: tuple[str, ...]
    subject: str
    text: str
    html: str
    headers: tuple[tuple[str, str], ...]
    message_id_header: str
    in_reply_to: str
    attachments: tuple[InboundAttachment, ...]
    spam_detected: Optional[bool]
    spam_score: Optional[float]
    raw: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_anymail(cls, event: AnymailInboundEvent, esp_name: str) -> "InboundMessage":
        raw = event.esp_event if isinstance(event.esp_event, dict) else {
            "payload": event.esp_event}
        data = raw.get("data") or {}
        message: Optional[AnymailInboundMessage] = event.message

        if message is None:
            # Nothing fetched: keep what the webhook itself said.
            return cls(
                provider=_provider(esp_name), event_id=event.event_id or None,
                provider_email_id=data.get("email_id"), timestamp=event.timestamp,
                from_address=str(data.get("from", "")), from_name="",
                to=tuple(data.get("to") or ()), cc=tuple(data.get("cc") or ()), reply_to=(),
                subject=str(data.get("subject", "")), text="", html="", headers=(),
                message_id_header=str(data.get("message_id", "")), in_reply_to="",
                attachments=tuple(InboundAttachment(filename=a.get("filename") or "",
                                                    content_type=a.get(
                                                        "content_type") or "",
                                                    size=int(
                                                        a.get("size") or 0),
                                                    content_id=a.get("content_id") or "")
                                  for a in data.get("attachments") or ()),
                spam_detected=None, spam_score=None, raw=_jsonable(raw),
            )

        sender = message.from_email
        attachments = [
            InboundAttachment(filename=part.get_filename() or "", content_type=part.get_content_type(),
                              size=len(part.get_content_bytes() or b""), inline=False)
            for part in message.attachments
        ] + [
            InboundAttachment(filename=part.get_filename() or "", content_type=part.get_content_type(),
                              size=len(part.get_content_bytes() or b""), content_id=cid, inline=True)
            for cid, part in message.content_id_map.items()
        ]
        return cls(
            provider=_provider(esp_name),
            event_id=event.event_id or None,
            provider_email_id=data.get("email_id"),
            timestamp=event.timestamp,
            from_address=(sender.addr_spec if sender else "").lower(),
            from_name=sender.display_name if sender else "",
            to=tuple(a.addr_spec for a in message.to),
            cc=tuple(a.addr_spec for a in message.cc),
            reply_to=tuple(
                a.addr_spec for a in message.get_address_header("Reply-To")),
            subject=message.subject or "",
            text=message.text or "",
            html=message.html or "",
            headers=tuple((str(k), str(v)) for k, v in message.items()),
            message_id_header=str(message.get("Message-ID", "") or ""),
            in_reply_to=str(message.get("In-Reply-To", "") or ""),
            attachments=tuple(attachments),
            spam_detected=message.spam_detected,
            spam_score=message.spam_score,
            raw=_jsonable(raw),
        )
