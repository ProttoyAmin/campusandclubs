# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository layout

pnpm-workspace monorepo (Windows dev machine; `rav.yaml` scripts use PowerShell syntax). The root `README.md` still says `services/api` — the backend actually lives in `backend/api`.

- `backend/api/` — Django 6 + DRF + Channels backend (Python ≥3.13, managed with `uv`). Served over ASGI (daphne).
- `clients/web/` — the active frontend: React 19 + React Router 7 (Data Mode) + TanStack Query + Tailwind 4, server-rendered by a custom Express + Vite server.
- `packages/api` (`@campus/api`) — TS SDK generated from the backend's OpenAPI schema by `@hey-api/openapi-ts` (axios client). Never hand-edit `generated/`.
- `packages/design` (`design`) — shared shadcn/base-ui component library, imported as `design/components/ui/*`, `design/lib/*`, `design/globals.css`.
- `packages/validation` (`validation`) — shared zod schemas per domain (`validation/user`, `validation/club`, `validation/auth`, …).
- `clients/v1/web` (Angular, gitignored), `clients/web-rrp`, `apps/web` — old/experimental clients; not the active app.

## Commands

Task runner: `rav run <script>` (see `rav.yaml`). Equivalent raw commands:

Backend (run from `backend/api`):
- Redis (Channels) and PostgreSQL (dev database): `docker compose up -d` (containers `campusandclubs-redis`, `campusandclubs-postgres`). Dev connects with `DEV_DATABASE_URL` (default `postgresql://campus:campus@127.0.0.1:5432/campusandclubs`); prod uses `PG_DATABASE_URL`. See `backend/api/docs/database.md` for the primary-key rules (UUID v7 via `core.ids.UUIDv7PrimaryKey` only for public/high-volume models).
- Dev server: `uv run python manage.py runserver localhost:8000`
- Migrations: `uv run python manage.py makemigrations` / `migrate`
- Tests: `uv run python manage.py test` — single app `... test apps.clubs`, single test `... test apps.clubs.tests.SomeTestCase.test_method` (Django test runner; tests live in each app's `tests.py`)
- Lint: `uv run ruff check .`
- Regenerate OpenAPI schema: `uv run python manage.py spectacular --file ../../packages/api/schema/openapi.yaml`
- Bots (dev only, `apps/simulator`): `seed_bots --users 200 --clubs 20`, `bot_sessions` (writes `tools/loadtest/.bot-sessions.json`), `wipe_bots`. Bots are `bot_NNNNN` with `@bots.local` emails; the owner keeps them in the dev DB on purpose.

Load test (`tools/loadtest`, its own uv project, talks HTTP + socket only, never imports Django): `uv sync`, then `uv run locust` (dashboard http://127.0.0.1:8089; target set in `locust.conf`). Use `127.0.0.1`, not `localhost` (Windows IPv6 fallback adds ~2s per connection). See `tools/loadtest/README.md`. Known slow spots are tracked in `backend/api/docs/performance.md`.

Frontend:
- Regenerate SDK after schema change: `pnpm --filter @campus/api generate`
- Web dev (old SSR server): `pnpm --filter web dev` → `tsx watch server.ts`
- Web dev (new SSR pipeline): `pnpm --filter web dev:next`; prod: `build:next` then `start:next`
- Build / typecheck: `pnpm --filter web build` (`tsc -b && vite build`); lint: `pnpm --filter web lint`
- No frontend test suite exists.

API change workflow: edit backend → `spectacular` to regenerate `openapi.yaml` → `pnpm --filter @campus/api generate` → use generated functions/types in the web client.

## Backend architecture (`backend/api`)

- **Settings**: `DJANGO_SETTINGS_MODULE=core.settings`; `core/settings/__init__.py` loads `.env.local`, then imports `dev.py` or `prod.py` based on `DEBUG` (both extend `base.py`).
- **Layered per-app structure** (`apps/<name>/`): `models/ → repositories/ → services/ → policies/ → serializer(s)/ → view(s)/`, plus `dtos/`, `schema/`. Base classes in `core/`:
  - `core.repositories.base.BaseRepository[T]` — ORM wrapper; override `get_queryset` for scoping (e.g. soft delete).
  - `core.services.base.BaseService[T, RepoT]` — constructed with the actor (current user); owns use-cases and side effects (Redis, channel broadcasts).
  - `core.policies.base.Policy[Actor, Record]` — authorization lives here, not in views/serializers/models.
  - `core.views.base.BaseAPIView` — wires `policy_class` + `service_class` (`PolicyMixin`, `ServiceMixin`).
  - Some apps (notably `clubs`) are mid-refactor: legacy flat `views.py`/`views_*_views.py` coexist with the newer `viewss/` package.
- **Response envelope**: all endpoints return `{success, message, data}` via `core.response.ApiResponse` / `ApiError`. Document it in OpenAPI with `core.schema.api_response.api_response(inner, name=..., many=...)` — `name` must be globally unique since it becomes the generated TS type name.
- **Auth**: custom `accounts.User`; JWT (SimpleJWT, rotating refresh + blacklist) delivered as HTTP-only cookies via `CookieJWTAuthentication`, session auth fallback; djoser for registration/reset; allauth headless for Google.
- **URLs**: mounted under `/api/<app>/` in `core/urls.py` (`interactions` is mounted at `/api/activities/`). Swagger at `/api/docs/`.
- **Realtime**: one socket per user. `core/asgi.py` routes only `apps.realtime.routing` (`ws/socket/` → `AppSocketConsumer`). The consumer is a thin dispatcher; inbound events go to `apps/realtime/handlers/`, event names are constants in `apps/realtime/events.py` (`WSEvent`, e.g. `chat:message:new`). See `apps/realtime/architecture.md`. Channel layer is Redis.
- **Posts (threads)**: one `Post` table; `kind` is post/reply/quote/repost, linked by `reply_to`/`root`/`depth`, `quote_of`, `repost_of`. Replies copy `club` from their root. Counts live on `PostStats` and change only through `apps/posts/services/counters.py` (`recount_post_stats` repairs drift). Likes stay on `interactions.Like`. Who may see/reply/quote/repost is `apps/posts/policies/post.py`. Load cards with `PostRepository.cards()`; the list serializer batches viewer state per page. Views: socket `post:view` -> `ViewRecorder` (Redis cooldown) -> `PostViewDaily` via the `posts.flush_views` beat task. In the web client, `PostCard` registers with `features/posts/views/view-tracker.ts` (one IntersectionObserver, batches ids and sends `post:view` on the shared socket); pass `viewSource` per page. `GET /posts/<id>/` returns the thread `{ancestors, post, replies}`; like/repost/write endpoints are throttled in `apps/posts/throttles.py`.
- **Notifications**: other apps create notices only through `apps.notifications.services.notifier` (`notify`/`withdraw`, runs after commit, groups repeats); `NotificationPublisher` pushes `notification:created/updated/read/seen/deleted` (with counts) over the shared socket. Frontend header tabs come from `clients/web/src/features/notifications/config/categories.ts` (Clubs, Likes, Comments, Mentions are placeholders until built).
- Other design docs: `backend/api/README.md`, `apps/clubs/clubs-architecture.md`, `FEED_ALGORITHM.md`, `docs/performance.md`.

## Frontend architecture (`clients/web`)

- `@` alias → `src/`. Feature folders in `src/features/<feature>/` each own `router.tsx`, `pages/`, `components/`, `http/` (transport), `services/`, `hooks/` (TanStack Query hooks), `types/`.
- HTTP clients in `src/settings/api/` (`v1/client.ts` authenticated, `v1/public.client.ts`; `v2` is a placeholder). The v1 client reads `document.cookie`, so it is browser-only.
- Realtime: `src/realtime/` — single socket client, typed `ClientEvent`/`ServerEvent` constants mirroring backend `WSEvent`, `useSocketEvent` hook, `handlers/` for cache patches. Keep event names in sync with `apps/realtime/events.py`.
- **Two SSR pipelines coexist**:
  - Old: `server.ts` + `src/app.server.tsx` / `src/app.client.tsx` / `src/routes.tsx` (used by `dev`/`build`).
  - New: `server/` (Express: `index.ts`, `render-document.ts`, `web-request.ts`, `contract.ts`, `template.html`) + `src/entry.server.tsx` / `src/entry.client.tsx` + `src/router/` (`tree.tsx` + `branches/*` route tree, `compile.ts` binds loaders to a per-runtime QueryClient, `meta.ts` single metadata source; `createAppRoutes(runtime)`) + `vite.next.config.ts`.
  - Extend the new pipeline for SSR/routing work. Do not delete or replace the old pipeline files until the owner approves the swap.
- Target design and migration plan: `web.architecture.md` and `guide.md`. Key rules: one QueryClient per server request (never a module-level one on the server), stable QueryClient in the browser, use `useQueryClient()` instead of importing the `queryClient` singleton, loaders prime the cache with the same query options pages read, route metadata comes from the route tree only.
