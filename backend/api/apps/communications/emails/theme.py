"""Email theme: the core design system with settings.EMAIL_THEME on top.

The tokens themselves live in core/design/tokens.py and are changed from
settings (DESIGN_SYSTEM for everything, EMAIL_THEME for emails only). This
module keeps the old import path working.
"""
from core.design import DesignTokens as EmailTheme
from core.design import get_email_theme as get_theme

__all__ = ["EmailTheme", "get_theme"]
