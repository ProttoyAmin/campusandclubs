"""Accounts services. Views build them with `Service.from_request(request)`.

    auth/          signing in and up, codes, password reset, providers login,
                   reauthentication, the AuthState every auth endpoint returns
    credentials/   the signed-in user's emails, password and connected providers
    security/      sign-in records, new-device alerts, the devices list
    user_service   profiles, discovery, memberships (owns UserPolicy checks)
    preference_service   general preferences (search, default post audience)
    privacy_service      private profile, online status, messages, blocks
    account_lifecycle    deactivate and delete the account
    account_service      reserved for multiple accounts per person
"""
from .auth import AuthService, AuthState, SocialAccountService, get_auth_state
from .credentials import EmailAddressService, PasswordService, ProviderService
from .account_lifecycle import AccountLifecycleService
from .preference_service import PreferenceService
from .privacy_service import PrivacyService, PrivacySettings
from .security import SecurityService, SessionService, TwoFactorService
from .user_service import ProfileChanges, ProfileView, UserService

__all__ = [
    "AuthService", "AuthState", "SocialAccountService", "get_auth_state",
    "EmailAddressService", "PasswordService", "ProviderService",
    "SecurityService", "SessionService", "TwoFactorService",
    "UserService", "ProfileChanges", "ProfileView",
    "PreferenceService", "PrivacyService", "PrivacySettings", "AccountLifecycleService",
]
