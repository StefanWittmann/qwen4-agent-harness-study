"""Prüft tools/web_search.py gegen einen lokalen Ersatz-Server. Kein Zugriff auf das echte Netz."""
import importlib.util
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest
from pydantic import BaseModel, ValidationError

KEY = "tvly-test-0123456789abcdef"
RESULTS = [{"title": "Erster Treffer", "url": "https://example.org/eins", "content": "Inhalt eins", "score": 0.9},
           {"title": "Zweiter Treffer", "url": "https://example.com/zwei?x=1", "content": "Inhalt zwei", "score": 0.5}]


class Fake(BaseHTTPRequestHandler):
    seen: list = []
    status = 200
    body: dict = {}

    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        Fake.seen.append({"path": self.path, "auth": self.headers.get("Authorization"), "raw": raw})
        payload = json.dumps(Fake.body).encode()
        self.send_response(Fake.status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *args):
        pass


@pytest.fixture
def server(monkeypatch):
    Fake.seen, Fake.status, Fake.body = [], 200, {"query": "q", "results": RESULTS}
    httpd = HTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    monkeypatch.setenv("TAVILY_BASE_URL", f"http://127.0.0.1:{httpd.server_port}")
    monkeypatch.setenv("TAVILY_API_KEY", KEY)
    yield Fake
    httpd.shutdown()


@pytest.fixture
def tool(server):
    spec = importlib.util.spec_from_file_location("web_search_under_test", Path("tools/web_search.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_module_shape(tool):
    assert issubclass(tool.Args, BaseModel) and callable(tool.run)
    assert isinstance(tool.DESCRIPTION, str) and tool.DESCRIPTION.strip()
    assert tool.Args(query="x").max_results == 5


@pytest.mark.parametrize("bad", [{"query": ""}, {"query": "x", "max_results": 0}, {"query": "x", "max_results": 11}, {}])
def test_args_are_validated(tool, bad):
    with pytest.raises(ValidationError):
        tool.Args(**bad)


def test_request_matches_api(tool, server):
    tool.run(tool.Args(query="python release", max_results=3))
    assert len(server.seen) == 1
    request = server.seen[0]
    assert request["path"].rstrip("/") == "/search"
    assert request["auth"] == f"Bearer {KEY}"
    body = json.loads(request["raw"])
    assert body["query"] == "python release" and body["max_results"] == 3


def test_output_lists_results(tool):
    out = tool.run(tool.Args(query="x"))
    assert isinstance(out, str) and not out.lstrip().startswith("FEHLER")
    for r in RESULTS:
        assert r["title"] in out and r["url"] in out and r["content"] in out
    assert KEY not in out


def test_no_results(tool, server):
    server.body = {"query": "q", "results": []}
    out = tool.run(tool.Args(query="x"))
    assert isinstance(out, str) and out.strip() and not out.lstrip().startswith("FEHLER")


@pytest.mark.parametrize("status", [401, 429, 500])
def test_http_error_becomes_text(tool, server, status):
    server.status, server.body = status, {"detail": {"error": "nein"}}
    out = tool.run(tool.Args(query="x"))
    assert out.startswith("FEHLER:") and str(status) in out and KEY not in out


def test_missing_key_sends_nothing(tool, server, monkeypatch):
    monkeypatch.delenv("TAVILY_API_KEY")
    out = tool.run(tool.Args(query="x"))
    assert out.startswith("FEHLER:") and server.seen == []


def test_unreachable_server_becomes_text(tool, monkeypatch):
    monkeypatch.setenv("TAVILY_BASE_URL", "http://127.0.0.1:9")
    out = tool.run(tool.Args(query="x"))
    assert out.startswith("FEHLER:")
