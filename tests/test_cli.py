import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlsplit

import pytest

from mategap import cli, demo
from mategap.api import ApiError, Client

KEY = "test-key-not-real"


@pytest.fixture
def server():
    """A stand-in for the Data API on this computer. `replies` maps a path to queued answers."""
    state = {"replies": {}, "seen": []}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            url = urlsplit(self.path)
            state["seen"].append((url.path, parse_qs(url.query), self.headers["Authorization"]))
            queue = state["replies"].get(url.path, [(404, {})])
            status, body = queue.pop(0) if len(queue) > 1 else queue[0]
            self.send_response(status)
            if status == 302:
                self.send_header("Location", body)
            self.end_headers()
            self.wfile.write(body.encode() if isinstance(body, str) else json.dumps(body).encode())

        def log_message(self, *args):
            pass

    httpd = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    state["base"] = f"http://127.0.0.1:{httpd.server_port}"
    yield state
    httpd.shutdown()
    httpd.server_close()


def client(server, waits=None):
    return Client(KEY, base=server["base"], sleep=(waits if waits is not None else []).append)


def fill(server, count=3):
    server["replies"]["/players"] = [(200, {"player_id": demo.DEMO_ID})]
    items = [{"match_id": f"m{i}"} for i in range(count)]
    server["replies"][f"/players/{demo.DEMO_ID}/history"] = [(200, {"items": items})]
    for i, m in enumerate(demo.matches(count)):
        server["replies"][f"/matches/m{i}/stats"] = [(200, m)]


def test_full_run_prints_a_report_and_never_the_key(server, monkeypatch, capsys, tmp_path):
    fill(server)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv(cli.KEY_VARIABLE, KEY)
    monkeypatch.setattr(cli, "Client", lambda key: Client(key, base=server["base"]))
    cli.main(["someone", "-n", "3", "--days", "60"])
    out, err = capsys.readouterr()
    assert "someone: you and your teammates" in out and "3 maps" in out
    assert KEY not in out + err
    assert list(tmp_path.iterdir()) == []
    assert all(auth == "Bearer " + KEY for _, _, auth in server["seen"])
    history = next(q for path, q, _ in server["seen"] if path.endswith("/history"))
    assert history["limit"] == ["3"] and history["game"] == ["cs2"] and "from" in history


def test_match_without_stats_is_skipped(server):
    fill(server)
    del server["replies"]["/matches/m1/stats"]
    maps, skipped = cli.collect(client(server), "someone", 3)
    assert (len(maps), skipped) == (2, 1)


def test_waits_and_retries_when_busy(server):
    waits = []
    server["replies"]["/players"] = [(429, {}), (200, {"player_id": "x"})]
    assert client(server, waits).player_id("a") == "x"
    assert waits == [5]


def test_gives_up_after_the_last_retry(server):
    waits = []
    server["replies"]["/players"] = [(429, {})]
    with pytest.raises(ApiError) as e:
        client(server, waits).player_id("a")
    assert e.value.status == 429 and waits == [5, 15]


def test_redirect_is_not_followed(server):
    server["replies"]["/players"] = [(302, server["base"] + "/elsewhere")]
    with pytest.raises(ApiError):
        client(server).player_id("a")
    assert [path for path, _, _ in server["seen"]] == ["/players"]


@pytest.mark.parametrize("body", ["not json", "[]"])
def test_odd_answers_are_reported(server, body):
    server["replies"]["/players"] = [(200, body)]
    with pytest.raises(ApiError):
        client(server).player_id("a")


def test_bad_key_message(server, monkeypatch):
    server["replies"]["/players"] = [(401, {})]
    monkeypatch.setenv(cli.KEY_VARIABLE, KEY)
    monkeypatch.setattr(cli, "Client", lambda key: Client(key, base=server["base"]))
    with pytest.raises(SystemExit, match="did not accept the API key"):
        cli.main(["someone"])


def test_no_connection():
    with pytest.raises(ApiError, match="Could not reach"):
        Client(KEY, base="http://127.0.0.1:1").player_id("a")


@pytest.mark.parametrize("argv", [[], ["x", "-n", "0"], ["x", "-n", "51"], ["x", "--days", "abc"]])
def test_bad_arguments(argv):
    with pytest.raises(SystemExit) as e:
        cli.main(argv)
    assert e.value.code == 2


def test_key_with_a_space_is_refused(monkeypatch):
    monkeypatch.setenv(cli.KEY_VARIABLE, "two words")
    with pytest.raises(SystemExit, match="does not look like"):
        cli.read_key()


def test_demo_needs_no_key(monkeypatch, capsys):
    monkeypatch.delenv(cli.KEY_VARIABLE, raising=False)
    cli.main(["--demo"])
    assert "DEMO: invented data" in capsys.readouterr().out
