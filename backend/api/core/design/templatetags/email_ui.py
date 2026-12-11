"""Email UI components, the building blocks every email template uses.

    {% load email_ui %}
    {% email_badge "New sign-in" tone="success" %}
    {% email_heading "New sign-in to your account" %}
    {% email_text %}Hey {{ username }},{% endemail_text %}
    {% email_panel "Sign-in details" %}
        {% email_detail "Device" device %}
    {% endemail_panel %}
    {% email_button "Secure my account" security_link tone="danger" %}

    {% email_code code %}

Each component's markup lives in core/templates/emails/components/, and its
colours, sizes and spacing come from the design tokens (core/design/tokens.py,
overridden by settings.DESIGN_SYSTEM and settings.EMAIL_THEME), so a design
change happens in settings, or in those two places for a new look.

Registered for every template in settings.TEMPLATES["OPTIONS"]["libraries"],
so any app's email can `{% load email_ui %}`.
"""
from __future__ import annotations

from typing import Any

from django import template
from django.template.loader import render_to_string

from core.design import get_email_theme

register = template.Library()


def _theme(context) -> dict[str, Any]:
    return context.get("theme") or get_email_theme()


def _tone(theme: dict[str, Any], tone: str) -> dict[str, str]:
    tones = theme["tone"]
    if tone not in tones:
        raise template.TemplateSyntaxError(f"Unknown email tone {tone!r}. Use one of: {', '.join(tones)}.")
    return tones[tone]


@register.inclusion_tag("emails/components/button.html", takes_context=True)
def email_button(context, label: str, url: str, tone: str = "primary"):
    theme = _theme(context)
    return {"theme": theme, "label": label, "url": url, "tone": _tone(theme, tone)}


@register.inclusion_tag("emails/components/badge.html", takes_context=True)
def email_badge(context, label: str, tone: str = "neutral"):
    theme = _theme(context)
    return {"theme": theme, "label": label, "tone": _tone(theme, tone)}


@register.inclusion_tag("emails/components/heading.html", takes_context=True)
def email_heading(context, text: str, level: int = 1):
    return {"theme": _theme(context), "text": text, "level": level}


@register.inclusion_tag("emails/components/detail.html", takes_context=True)
def email_detail(context, label: str, value: Any, last: bool = False):
    return {"theme": _theme(context), "label": label, "value": value, "last": last}


@register.inclusion_tag("emails/components/code.html", takes_context=True)
def email_code(context, code: str):
    """A one-time code, large and spaced so it reads and copies easily."""
    return {"theme": _theme(context), "code": code}


@register.inclusion_tag("emails/components/link.html", takes_context=True)
def email_link(context, url: str, label: str = ""):
    return {"theme": _theme(context), "url": url, "label": label or url}


class _WrapperNode(template.Node):
    """Renders its body, then puts it inside a component template."""

    def __init__(self, nodelist, component: str, args: list):
        self.nodelist = nodelist
        self.component = component
        self.args = args

    def render(self, context):
        theme = _theme(context)
        values = [arg.resolve(context) for arg in self.args]
        body = self.nodelist.render(context)
        return render_to_string(self.component, {"theme": theme, "body": body, "args": values,
                                                 "title": values[0] if values else "",
                                                 "variant": values[1] if len(values) > 1 else ""})


def _wrapper(component: str, end: str):
    def compile_tag(parser, token):
        bits = token.split_contents()[1:]
        nodelist = parser.parse((end,))
        parser.delete_first_token()
        return _WrapperNode(nodelist, component, [parser.compile_filter(b) for b in bits])
    return compile_tag


#: {% email_panel "Optional title" %}...{% endemail_panel %}
register.tag("email_panel", _wrapper("emails/components/panel.html", "endemail_panel"))
#: {% email_text %}...{% endemail_text %}   {% email_text "" "muted" %} for small grey text
register.tag("email_text", _wrapper("emails/components/text.html", "endemail_text"))
#: {% email_section "Optional heading" %}...{% endemail_section %}
register.tag("email_section", _wrapper("emails/components/section.html", "endemail_section"))
