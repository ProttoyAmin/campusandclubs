"""
Campus & Clubs load test. Mix of simulated people (weights in users/):
  Browser   6  scroll, open posts/profiles/clubs, occasional like
  Socialite 3  post, comment, like, follow, join clubs
  Chatter   1  DMs over REST + the socket

Run from tools/loadtest:  uv run locust --host http://localhost:8000
See ../README.md.
"""
from users import Browser, Chatter, Socialite

__all__ = ["Browser", "Socialite", "Chatter"]
