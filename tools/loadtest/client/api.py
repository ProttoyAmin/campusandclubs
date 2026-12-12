"""
A thin layer over Locust's HTTP client: the session cookie, CSRF on writes,
the {success, message, data} envelope, and grouped names so the stats table
shows `/posts/[id]/` once instead of one row per post.
"""
from typing import Any

from locust.clients import HttpSession

API = "/api/v1"


def unwrap(body: Any) -> Any:
    """The `data` of an envelope, the page `results`, or the body itself."""
    if isinstance(body, dict) and "data" in body and "success" in body:
        body = body["data"]
    if isinstance(body, dict) and isinstance(body.get("results"), list):
        return body["results"]
    return body


def ids_in(body: Any, key: str = "id") -> list[str]:
    """Every `id` of the dicts in a list response (posts, clubs, users…)."""
    items = unwrap(body)
    return [str(i[key]) for i in items if isinstance(i, dict) and i.get(key)] if isinstance(items, list) else []


class Api:
    def __init__(self, http: HttpSession, cookie_name: str, session: str):
        self.http = http
        self.http.cookies.set(cookie_name, session)
        self._csrf: str | None = None

    # ---- plumbing ------------------------------------------------------

    def csrf(self) -> str:
        if not self._csrf:
            self.http.get(f"{API}/accounts/csrf/", name="auth: csrf")
            self._csrf = self.http.cookies.get("csrftoken", "")
        return self._csrf or ""

    def get(self, path: str, name: str, **kw) -> Any:
        with self.http.get(f"{API}{path}", name=name, catch_response=True, **kw) as res:
            return self._result(res)

    def send(self, method: str, path: str, name: str, json: Any = None) -> Any:
        headers = {"X-CSRFToken": self.csrf()}
        with self.http.request(method, f"{API}{path}", name=name, json=json, headers=headers,
                               catch_response=True) as res:
            return self._result(res)

    def post(self, path: str, name: str, json: Any = None) -> Any:
        return self.send("POST", path, name, json)

    def delete(self, path: str, name: str) -> Any:
        return self.send("DELETE", path, name)

    @staticmethod
    def _result(res) -> Any:
        # 4xx that a real user also hits (already liked, private club…) are
        # not server failures; only 5xx and timeouts count as failures.
        if res.status_code >= 500 or res.status_code == 0:
            res.failure(f"HTTP {res.status_code}")
            return None
        res.success()
        if res.status_code >= 400 or not res.content:
            return None
        try:
            return res.json()
        except ValueError:
            return None
