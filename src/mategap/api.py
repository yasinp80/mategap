"""A small client for the parts of FACEIT's Data API that mategap needs."""

import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from mategap import __version__

BASE = "https://open.faceit.com/data/v4"
GAME = "cs2"
RETRY_WAITS = (5, 15)  # seconds, for "too many requests" and "unavailable"

MESSAGES = {
    401: "FACEIT did not accept the API key (401). Copy it again from App Studio.",
    403: "FACEIT refused the request (403). Check that the key is a server-side key and active.",
    404: "FACEIT has no such player or match (404). Nicknames are case-sensitive.",
    429: "Too many requests (429). Wait a few minutes and run it again.",
    503: "FACEIT's API is unavailable right now (503). Try again later.",
}


class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never follow a redirect, so the key can't be sent to another address."""

    def redirect_request(self, *args, **kwargs):
        return None


class Client:
    def __init__(self, key, base=BASE, sleep=time.sleep):
        self._key = key
        self._base = base
        self._sleep = sleep
        self._opener = urllib.request.build_opener(_NoRedirect)

    def get(self, path, **params):
        url = self._base + path
        if params:
            url += "?" + urllib.parse.urlencode(params)
        request = urllib.request.Request(url, headers={
            "Authorization": "Bearer " + self._key,
            "Accept": "application/json",
            "User-Agent": "mategap/" + __version__,
        })
        for wait in (*RETRY_WAITS, None):
            try:
                with self._opener.open(request, timeout=30) as response:
                    data = json.loads(response.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                if e.code in (429, 503) and wait is not None:
                    print(f"FACEIT is busy ({e.code}), waiting {wait} seconds...", file=sys.stderr)
                    self._sleep(wait)
                    continue
                message = MESSAGES.get(e.code, f"FACEIT answered with error {e.code}.")
                raise ApiError(e.code, message) from None
            except OSError:
                raise ApiError(None, "Could not reach FACEIT's API. Check your connection.") from None
            except ValueError:
                raise ApiError(None, "FACEIT sent an answer that is not valid JSON.") from None
            if not isinstance(data, dict):
                raise ApiError(None, "FACEIT sent an answer with an unexpected shape.")
            return data

    def player_id(self, nickname):
        player_id = self.get("/players", nickname=nickname, game=GAME).get("player_id")
        if not player_id:
            raise ApiError(None, "FACEIT sent a player without an id.")
        return player_id

    def match_ids(self, player_id, limit, since=None):
        params = {"game": GAME, "limit": limit}
        if since is not None:
            params["from"] = int(since)
        items = self.get(f"/players/{_quote(player_id)}/history", **params).get("items") or []
        return [m["match_id"] for m in items if m.get("match_id")]

    def match_stats(self, match_id):
        return self.get(f"/matches/{_quote(match_id)}/stats")


def _quote(value):
    return urllib.parse.quote(str(value), safe="")
