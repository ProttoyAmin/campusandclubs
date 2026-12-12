"""The signed-in user's own account (accounts/me/...)."""
from .avatar import AvatarViewSet
from .lifecycle import AccountLifecycleViewSet
from .privacy import BlockedProfilesViewSet, PrivacySettingsViewSet
from .two_factor import TwoFactorViewSet
from .emails import ConfirmEmailView, EmailAddressesView, ResendEmailCodeView
from .memberships import MyAffiliationsView, MyClubsView
from .password import ChangePasswordView
from .preferences import PreferenceViewSet
from .profile import MeView
from .providers import ProvidersView
from .sessions import RevokeOtherSessionsView, SessionsView

__all__ = [
    'MeView', 'AvatarViewSet',
    'EmailAddressesView', 'ConfirmEmailView', 'ResendEmailCodeView',
    'ChangePasswordView',
    'ProvidersView',
    'SessionsView', 'RevokeOtherSessionsView',
    'PreferenceViewSet',
    'MyClubsView', 'MyAffiliationsView',
    'PrivacySettingsViewSet', 'BlockedProfilesViewSet',
    'AccountLifecycleViewSet',
    'TwoFactorViewSet',
]
