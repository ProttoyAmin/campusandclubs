"""Signals other apps can listen to without media knowing about them."""
from django.dispatch import Signal

# Sent after a staged (Celery) upload is stored and its rows are READY.
# kwargs: media=list[Media]
media_ready = Signal()
