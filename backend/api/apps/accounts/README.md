# accounts

Users, authentication (django-allauth, driven by our own DRF endpoints) and
account security. Layers, top to bottom:

```
urls/          auth.py (sign in/up, codes, reset, reauthenticate, Google)
               account.py (me/...)   discovery.py (other users)
views/         auth/  account/  discovery/   parse input, call one service, serialize
serializers/   auth/ (input + AuthState)   user/ (profiles, emails, sessions, preferences)
services/      auth/         AuthService, SocialAccountService, AuthState, kit (allauth helpers)
               credentials/  EmailAddressService, PasswordService, ProviderService
               security/     SecurityService (sign-in records, alerts), SessionService (devices list)
               user_service.py        UserService: profiles, search, posts, clubs
               preference_service.py  PreferenceService
               account_service.py     reserved: several accounts per person
policies/      UserPolicy (profile visibility, editing), SessionPolicy (revoking)
repositories/  UserRepository (profile counts, discovery), sessions, preferences, login records
models/        fields only, no query helpers
emails.py      emails we send ourselves (login alert)
adapters.py    allauth adapters: design-system emails
middleware.py  SessionActivityMiddleware: keeps last_seen_at fresh
signals.py     sign-in tracking, sign-out, password-change cleanup
templates/     account emails (see docs/design-system.md)
```

Rules:

* Views never check a policy. Services call `self.authorize(policy.can_x())`,
  which raises a 403 with the policy's reason.
* Services are built with `Service.from_request(request)` (what
  `get_service()` does). allauth flows get `self.http_request`.
* Anything that touches the database lives in a repository or a service, not
  on the model.
* A sensitive change wrapped in `sensitive_action()` answers 403
  `reauthentication_required` when allauth wants a recent sign-in. The client
  posts the password to `accounts/reauthenticate/` and retries.
