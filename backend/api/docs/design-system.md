# Design system (server-rendered UI: emails today)

Everything the backend renders for people, today the emails, takes its look
from one set of **design tokens** in `core/design/`. Change the tokens in
settings and every email in every app follows. Nobody hard-codes a colour,
font or size in a template.

```
core/design/tokens.py               the tokens and their defaults (DesignTokens)
core/design/templatetags/email_ui.py the email components ({% load email_ui %})
core/templates/emails/base.html     the layout every email extends
core/templates/emails/components/   the components' markup
```

## 1. Change the look from settings

Two settings, both nested dicts with the shape of `DesignTokens().as_dict()`:

| Setting         | Applies to                        |
| --------------- | --------------------------------- |
| `DESIGN_SYSTEM` | everything rendered with tokens   |
| `EMAIL_THEME`   | emails only, on top of the above  |

```python
# core/settings/base.py (or dev.py / prod.py)
DESIGN_SYSTEM = {
    "color": {"primary": "#4f46e5", "link": "#4f46e5"},
    "tone": {"primary": {"bg": "#4f46e5", "fg": "#ffffff", "border": "#4f46e5"}},
    "font": {"family": "Inter, Arial, sans-serif"},
    "radius": {"card": "16px", "button": "10px"},
    "brand": {
        "name": "Campus & Clubs",
        "logo_url": "https://cdn.example.com/logo.png",   # empty: the name as text
        "footer_note": "You're receiving this email because you have a Campus & Clubs account.",
    },
}
EMAIL_THEME = {"layout": {"max_width": "600px"}}
```

* You only list what you change. Everything else keeps its default.
* A key that doesn't exist (a typo like `"colour"`) raises `KeyError` at the
  first render, so mistakes fail loudly.
* `brand.url` defaults to `settings.FRONTEND_URL`.
* The tokens are cached. `override_settings(...)` in tests clears the cache
  by itself. After changing settings in a running shell, call
  `core.design.clear_token_caches()`.

The groups and their tokens:

| Group    | Tokens                                                                                   |
| -------- | ---------------------------------------------------------------------------------------- |
| `color`  | background, surface, surface_muted, border, text, text_muted, text_subtle, text_faint, heading, link, primary, primary_fg |
| `tone`   | neutral, info, success, warning, danger, primary. Each one is `{bg, fg, border}`, used by badges and buttons |
| `font`   | family, mono, size_xs … size_2xl, size_code, line_height, heading_line_height, weight_bold, weight_semibold |
| `space`  | page, card_x, card_y, header_y, footer_y, panel, gap_sm, gap_md, gap_lg                  |
| `radius` | card, panel, button, badge                                                               |
| `brand`  | name, url, logo_url, logo_width, footer_note                                             |
| `layout` | max_width                                                                                |

To add a token, add a field to the dataclass in `core/design/tokens.py`
(with a default), then use it in a template as `{{ theme.<group>.<name> }}`.

## 2. Write an email

Every email, whatever app sends it, extends `emails/base.html` and builds its
body from the components:

```django
{% extends "emails/base.html" %}
{% load email_ui %}

{% block preheader %}Shown after the subject in the inbox list.{% endblock %}
{% block eyebrow %}Small line under the brand name{% endblock %}

{% block content %}
  {% email_badge "New sign-in" tone="success" %}
  {% email_heading "New sign-in to your account" %}
  {% email_text %}Hey {{ username }},{% endemail_text %}
  {% email_panel "Sign-in details" %}
    {% email_detail "Device" device %}
    {% email_detail "Time" login_time last=True %}
  {% endemail_panel %}
  {% email_code code %}
  {% email_button "Secure my account" security_link tone="danger" %}
  {% email_section "Wasn't you?" %}…{% endemail_section %}
  {% email_text "" "muted" %}Small grey print.{% endemail_text %}
  {% email_link url "optional label" %}
{% endblock %}

{% block footer_note %}Why the person got this email.{% endblock %}
```

Rules that keep emails working in every inbox:

* Style only with `{{ theme.* }}` values, inline (`style="..."`). Email
  clients drop `<style>` blocks and CSS variables.
* Put user-typed text through the normal `{{ }}` escaping. Never mark it
  `|safe`.
* A plain-text part is made from the HTML automatically. Add a `.txt`
  template next to the `.html` one when you want to write it yourself.

### Where templates live

Each app keeps its own emails next to its code:

* `apps/accounts/templates/emails/accounts/…` the login alert.
* `apps/accounts/templates/account/email/…` and `socialaccount/email/…`
  allauth's emails (codes, security notices). Only the `*_message.html`
  files are ours. allauth keeps its `*_subject.txt` and `*_message.txt`.
* `apps/communications/templates/emails/…` club and institute emails.

### Two ways an email is sent

1. **Through the communications pipeline** (recorded in the database, sent
   by the delivery strategy: console, Resend or SMTP). Make an
   `EmailContent` dataclass:

   ```python
   from dataclasses import dataclass
   from typing import ClassVar
   from apps.communications.emails.content import EmailContent

   @dataclass(frozen=True)
   class WelcomeEmail(EmailContent):
       template_name: ClassVar[str] = "emails/accounts/welcome.html"
       username: str

       def subject(self) -> str:
           return "Welcome to Campus & Clubs"

   EmailService(actor).send(WelcomeEmail(username=user.username), [Recipient(address, user)])
   ```

   `render()` adds `theme` and `subject` to the context for you.

2. **allauth's own emails** (verification, login and reset codes, password
   or email changed, Google connected). They go straight through Django's
   `EMAIL_BACKEND`, because they carry one-time codes and the pipeline stores
   email bodies. `apps.accounts.adapters.AccountAdapter` adds `theme` and
   `subject` to their context, so their `.html` templates extend the same
   layout. To restyle one, edit its `*_message.html`. To add one, add
   `<prefix>_subject.txt`, `<prefix>_message.txt` and `<prefix>_message.html`
   and send it with `get_account_adapter(request).send_notification_mail(prefix, user, context)`.

## 3. Use the tokens outside emails

```python
from core.design import get_design_tokens   # DESIGN_SYSTEM applied
from core.design import get_email_theme     # + EMAIL_THEME

tokens = get_design_tokens()
tokens["color"]["primary"]
```

Use `get_design_tokens()` for anything that isn't an email (a PDF, an admin
page, a JSON endpoint that gives the frontend the brand colours), so it
follows `DESIGN_SYSTEM` and not the email-only overrides.

## 4. Check your change

```bash
python manage.py test apps.communications apps.accounts
```

The template tests render every email, check the HTML layout and the
plain-text part, and check that a theme override reaches the components.
