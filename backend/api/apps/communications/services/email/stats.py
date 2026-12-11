"""Delivery stats for club emails, counted in the database.

A recipient's status is how far its copy got (see RECIPIENT_STATUS_RANK), so
"delivered" counts everything that got at least that far: an opened copy was
delivered too.

    accepted   the provider took it (everything but pending, sending, failed)
    delivered  delivered, opened, clicked, or marked as spam
    opened     opened or clicked
    clicked    clicked

Rates are fractions (0..1, four decimals), or None while the bottom of the
fraction is 0:

    success_rate   copies that went out fine / copies that are done
                   (done = not pending or sending; fine = not failed, bounced)
    delivery_rate  delivered / accepted
    open_rate      opened / delivered
    click_rate     clicked / delivered
    bounce_rate    bounced / accepted

Without tracking webhooks (the console and SMTP strategies, or before Resend
calls back) copies stay at "sent": delivery, open and click rates read 0.
"""
from __future__ import annotations

from typing import Any, Mapping, Optional

from django.db.models import Count, Q

from apps.communications.models.email.enums import EmailRecipientStatus as S

IN_FLIGHT = (S.PENDING, S.SENDING)
DELIVERED = (S.DELIVERED, S.OPENED, S.CLICKED, S.COMPLAINED)
OPENED = (S.OPENED, S.CLICKED)

#: name -> filter on the recipient's status
_BUCKETS: dict[str, Q] = {
    "pending": Q(status__in=IN_FLIGHT),
    "accepted": ~Q(status__in=(*IN_FLIGHT, S.FAILED)),
    "deferred": Q(status=S.DEFERRED),
    "delivered": Q(status__in=DELIVERED),
    "opened": Q(status__in=OPENED),
    "clicked": Q(status=S.CLICKED),
    "bounced": Q(status=S.BOUNCED),
    "complained": Q(status=S.COMPLAINED),
    "failed": Q(status=S.FAILED),
}

STAT_FIELDS = ("total", *_BUCKETS)


def _prefixed(q: Q, prefix: str) -> Q:
    """Q(status__in=...) -> Q(recipients__status__in=...)."""
    if not prefix:
        return q
    clone = Q()
    clone.connector, clone.negated = q.connector, q.negated
    clone.children = [
        _prefixed(child, prefix) if isinstance(child, Q) else (f"{prefix}{child[0]}", child[1])
        for child in q.children
    ]
    return clone


def count_expressions(prefix: str = "", *, name_prefix: str = "") -> dict[str, Count]:
    """Count() per bucket. `prefix` reaches the recipient from the queryset's
    model ("recipients__" from Email); `name_prefix` names the annotations."""
    pk = f"{prefix}id" if prefix else "id"
    expressions = {f"{name_prefix}total": Count(pk, distinct=bool(prefix))}
    for name, q in _BUCKETS.items():
        expressions[f"{name_prefix}{name}"] = Count(pk, filter=_prefixed(q, prefix), distinct=bool(prefix))
    return expressions


def _rate(part: int, whole: int) -> Optional[float]:
    return round(part / whole, 4) if whole else None


def build_stats(counts: Mapping[str, Any], *, name_prefix: str = "") -> dict[str, Any]:
    """Counts (from count_expressions) plus the rates, as one dict."""
    c = {field: int(counts.get(f"{name_prefix}{field}") or 0) for field in STAT_FIELDS}
    done = c["total"] - c["pending"]
    fine = done - c["failed"] - c["bounced"]
    return {
        **c,
        "success_rate": _rate(fine, done),
        "delivery_rate": _rate(c["delivered"], c["accepted"]),
        "open_rate": _rate(c["opened"], c["delivered"]),
        "click_rate": _rate(c["clicked"], c["delivered"]),
        "bounce_rate": _rate(c["bounced"], c["accepted"]),
    }
