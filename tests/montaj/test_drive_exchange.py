"""drive_exchange: Drive-əsaslı növbə/nəticə mübadiləsi — iki MÜSTƏQİL "sessiya" (ayrı iş mühiti qovluğu) yalnız Drive vasitəsilə danışır."""

import hashlib
import itertools
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import ClassVar
from urllib.parse import parse_qs, unquote, urlparse

import pytest
import requests

from montaj.agency import drive_exchange as X
from montaj.agency import drive_flow as F
from montaj.agency import gdrive_transfer as G
from montaj.agency import taskmodel

TOKEN = "unit-test-token-not-real"
ROOT = "R" * 30
A, B = "Aynur Həkimova", "Səidə Əliyeva"
FOLDER_MIME = "application/vnd.google-apps.folder"


class Drive(BaseHTTPRequestHandler):
    items: ClassVar[dict] = {}
    seq: ClassVar[itertools.count] = itertools.count(1)
    log: ClassVar[list] = []
    session: ClassVar[dict] = {}

    def log_message(self, *a):
        pass

    def _json(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def _new(self, name, parent, mime, data=b""):
        n = next(self.seq)
        fid = f"id{n:04d}" + "x" * 20
        self.items[fid] = {"name": name, "parents": [parent], "mimeType": mime, "data": data, "createdTime": f"2026-12-03T10:00:{n:02d}Z"}
        return fid

    def _pub(self, fid):
        i = self.items[fid]
        return {"id": fid, "name": i["name"], "mimeType": i["mimeType"], "createdTime": i["createdTime"], "parents": i["parents"], "md5Checksum": hashlib.md5(i["data"]).hexdigest(),
                "webViewLink": f"https://drive.example/{fid}", "capabilities": {"canAddChildren": True}, "trashed": False}

    def do_GET(self):
        self.log.append(("GET", self.path))
        if self.headers.get("Authorization") != f"Bearer {TOKEN}":
            self.send_response(401); self.send_header("Content-Length", "0"); self.end_headers(); return
        u = urlparse(self.path); qs = parse_qs(u.query)
        if u.path == "/drive/v3/files":
            q = unquote(qs["q"][0])
            par = re.search(r"'(\w+)' in parents", q).group(1)
            res = [self._pub(i) for i, f in self.items.items() if par in f["parents"]]
            if m := re.search(r"name = '(.*?)(?<!\\)'", q):
                res = [r for r in res if r["name"] == m.group(1).replace("\\'", "'")]
            if m := re.search(r"name contains '(.*?)(?<!\\)'", q):
                res = [r for r in res if m.group(1) in r["name"]]
            if "mimeType = " in q:
                res = [r for r in res if r["mimeType"] == FOLDER_MIME]
            return self._json(200, {"files": sorted(res, key=lambda r: (r["createdTime"], r["id"]))})
        fid = u.path.rsplit("/", 1)[1]
        if fid not in self.items:
            return self._json(404, {})
        if "alt" in qs:
            d = self.items[fid]["data"]
            self.send_response(200); self.send_header("Content-Length", str(len(d))); self.end_headers(); self.wfile.write(d); return
        self._json(200, self._pub(fid))

    def do_POST(self):
        self.log.append(("POST", self.path))
        if self.headers.get("Authorization") != f"Bearer {TOKEN}":
            self.send_response(401); self.send_header("Content-Length", "0"); self.end_headers(); return
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if "uploadType=multipart" in self.path:
            parts = body.split(b"\r\n")
            meta = json.loads(next(p for p in parts if p.startswith(b"{") and b"parents" in p))
            data = next(p for p in parts if p.startswith(b"{") and b"parents" not in p)
            return self._json(200, self._pub(self._new(meta["name"], meta["parents"][0], meta["mimeType"], data)))
        meta = json.loads(body)
        if "uploadType=resumable" in self.path:
            Drive.session = meta
            self.send_response(200); self.send_header("Location", f"http://127.0.0.1:{self.server.server_port}/session/1"); self.send_header("Content-Length", "0"); self.end_headers(); return
        self._json(200, self._pub(self._new(meta["name"], meta["parents"][0], meta["mimeType"])))

    def do_PUT(self):
        self.log.append(("PUT", self.path))
        data = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        m = Drive.session
        self._json(200, self._pub(self._new(m["name"], m["parents"][0], "application/octet-stream", data)) | {"size": str(len(data))})


@pytest.fixture()
def drive(monkeypatch, tmp_path):
    Drive.items = {ROOT: {"name": "Creative Production Output", "parents": ["root"], "mimeType": FOLDER_MIME, "data": b"", "createdTime": "2026-01-01T00:00:00Z"}}
    Drive.seq = itertools.count(1)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Drive)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setattr(G, "API", f"http://127.0.0.1:{srv.server_port}")
    monkeypatch.setenv("GDRIVE_ACCESS_TOKEN", TOKEN)
    monkeypatch.setenv("MONTAJ_WORKSPACES_DIR", str(tmp_path / "sessionA"))
    yield tmp_path
    srv.shutdown()


def _session(monkeypatch, tmp, name):
    monkeypatch.setenv("MONTAJ_WORKSPACES_DIR", str(tmp / name))   # ayrı konteyner/iş mühiti: heç bir ortaq yerli fayl yoxdur


def test_provision_is_idempotent_and_registers(drive):
    r1 = X.provision(A, "istifadəçi", root=ROOT)
    assert r1["client_folder"]["created"] and r1["edited_reels"]["created"] and r1["exchange"]["created"]
    n = len(Drive.items)
    r2 = X.provision(A, "istifadəçi", root=ROOT)
    assert not r2["edited_reels"]["created"] and not r2["client_folder"]["created"] and len(Drive.items) == n        # təkrar qovluq yoxdur
    assert F.delivery_folder(A) == r1["edited_reels"]["id"] and X.exchange_folder(A) == r1["exchange"]["id"]
    X.provision(B, "istifadəçi", root=ROOT)
    with pytest.raises(F.FlowError, match="başqa müştərinin"):
        F.register_delivery_folder(B, r1["edited_reels"]["id"], "istifadəçi")


def test_cross_session_exchange_via_drive_only(drive, monkeypatch):
    # sessiya 1 (Master): qovluqları qurur, tapşırığı Drive növbəsinə qoyur
    X.provision(A, "istifadəçi", root=ROOT)
    t = taskmodel.make(task_id="T-1", client=A, source_file_id="S" * 30, priority="P1")
    assert X.publish_task(A, t)["published"] and not X.publish_task(A, t)["published"]
    master_state = dict(F.workspace.load(A, F.FOLDERS, {}))
    # sessiya 2 (müştəri çatı): TAMAMİLƏ ayrı yerli mühit; qovluq ID-ləri Drive-dan/qeyddən bərpa olunur
    _session(monkeypatch, drive, "sessionB")
    assert F.workspace.load(A, F.FOLDERS, {}) == {}
    F.workspace.save(A, F.FOLDERS, master_state)           # git-izlənən drive_folders.json-un surəti (başqa sessiya git-dən alır)
    seen = X.open_tasks(A)
    assert [x["task_id"] for x in seen] == ["T-1"]
    assert X.claim_remote(A, "T-1", "chat-B") is True
    out = drive / "final.mp4"; out.write_bytes(b"render" * 5000)
    F.workspace.save(A, F.QUEUE, [t])                      # yerli növbə yalnız yükləmə yoxlaması üçündür
    up = F.upload_result(A, "T-1", out)
    assert X.post_result(A, "T-1", "chat-B", file_id=up["id"], md5=up["md5"])["posted"]
    # sessiya 1 yenidən: nəticəni YALNIZ Drive-dan oxuyur və doğrulayır
    _session(monkeypatch, drive, "sessionA")
    r = X.fetch_result(A, "T-1")
    assert r["verified"] and r["agent"] == "chat-B" and r["link"] == up["link"]
    assert X.open_tasks(A) == []                           # bitmiş tapşırıq növbədə qalmır


def test_claim_race_single_winner_and_no_double_result(drive, monkeypatch):
    X.provision(A, "istifadəçi", root=ROOT)
    X.publish_task(A, taskmodel.make(task_id="T-2", client=A, source_file_id="S" * 30))
    first = X.claim_remote(A, "T-2", "agent-1")
    second = X.claim_remote(A, "T-2", "agent-2")
    assert first is True and second is False
    assert X.open_tasks(A) == []                           # götürülmüş tapşırıq üçüncü agentə görünmür
    out = drive / "f.mp4"; out.write_bytes(b"x" * 9000)
    F.workspace.save(A, F.QUEUE, [taskmodel.make(task_id="T-2", client=A, source_file_id="S" * 30)])
    up = F.upload_result(A, "T-2", out)
    with pytest.raises(F.FlowError, match="götürməyib"):
        X.post_result(A, "T-2", "agent-2", file_id=up["id"], md5=up["md5"])
    X.post_result(A, "T-2", "agent-1", file_id=up["id"], md5=up["md5"])
    with pytest.raises(F.FlowError, match="artıq yazılıb"):
        X.post_result(A, "T-2", "agent-1", file_id=up["id"], md5=up["md5"])


def test_result_misrouted_to_other_client_rejected(drive):
    X.provision(A, "istifadəçi", root=ROOT)
    X.provision(B, "istifadəçi", root=ROOT)
    X.publish_task(A, taskmodel.make(task_id="T-3", client=A, source_file_id="S" * 30))
    X.claim_remote(A, "T-3", "agent-1")
    # fayl B müştərisinin qovluğuna yüklənib, A-nın nəticəsi kimi təqdim olunur
    F.workspace.save(B, F.QUEUE, [taskmodel.make(task_id="T-B", client=B, source_file_id="Q" * 30)])
    out = drive / "b.mp4"; out.write_bytes(b"b" * 9000)
    up = F.upload_result(B, "T-B", out)
    with pytest.raises(F.FlowError, match="DEYİL"):
        X.post_result(A, "T-3", "agent-1", file_id=up["id"], md5=up["md5"])
    assert X.fetch_result(A, "T-3") is None


def test_wrong_md5_rejected_and_write_test_idempotent(drive):
    X.provision(A, "istifadəçi", root=ROOT)
    w1 = F.write_test(A)
    assert w1["duplicate"] is None and F.write_test(A)["duplicate"] == "ledger"
    X.publish_task(A, taskmodel.make(task_id="T-4", client=A, source_file_id="S" * 30))
    X.claim_remote(A, "T-4", "agent-1")
    with pytest.raises(F.FlowError, match="MD5"):
        X.post_result(A, "T-4", "agent-1", file_id=w1["id"], md5="0" * 32)


def test_no_secret_in_exchange_files(drive):
    X.provision(A, "istifadəçi", root=ROOT)
    X.publish_task(A, taskmodel.make(task_id="T-5", client=A, source_file_id="S" * 30))
    assert all(TOKEN.encode() not in i["data"] for i in Drive.items.values())
    assert not any("permissions" in p for _, p in Drive.log)
    assert requests


def test_claim_of_unknown_task_creates_nothing(drive):
    X.provision(A, "istifadəçi", root=ROOT)
    n = len(Drive.items)
    with pytest.raises(F.FlowError, match="yoxdur"):
        X.claim_remote(A, "T-none", "agent-1")
    assert len(Drive.items) == n


def test_task_states_and_fire_markers_visible_across_sessions(drive, monkeypatch):
    X.provision(A, "istifadəçi", root=ROOT)
    X.publish_task(A, taskmodel.make(task_id="T-S", client=A, source_file_id="S" * 30, priority="P1"))
    assert X.task_states(A)[0] == {"task": X.task_states(A)[0]["task"], "claims": [], "result": False, "fires": []}
    assert X.post_fire(A, "T-S")["fire_no"] == 1 and X.post_fire(A, "T-S")["fire_no"] == 2
    X.claim_remote(A, "T-S", "chat-B")
    state = dict(F.workspace.load(A, F.FOLDERS, {}))
    _session(monkeypatch, drive, "sessionB")                       # başqa mühit eyni Drive vəziyyətini görür
    F.workspace.save(A, F.FOLDERS, state)
    s = X.task_states(A)[0]
    assert len(s["fires"]) == 2 and len(s["claims"]) == 1 and s["claims"][0]["agent"] == "chat-B" and s["result"] is False
