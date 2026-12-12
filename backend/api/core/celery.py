import logging
import os
import socket

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")

app = Celery("core")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()

logger = logging.getLogger(__name__)


@app.task(name="core.ping")
def ping(message: str = "hello") -> dict:
    """Connectivity check: runs on the worker and echoes back where it ran.

    Send it with `python manage.py celery_ping`. The worker's terminal prints
    the message; the sender prints the returned dict.
    """
    host = socket.gethostname()
    print(f"[celery] ping received on {host} (pid {os.getpid()}): {message}", flush=True)
    logger.info("ping received on %s: %s", host, message)
    return {"pong": message, "worker_host": host, "worker_pid": os.getpid()}
