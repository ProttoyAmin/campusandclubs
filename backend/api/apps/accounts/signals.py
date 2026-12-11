"""Account signal handlers (connected in AccountsConfig.ready)."""
import logging

from allauth.account.signals import password_changed, password_reset, password_set
from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.dispatch import receiver
from django.http import HttpRequest

from .models import User
from .repositories import UserSessionRepository
from .services.account_lifecycle import AccountLifecycleService
from .services.security import SecurityService, SessionService

logger = logging.getLogger(__name__)


@receiver(user_logged_in)
def on_user_logged_in(sender, request: HttpRequest, user: User, **kwargs):
    """Turn a deactivated account back on, record the sign-in, and email the
    user when it's from a new device or address."""
    try:
        AccountLifecycleService.reactivate(user)
    except Exception:
        logger.exception("Reactivating the account failed")
    if request is None:
        return
    try:
        service = SecurityService(actor=user)
        result = service.record(request, user)
        if result.check.should_alert:
            service.send_login_alert(user, result)
    except Exception:
        logger.exception("Login tracking or alert failed")


@receiver(user_logged_out)
def on_user_logged_out(sender, request: HttpRequest, user: User, **kwargs):
    if request is not None and request.session.session_key:
        UserSessionRepository.flush(request.session.session_key)


@receiver(password_changed)
@receiver(password_set)
@receiver(password_reset)
def on_password_changed(sender, request: HttpRequest, user: User, **kwargs):
    """A new password ends every other session; drop them from the devices list now."""
    try:
        SessionService(actor=user).prune(user)
    except Exception:
        logger.exception("Session cleanup after password change failed")
