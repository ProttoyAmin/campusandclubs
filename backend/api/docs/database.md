# Database

## Running it locally

Dev and prod both run PostgreSQL. Locally it runs in Docker next to Redis:

```bash
docker compose up -d                  # starts Redis and Postgres
uv run python manage.py migrate
uv run python manage.py createsuperuser
uv run python manage.py runserver localhost:8000
```

`core/settings/dev.py` connects with `DEV_DATABASE_URL`. Without it in
`.env.local` the default matches `docker-compose.yml`:

```
DEV_DATABASE_URL=postgresql://campus:campus@127.0.0.1:5432/campusandclubs
```

Prod (`core/settings/prod.py`) uses `PG_DATABASE_URL`. The two names are
separate on purpose: a local `migrate` can never touch the production
database. Both go through `core/settings/database.py`, which also sets
connection reuse (`CONN_MAX_AGE`, health checks) and disables server-side
cursors behind Neon's pooler.

Data lives in the `postgres-data` Docker volume. It survives restarts and
`docker compose down`; only `docker compose down -v` deletes it.

```bash
# back up / restore
docker exec campusandclubs-postgres pg_dump -U campus campusandclubs > backup.sql
docker exec -i campusandclubs-postgres psql -U campus campusandclubs < backup.sql
```

## Choosing a primary key

| Kind | When | How |
| --- | --- | --- |
| UUID v7 | Public and high-volume: users, chats, messages, posts, comments, notifications, emails, media | `id = UUIDv7PrimaryKey()` from `core.ids` |
| Integer + readable field | Things people share or type | default `BigAutoField` id, plus a unique `slug` / `code` (Club, Event, Invite, Institute) |
| Integer | Everything else: child, join and internal tables | nothing to declare (`DEFAULT_AUTO_FIELD`) |

UUID v7 starts with a timestamp, so inserts land at the end of the index like
an integer would. `core.ids.uuid7` uses Python 3.14's `uuid.uuid7()` when it
exists and an RFC 9562 implementation otherwise, so no package is needed.

Generic relations (`Media.object_id`, `Notification.target_id`) are text
columns because their targets mix UUID and integer keys. Store
`str(target.pk)`; filtering with `object_id=obj.pk` works for either kind.
Interactions (Like, Comment, Share) only point at UUID models (posts,
comments), so their `object_id` stays a `UUIDField`.

URL converters follow the key: `<uuid:...>` for UUID models, `<int:...>` for
integer ones, `<slug:...>` / `<str:...>` for slugs and codes.
