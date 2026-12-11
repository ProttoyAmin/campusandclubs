"""Authentication: who you are and how you prove it."""
from .auth_service import AuthService, ConfirmResult, EmailInput, SignupResult
from .kit import Conflict, ReauthenticationNeeded
from .social_service import SocialAccountService
from .state import AuthState, get_auth_state

__all__ = [
    "AuthService", "SocialAccountService", "AuthState", "get_auth_state",
    "SignupResult", "ConfirmResult", "EmailInput", "Conflict", "ReauthenticationNeeded",
]
