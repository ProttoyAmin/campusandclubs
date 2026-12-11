"""The project's design system: one set of tokens, read from settings.

    from core.design import get_design_tokens, get_email_theme

* ``get_design_tokens()``  the tokens every app shares, with
                           ``settings.DESIGN_SYSTEM`` on top.
* ``get_email_theme()``    the same tokens with ``settings.EMAIL_THEME`` on
                           top, for the email templates.

See docs/design-system.md for how to change it and how to build on it.
"""
from .tokens import (
    Brand,
    Colors,
    DesignTokens,
    Layout,
    Radius,
    Spacing,
    Tone,
    Tones,
    Typography,
    clear_token_caches,
    get_design_tokens,
    get_email_theme,
    merge_tokens,
)

__all__ = [
    "Brand", "Colors", "DesignTokens", "Layout", "Radius", "Spacing", "Tone", "Tones", "Typography",
    "clear_token_caches", "get_design_tokens", "get_email_theme", "merge_tokens",
]
