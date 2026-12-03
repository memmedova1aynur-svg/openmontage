"""drive_flow: şəxsi fayl endirmə, təhvil qovluğuna yükləmə, təkrarın qarşısı, müştəri izolyasiyası, agent mübadiləsi — saxta Drive serveri ilə (real Drive çağırılmır)."""

import hashlib
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import ClassVar
from urllib.parse import parse_qs, unquote, urlparse

import pytest

from montaj.agency import drive_flow as F
from montaj.agency import gdrive_transfer as G
from montaj.agency import taskmodel

TOKEN = "unit-test-token-not-real"
SRC_ID = "S" * 30
FOLDER = "F" * 30
OTHER_FOLDER = "O" * 30
A, B = "Aynur Həkimova", "Səidə Əliyeva"
DATA = b"montaj-video-bytes" * 5000


class Drive(BaseHTTPRequestHandler):
    files: ClassVar[dict] = {}
    folders: ClassVar[dict] = {}
    log: ClassVar[list] = []
    session: ClassVar[dict] = {}

    def log_message(self, *a):
        pass

    def _json(self, code, obj, headers=None):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers(); self.wfile.write(b)

    def _ok(self):
        if self.headers.get("Authorization") != f"Bearer {TOKEN}":
            self.send_response(401); self.send_header("Content-Length", "0"); self.end_headers(); return False
        return True

    def do_GET(self):
        self.log.append(("GET", self.path))
        if not self._ok():
            return
        u = urlparse(self.path)
        qs = parse_qs(u.query)
        if u.path == "/drive/v3/files":
            q = unquote(qs["q"][0])
            par = re.search(r"'(\w+)' in parents", q).group(1)
            name = re.search(r"name = '(.*)'$", q).group(1)
            return self._json(200, {"files": [{"id": i, "name": f["name"], "md5Checksum": hashlib.md5(f["data"]).hexdigest(), "webViewLink": f"https://drive.example/{i}"} for i, f in self.files.items() if f.get("parent") == par and f["name"] == name]})
        fid = u.path.rsplit("/", 1)[1]
        if fid in self.folders:
            f = self.folders[fid]
            return self._json(404, {}) if f.get("hidden") else self._json(200, {"id": fid, "mimeType": "application/vnd.google-apps.folder", "trashed": False,
                                                                            "capabilities": {"canAddChildren": f["can_add"]}})
        if fid not in self.files:
            return self._json(404, {})
        d = self.files[fid]["data"]
        if "alt" not in qs:
            return self._json(200, {"id": fid, "name": self.files[fid]["name"], "size": str(len(d)), "md5Checksum": self.files[fid].get("md5") or hashlib.md5(d).hexdigest()})
        self.send_response(200); self.send_header("Content-Length", str(len(d))); self.end_headers(); self.wfile.write(d)

    def do_POST(self):
        self.log.append(("POST", self.path))
        if not self._ok():
            return
        meta = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
        par = self.folders.get(meta["parents"][0])
        if not par or par.get("hidden") or par.get("no_session"):
            return self._json(404, {})
        Drive.session = {"meta": meta}
        self.send_response(200)
        self.send_header("Location", f"http://127.0.0.1:{self.server.server_port}/session/1"); self.send_header("Content-Length", "0"); self.end_headers()

    def do_PUT(self):
        self.log.append(("PUT", self.path))
        if not self._ok():
            return
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        m = Drive.session["meta"]
        nid = f"new{len(self.files)}"
        self.files[nid] = {"name": m["name"], "parent": m["parents"][0], "data": body}
        self._json(200, {"id": nid, "name": m["name"], "size": str(len(body)), "md5Checksum": hashlib.md5(body).hexdigest(), "webViewLink": f"https://drive.example/{nid}"})


@pytest.fixture()
def env(monkeypatch, tmp_path):
    Drive.files = {SRC_ID: {"name": "raw.mp4", "data": DATA}}
    Drive.folders = {FOLDER: {"can_add": True}, OTHER_FOLDER: {"can_add": True}}
    Drive.log = []
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Drive)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setattr(G, "API", f"http://127.0.0.1:{srv.server_port}")
    monkeypatch.setenv("GDRIVE_ACCESS_TOKEN", TOKEN)
    monkeypatch.setenv("MONTAJ_WORKSPACES_DIR", str(tmp_path / "ws"))
    yield tmp_path
    srv.shutdown()


def _task(client=A, tid="T-1", src=SRC_ID, prio="P2"):
    return taskmodel.make(task_id=tid, client=client, source_file_id=src, priority=prio)


def _out(tmp_path, name="final.mp4", data=b"final-render" * 4000):
    p = tmp_path / name
    p.write_bytes(data)
    return p


def test_download_private_file_verified_and_not_repeated(env):
    F.enqueue(A, _task())
    r = F.download_for_task(A, "T-1")
    assert not r["reused"] and r["md5"] == hashlib.md5(DATA).hexdigest() and Path(r["path"]).read_bytes() == DATA
    assert "/ws/" in r["path"] and "inbox" in r["path"]
    n = sum(1 for m, p in Drive.log if "alt=media" in p)
    assert F.download_for_task(A, "T-1")["reused"] and sum(1 for m, p in Drive.log if "alt=media" in p) == n


def test_download_refused_without_task_or_when_blocked(env):
    with pytest.raises(F.FlowError, match="növbəsində yoxdur"):
        F.download_for_task(A, "nope")
    F.enqueue("Company Brand", _task("Company Brand", "T-9"))
    with pytest.raises(F.FlowError, match="BLOCKED"):
        F.download_for_task("Company Brand", "T-9")


def test_download_md5_mismatch_discarded(env):
    Drive.files[SRC_ID]["md5"] = "0" * 32
    F.enqueue(A, _task())
    with pytest.raises(F.FlowError, match="MD5"):
        F.download_for_task(A, "T-1")


def test_upload_requires_registered_folder_and_write_permission(env):
    F.enqueue(A, _task())
    out = _out(env)
    with pytest.raises(F.FlowError, match="təhvil qovluğu yoxdur"):
        F.upload_result(A, "T-1", out)
    F.register_delivery_folder(A, FOLDER, "istifadəçi")
    Drive.folders[FOLDER]["can_add"] = False
    with pytest.raises(F.FlowError, match="yazma icazəsi yoxdur"):
        F.upload_result(A, "T-1", out)
    assert not [1 for m, _ in Drive.log if m in ("POST", "PUT")]          # icazə yoxdursa heç nə yazılmır
    Drive.folders[FOLDER].update(can_add=True, no_session=True)           # icazə görünür, amma tətbiq sessiya aça bilmir
    with pytest.raises(F.FlowError, match="sessiyası açılmadı"):
        F.upload_result(A, "T-1", out)
    assert not [1 for m, _ in Drive.log if m == "PUT"]
    Drive.folders[FOLDER].update(no_session=False, hidden=True)           # drive.file: mövcud qovluq görünmür
    with pytest.raises(F.FlowError, match="drive.file"):
        F.upload_result(A, "T-1", out)


def test_upload_verified_and_duplicates_prevented(env):
    F.enqueue(A, _task())
    F.register_delivery_folder(A, FOLDER, "istifadəçi")
    out = _out(env)
    r1 = F.upload_result(A, "T-1", out)
    assert r1["duplicate"] is None and r1["md5"] == hashlib.md5(out.read_bytes()).hexdigest()
    posts = sum(1 for m, _ in Drive.log if m == "POST")
    assert F.upload_result(A, "T-1", out)["duplicate"] == "ledger" and sum(1 for m, _ in Drive.log if m == "POST") == posts
    (F.workspace._dir(A) / F.LEDGER).unlink()                              # reyestr itib → Drive-da eyni MD5 tapılır
    assert F.upload_result(A, "T-1", out)["duplicate"] == "drive" and sum(1 for m, _ in Drive.log if m == "POST") == posts
    out2 = _out(env, data=b"different" * 4000)                             # eyni ad, fərqli məzmun → üzərinə yazılmır, yeni ad
    r2 = F.upload_result(A, "T-1", out2)
    assert r2["duplicate"] is None and Drive.files[r2["id"]]["name"] != "final.mp4"
    assert not any("permissions" in p for _, p in Drive.log)               # heç vaxt paylaşılmır


def test_client_isolation(env):
    F.register_delivery_folder(A, FOLDER, "istifadəçi")
    with pytest.raises(F.FlowError, match="başqa müştərinin"):
        F.register_delivery_folder(B, FOLDER, "istifadəçi")
    with pytest.raises(F.FlowError, match="başqa müştəriyə aiddir"):       # təsdiqli mənbə qovluğu xəritəsi (folder_map.json)
        F.register_delivery_folder(B, "1S-CnA8fCuct8EeqAUK2wHFKgPBAOyos8", "istifadəçi")
    with pytest.raises(F.FlowError, match="təsdiq"):
        F.register_delivery_folder(B, OTHER_FOLDER, " ")
    F.enqueue(A, _task())
    F.register_delivery_folder(B, OTHER_FOLDER, "istifadəçi")
    with pytest.raises(F.FlowError, match="növbəsində yoxdur"):            # B müştərisi A-nın tapşırığına yükləyə bilmir
        F.upload_result(B, "T-1", _out(env))
    with pytest.raises(F.FlowError, match="başqa müştəriyə"):
        F.enqueue(B, _task(A, "T-2", "X" * 30))
    F.upload_result(A, "T-1", _out(env))
    assert F.workspace.load(B, F.LEDGER, {}) == {} and F.workspace._dir(A) != F.workspace._dir(B)


def test_agent_exchange_claim_submit(env):
    F.enqueue(A, _task(tid="T-low", src="L" * 30, prio="P3"))
    F.enqueue(A, _task(tid="T-hi", src="H" * 30, prio="P1"))
    assert F.enqueue(A, _task(tid="T-hi", src="H" * 30, prio="P1"))["enqueued"] is False          # təkrar
    t = F.claim(A, "agent-1")
    assert t["task_id"] == "T-hi" and t["status"] == "IN PROGRESS"
    assert F.claim(A, "agent-2")["task_id"] == "T-low"                                            # eyni tapşırıq ikinci agentə verilmir
    assert F.claim(A, "agent-3") is None
    F.register_delivery_folder(A, FOLDER, "istifadəçi")
    out = _out(env)
    with pytest.raises(F.FlowError, match="reyestrində yoxdur"):                                  # yükləmədən nəticə yazmaq olmaz
        F.submit_result(A, "T-hi", "agent-1", link="https://x.example/1", md5="a" * 32)
    up = F.upload_result(A, "T-hi", out)
    with pytest.raises(F.FlowError, match="götürmüş agent"):
        F.submit_result(A, "T-hi", "agent-2", link=up["link"], md5=up["md5"])
    with pytest.raises(F.FlowError, match="QC"):
        F.submit_result(A, "T-hi", "agent-1", link=up["link"], md5=up["md5"], status="COMPLETED")
    done = F.submit_result(A, "T-hi", "agent-1", link=up["link"], md5=up["md5"])
    assert done["status"] == "WAITING APPROVAL" and done["result_link"] == up["link"]
    assert [x["status"] for x in F.workspace.load(A, F.QUEUE, [])] == ["IN PROGRESS", "WAITING APPROVAL"]
    assert F.enqueue(A, _task(tid="T-new", src="H" * 30, prio="P1"))["duplicate_of"] == "T-hi"   # bitmiş eyni mənbə təkrar növbəyə düşmür


def test_no_secret_in_state_files(env):
    F.enqueue(A, _task())
    F.register_delivery_folder(A, FOLDER, "istifadəçi")
    F.download_for_task(A, "T-1")
    F.upload_result(A, "T-1", _out(env))
    for f in (env / "ws").rglob("*.json"):
        assert TOKEN not in f.read_text(encoding="utf-8")


def test_auth_status_reports_scopes_without_token(monkeypatch):
    from montaj.agency import gdrive_auth

    monkeypatch.setattr(gdrive_auth.TokenManager, "refresh", lambda self: {"expires_in": 3599, "scopes": ["https://www.googleapis.com/auth/drive.file", "https://www.googleapis.com/auth/drive.readonly"]})
    s = F.auth_status()
    assert s["can_read"] and s["can_write_app_files"] and "token" not in json.dumps(s).lower().replace("expires", "")
