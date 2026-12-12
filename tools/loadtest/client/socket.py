"""
The app's one websocket (ws/socket/), kept open like a browser tab does.
Connect time and every event sent or received show up in Locust's stats
under the WS type, so the socket load is visible next to the HTTP load.
"""
import json
import time

import gevent
import websocket
from locust.env import Environment


class AppSocket:
    def __init__(self, env: Environment, host: str, cookie_name: str, session: str):
        self.env = env
        self.url = host.replace("http", "ws", 1).rstrip("/") + "/ws/socket/"
        self.origin = host
        self.cookie = f"{cookie_name}={session}"
        self.ws: websocket.WebSocket | None = None
        self._reader: gevent.Greenlet | None = None

    def _fire(self, name: str, started: float, length: int = 0, error: Exception | None = None):
        self.env.events.request.fire(
            request_type="WS", name=name, response_time=(time.perf_counter() - started) * 1000,
            response_length=length, exception=error, context={},
        )

    def connect(self) -> None:
        started = time.perf_counter()
        try:
            self.ws = websocket.create_connection(
                self.url, cookie=self.cookie, origin=self.origin, timeout=10)
            self._fire("connect", started)
            self._reader = gevent.spawn(self._read)
        except Exception as e:  # noqa: BLE001 - every failure is a stat, not a crash
            self.ws = None
            self._fire("connect", started, error=e)

    def _read(self) -> None:
        while self.ws:
            try:
                raw = self.ws.recv()
            except websocket.WebSocketTimeoutException:
                continue
            except Exception:  # noqa: BLE001 - closed
                return
            if not raw:
                continue
            try:
                event = json.loads(raw).get("type", "unknown")
            except ValueError:
                event = "invalid"
            # Received events are counted (time 0), so you can see the push volume.
            self.env.events.request.fire(
                request_type="WS recv", name=event, response_time=0,
                response_length=len(raw), exception=None, context={},
            )

    def send(self, event: str, payload: dict) -> None:
        if not self.ws:
            return
        started = time.perf_counter()
        body = json.dumps({"type": event, **payload})  # same frame as the web client
        try:
            self.ws.send(body)
            self._fire(event, started, len(body))
        except Exception as e:  # noqa: BLE001
            self._fire(event, started, error=e)

    def close(self) -> None:
        ws, self.ws = self.ws, None
        if ws:
            try:
                ws.close()
            except Exception:  # noqa: BLE001
                pass
        if self._reader:
            self._reader.kill(block=False)
