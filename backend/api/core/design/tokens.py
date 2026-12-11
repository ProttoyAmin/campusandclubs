"""Design tokens: colours, type, spacing, radius, brand, layout.

The defaults live here. A project changes them from settings, never by
editing a template:

    # every app (emails, and anything else that renders with the tokens)
    DESIGN_SYSTEM = {"color": {"primary": "#4f46e5"}, "brand": {"name": "Campus & Clubs"}}

    # emails only, applied on top of DESIGN_SYSTEM
    EMAIL_THEME = {"radius": {"card": "16px"}}

Both are nested dicts with the same shape as ``DesignTokens().as_dict()``.
An unknown key is an error, so a typo fails loudly instead of being ignored.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, dataclass, field
from functools import lru_cache
from typing import Any

from django.conf import settings
from django.core.signals import setting_changed
from django.dispatch import receiver


@dataclass(frozen=True)
class Tone:
    """A background / foreground pair, used by badges, buttons and notes."""
    bg: str
    fg: str
    border: str = "transparent"


@dataclass(frozen=True)
class Colors:
    background: str = "#f4f4f5"      # page behind the card
    surface: str = "#ffffff"         # the card
    surface_muted: str = "#fafafa"   # panels, footer
    border: str = "#e4e4e7"
    text: str = "#18181b"
    text_muted: str = "#52525b"
    text_subtle: str = "#71717a"
    text_faint: str = "#a1a1aa"
    heading: str = "#18181b"
    link: str = "#2563eb"
    primary: str = "#18181b"
    primary_fg: str = "#ffffff"


@dataclass(frozen=True)
class Tones:
    neutral: Tone = field(default_factory=lambda: Tone("#f4f4f5", "#3f3f46", "#e4e4e7"))
    info: Tone = field(default_factory=lambda: Tone("#dbeafe", "#1e40af", "#bfdbfe"))
    success: Tone = field(default_factory=lambda: Tone("#dcfce7", "#166534", "#bbf7d0"))
    warning: Tone = field(default_factory=lambda: Tone("#fef3c7", "#92400e", "#fde68a"))
    danger: Tone = field(default_factory=lambda: Tone("#dc2626", "#ffffff", "#dc2626"))
    primary: Tone = field(default_factory=lambda: Tone("#18181b", "#ffffff", "#18181b"))


@dataclass(frozen=True)
class Typography:
    family: str = "Arial, Helvetica, sans-serif"
    mono: str = "'SFMono-Regular', Menlo, Consolas, monospace"
    size_xs: str = "12px"
    size_sm: str = "13px"
    size_md: str = "14px"
    size_lg: str = "16px"
    size_xl: str = "21px"
    size_2xl: str = "24px"
    size_code: str = "28px"
    line_height: str = "1.7"
    heading_line_height: str = "1.3"
    weight_bold: str = "700"
    weight_semibold: str = "600"


@dataclass(frozen=True)
class Spacing:
    page: str = "32px 16px"
    card_x: str = "32px"
    card_y: str = "32px"
    header_y: str = "28px"
    footer_y: str = "20px"
    panel: str = "20px"
    gap_sm: str = "12px"
    gap_md: str = "20px"
    gap_lg: str = "28px"


@dataclass(frozen=True)
class Radius:
    card: str = "12px"
    panel: str = "8px"
    button: str = "7px"
    badge: str = "20px"


@dataclass(frozen=True)
class Brand:
    name: str = "Campus & Clubs"
    url: str = ""               # empty: settings.FRONTEND_URL
    logo_url: str = ""          # empty: the name is shown as text
    logo_width: str = "140"
    footer_note: str = "You're receiving this email because you have a Campus & Clubs account."


@dataclass(frozen=True)
class Layout:
    max_width: str = "560px"


@dataclass(frozen=True)
class DesignTokens:
    color: Colors = field(default_factory=Colors)
    tone: Tones = field(default_factory=Tones)
    font: Typography = field(default_factory=Typography)
    space: Spacing = field(default_factory=Spacing)
    radius: Radius = field(default_factory=Radius)
    brand: Brand = field(default_factory=Brand)
    layout: Layout = field(default_factory=Layout)

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def merge_tokens(base: dict[str, Any], override: dict[str, Any], source: str = "DESIGN_SYSTEM") -> dict[str, Any]:
    """`override` on top of `base`. Keys must already exist in `base`."""
    merged = deepcopy(base)
    for key, value in override.items():
        if key not in merged:
            raise KeyError(f"{source}: unknown token {key!r}")
        if isinstance(value, dict) and isinstance(merged[key], dict):
            merged[key] = merge_tokens(merged[key], value, source)
        else:
            merged[key] = value
    return merged


@lru_cache(maxsize=1)
def get_design_tokens() -> dict[str, Any]:
    """Built-in tokens, the frontend URL as the brand link, then
    settings.DESIGN_SYSTEM on top."""
    tokens = DesignTokens().as_dict()
    tokens["brand"]["url"] = getattr(settings, "FRONTEND_URL", "") or ""
    return merge_tokens(tokens, getattr(settings, "DESIGN_SYSTEM", {}) or {}, "DESIGN_SYSTEM")


@lru_cache(maxsize=1)
def get_email_theme() -> dict[str, Any]:
    """The tokens emails render with: the design system, then
    settings.EMAIL_THEME on top."""
    return merge_tokens(get_design_tokens(), getattr(settings, "EMAIL_THEME", {}) or {}, "EMAIL_THEME")


def clear_token_caches() -> None:
    get_design_tokens.cache_clear()
    get_email_theme.cache_clear()


@receiver(setting_changed)
def _reset_on_settings_change(*, setting: str, **kwargs: Any) -> None:
    # override_settings() in tests, or a settings reload
    if setting in {"DESIGN_SYSTEM", "EMAIL_THEME", "FRONTEND_URL"}:
        clear_token_caches()
