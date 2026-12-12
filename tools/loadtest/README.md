# Load test

Simulated people use the app at the same time, and Locust measures how fast
it answers. The bots only talk HTTP and the websocket, exactly like the web
client; nothing here imports Django.

```
tools/loadtest/
  locustfile.py     which kinds of people run
  users/            Browser (6), Socialite (3), Chatter (1): weighted actions
  client/           api.py (cookie, CSRF, envelope), socket.py (ws/socket/), bots.py
  .bot-sessions.json  signed-in bots (made by bot_sessions, gitignored)
```

## 1. Make bots (once, in `backend/api`)

```powershell
uv run python manage.py seed_bots --users 200 --clubs 20
uv run python manage.py bot_sessions
```

- `seed_bots` makes users `bot_00000…` (`@bots.local` emails) with follows,
  clubs, memberships, posts, likes and comments spread over 30 days.
  Run it again to add more. Options: `--follows 5-40 --posts 0-8 --likes 5-60
  --comments 0-10 --days 30 --seed 1` (same seed = same world).
- `bot_sessions` signs every bot in and writes the sessions file. Bots skip
  the login form (it's rate limited per IP and may ask for a code). Rerun it
  after wiping or reseeding.
- `wipe_bots` deletes every bot and everything they made (`--yes` skips the prompt).

The simulator is dev-only: it is installed only when Faker is (dev group).

## 2. Start the backend

Quick check: your normal dev server is fine.

For numbers you can trust, serve it the way production does, with daphne:

```powershell
docker compose up -d
uv run daphne -b 127.0.0.1 -p 8000 core.asgi:application
```

DEBUG and the debug toolbar make every request slower, so dev numbers look
worse than production. Note that prod settings (`DEBUG=False`) read
`PG_DATABASE_URL`, not the dev database, so bots must be seeded into
whichever database the server uses.

## 3. Run (in `tools/loadtest`)

```powershell
uv sync
uv run locust --host http://127.0.0.1:8000
```

Open http://localhost:8089, set the number of users and the ramp-up, press
Start. Or without the UI:

```powershell
uv run locust --headless -u 50 -r 5 -t 3m --host http://127.0.0.1:8000 --html reports/run.html
```

## Reading the results

- **Median / 95%ile** per row: how long most / the slowest 1 in 20 requests take.
  Aim for p95 under ~500 ms on reads.
- **Failures**: only 5xx and timeouts count. 4xx a real user also gets
  (already liked, private club) are normal.
- **WS connect** is the socket handshake; **WS recv** rows count pushes the
  server sent (notifications, chat), so you can see the realtime volume.
- Raise users until p95 climbs or failures appear: that's roughly the
  current limit. Then look at the slowest rows first.

## Adding a behaviour

Add a `@task(weight)` method to a class in `users/`, call `self.api.get/post`
with a short `name` (it's the row in the stats). For a new kind of person,
subclass `AppUser` in a new file and export it from `users/__init__.py` and
`locustfile.py`.
