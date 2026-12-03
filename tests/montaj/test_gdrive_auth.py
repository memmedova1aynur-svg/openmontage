"""OAuth refresh-token meneceri (saxta token serveri; real hesab/sirr YOX)."""

import json
import re
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import ClassVar

import pytest

from montaj.agency import gdrive_auth as A
from montaj.agency import gdrive_transfer as G

ROOT = Path(__file__).resolve().parents[2]


class Tok(BaseHTTPRequestHandler):
    calls: ClassVar[list] = []
    mode: ClassVar[dict] = {"error": None, "scope": "https://www.googleapis.com/auth/drive.readonly", "n": 0}

    def log_message(self, *a):
        pass

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode()
        self.calls.append(body)
        Tok.mode["n"] += 1
        if self.mode["error"]:
            out, code = {"error": self.mode["error"]}, 400
        else:
            out, code = {"access_token": f"AT{Tok.mode['n']}", "expires_in": 3600, "scope": self.mode["scope"], "token_type": "Bearer"}, 200
        b = json.dumps(out).encode()
        self.send_response(code); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)


@pytest.fixture()
def srv(monkeypatch):
    Tok.calls.clear()
    Tok.mode.update({"error": None, "scope": "https://www.googleapis.com/auth/drive.readonly", "n": 0})
    A.TokenManager._cache.clear()
    s = ThreadingHTTPServer(("127.0.0.1", 0), Tok)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    env = {"GDRIVE_TOKEN_URL": f"http://127.0.0.1:{s.server_port}/token", "GDRIVE_CLIENT_ID": "cid", "GDRIVE_CLIENT_SECRET": "SECRET-X", "GDRIVE_REFRESH_TOKEN": "REFRESH-Y"}
    yield env
    s.shutdown()


def test_access_token_is_cached_then_auto_refreshed_before_expiry(srv):
    clock = [1000.0]
    tm = A.TokenManager(srv, now=lambda: clock[0])
    assert tm.access_token() == "AT1" and tm.access_token() == "AT1" and len(Tok.calls) == 1        # keşdən
    clock[0] += 3600 - 60                                                                              # bitməyə <120 s qalıb → özü yeniləyir
    assert tm.access_token() == "AT2" and len(Tok.calls) == 2
    assert "refresh_token=REFRESH-Y" in Tok.calls[0] and "grant_type=refresh_token" in Tok.calls[0]


def test_revoked_grant_and_bad_client_give_clear_errors_without_leaking_secrets(srv):
    Tok.mode["error"] = "invalid_grant"
    with pytest.raises(A.AuthError) as e:
        A.TokenManager(srv).access_token()
    assert "yenidən təsdiqləyin" in str(e.value) and "REFRESH-Y" not in str(e.value) and "SECRET-X" not in str(e.value)
    Tok.mode["error"] = "invalid_client"
    A.TokenManager._cache.clear()
    with pytest.raises(A.AuthError) as e2:
        A.TokenManager(srv).access_token()
    assert "invalid_client" in str(e2.value) and "SECRET-X" not in str(e2.value)
    assert "REFRESH-Y" not in repr(A.TokenManager(srv)) and "SECRET-X" not in repr(A.TokenManager(srv))


def test_overly_broad_scope_is_rejected(srv):
    Tok.mode["scope"] = "https://www.googleapis.com/auth/drive"                                       # tam Drive girişi
    with pytest.raises(A.AuthError, match="geniş"):
        A.TokenManager(srv).access_token()
    Tok.mode["scope"] = "https://www.googleapis.com/auth/drive.readonly https://www.googleapis.com/auth/drive.file"
    A.TokenManager._cache.clear()
    assert A.TokenManager(srv).access_token()                                                           # readonly + file qəbul olunur


def test_transfer_uses_refresh_flow_and_manual_token_has_priority(srv, monkeypatch):
    for k, v in srv.items():
        monkeypatch.setenv(k, v)
    monkeypatch.delenv("GDRIVE_ACCESS_TOKEN", raising=False)
    assert G._headers()["Authorization"] == "Bearer AT1"                                               # refresh axını (əl ilə token yox)
    monkeypatch.setenv("GDRIVE_ACCESS_TOKEN", "MANUAL")
    assert G._headers()["Authorization"] == "Bearer MANUAL"
    monkeypatch.delenv("GDRIVE_ACCESS_TOKEN")
    Tok.mode["error"] = "invalid_grant"
    A.TokenManager._cache.clear()
    with pytest.raises(G.TransferError, match="yenidən təsdiqləyin"):
        G._headers()


def test_no_tokens_in_disk_cache_or_git(srv, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    A.TokenManager(srv).access_token()
    assert list(tmp_path.iterdir()) == []                                                               # token diskə yazılmır
    files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=False).stdout.split()
    pat = re.compile(r"ya29\.[0-9A-Za-z_-]{20,}|1//0[0-9A-Za-z_-]{30,}|GOCSPX-[0-9A-Za-z_-]{20,}")
    leaks = [f for f in files if f.endswith((".py", ".md", ".json", ".sh", ".txt", ".yml", ".yaml")) and (ROOT / f).is_file()
             and pat.search((ROOT / f).read_text(encoding="utf-8", errors="ignore"))]
    assert leaks == [], leaks                                                                           # Git-də token/client secret nümunəsi yoxdur
