"""Böyük fayl ötürməsi: sintetik 44 633 670 baytlıq fayl (pilot faylın ölçüsü) saxta Drive serveri ilə — kəsilmə + davam + MD5 + PUBLIC yoxdur."""

import hashlib
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import ClassVar

import numpy as np
import pytest

from montaj.agency import gdrive_transfer as G

SIZE = 44_633_670
TOKEN = "test-token-not-real"


class Drive(BaseHTTPRequestHandler):
    store: ClassVar[dict] = {}
    log: ClassVar[list] = []
    faults: ClassVar[dict] = {"drop_download": True, "fail_chunk": True}

    def log_message(self, *a):
        pass

    def _auth(self):
        if self.headers.get("Authorization") != f"Bearer {TOKEN}":
            self.send_response(401); self.end_headers(); return False
        return True

    def _json(self, code, obj, headers=None):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        self.log.append(("GET", self.path))
        if not self._auth():
            return
        m = re.match(r"/drive/v3/files/(\w+)\?(.*)", self.path)
        data = self.store["files"][m.group(1)]
        if "alt=media" not in m.group(2):
            return self._json(200, {"id": m.group(1), "size": str(len(data)), "md5Checksum": hashlib.md5(data).hexdigest()})
        start = int(re.match(r"bytes=(\d+)-", self.headers.get("Range", "bytes=0-")).group(1))
        body = data[start:]
        self.send_response(206 if start else 200)
        self.send_header("Content-Length", str(len(body))); self.end_headers()
        if self.faults["drop_download"] and start == 0:
            self.faults["drop_download"] = False
            self.wfile.write(body[: 20_000_000]); self.wfile.flush(); self.connection.close()
            return
        self.wfile.write(body)

    def do_POST(self):
        self.log.append(("POST", self.path))
        if not self._auth():
            return
        n = int(self.headers.get("Content-Length", 0))
        meta = json.loads(self.rfile.read(n))
        self.store["session"] = {"meta": meta, "buf": bytearray(), "total": int(self.headers["X-Upload-Content-Length"])}
        self.send_response(200)
        self.send_header("Location", f"http://127.0.0.1:{self.server.server_port}/session/1"); self.send_header("Content-Length", "0"); self.end_headers()

    def do_PUT(self):
        self.log.append(("PUT", self.path))
        if not self._auth():
            return
        s = self.store["session"]
        n = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(n) if n else b""
        cr = self.headers["Content-Range"]
        if cr.startswith("bytes */"):
            rng = {"Range": f"bytes=0-{len(s['buf']) - 1}"} if s["buf"] else {}
            return self._json(308, {}, rng)
        a, _b, total = map(int, re.match(r"bytes (\d+)-(\d+)/(\d+)", cr).groups())
        if self.faults["fail_chunk"] and a > 0:
            self.faults["fail_chunk"] = False
            self.send_response(503); self.send_header("Content-Length", "0"); self.end_headers()
            return
        if a != len(s["buf"]):
            return self._json(308, {}, {"Range": f"bytes=0-{len(s['buf']) - 1}"})
        s["buf"] += body
        if len(s["buf"]) == total:
            data = bytes(s["buf"])
            self.store["files"]["new1"] = data
            return self._json(200, {"id": "new1", "name": s["meta"]["name"], "size": str(total), "md5Checksum": hashlib.md5(data).hexdigest(),
                                    "webViewLink": "https://drive.example/new1"})
        self._json(308, {}, {"Range": f"bytes=0-{len(s['buf']) - 1}"})


@pytest.fixture()
def drive(monkeypatch):
    data = np.random.default_rng(0).bytes(SIZE)
    Drive.store = {"files": {"orig1": data}}
    Drive.log = []
    Drive.faults = {"drop_download": True, "fail_chunk": True}
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Drive)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setattr(G, "API", f"http://127.0.0.1:{srv.server_port}")
    monkeypatch.setenv("GDRIVE_ACCESS_TOKEN", TOKEN)
    yield data
    srv.shutdown()


def test_download_44mb_resumes_after_drop_and_verifies_md5(drive, tmp_path):
    r = G.download("orig1", tmp_path / "pilot.mp4")
    assert r["size"] == SIZE and (tmp_path / "pilot.mp4").read_bytes() == drive
    ranges = [e for e in Drive.log if e[0] == "GET" and "alt=media" in e[1]]
    assert len(ranges) >= 2                                                      # kəsildi → Range ilə davam etdi
    assert not (tmp_path / "pilot.mp4.part").exists()                             # atomik ad dəyişmə


def test_upload_44mb_resumable_survives_chunk_failure_and_never_makes_public(drive, tmp_path):
    src = tmp_path / "sinaq.mp4"
    src.write_bytes(drive)
    r = G.upload(src, "parent1", chunk=8 * 1024 * 1024)
    assert r["size"] == SIZE and Drive.store["files"]["new1"] == drive and r["link"]
    assert any(e[0] == "PUT" for e in Drive.log) and not any("permissions" in e[1] for e in Drive.log)   # PUBLIC edilmir
    assert Drive.store["session"]["meta"]["parents"] == ["parent1"]


def test_md5_mismatch_discards_download(drive, tmp_path, monkeypatch):
    monkeypatch.setattr(G, "md5_of", lambda p, bs=0: "0" * 32)
    with pytest.raises(G.TransferError):
        G.download("orig1", tmp_path / "x.mp4")
    assert not (tmp_path / "x.mp4").exists()                                      # pozulmuş fayl qəbul edilmir


def test_no_token_is_refused_and_chunk_alignment(monkeypatch, tmp_path):
    monkeypatch.delenv("GDRIVE_ACCESS_TOKEN", raising=False)
    monkeypatch.delenv("GDRIVE_PROXY_INJECTED", raising=False)
    f = tmp_path / "a.bin"
    f.write_bytes(b"x" * 10)
    with pytest.raises(G.TransferError):
        G.upload(f, "p")
    monkeypatch.setenv("GDRIVE_ACCESS_TOKEN", "t")
    with pytest.raises(G.TransferError):
        G.upload(f, "p", chunk=1000)                                              # 256 KiB-ın misli deyil


def test_connector_chunk_pack_roundtrip_and_tamper_detection(tmp_path):
    src = tmp_path / "pilot.mp4"
    src.write_bytes(np.random.default_rng(1).bytes(SIZE))
    mp = G.split(src, tmp_path / "parts")
    man = json.loads(mp.read_text())
    assert len(man["parts"]) == 9 and all(p["size"] <= G.PART for p in man["parts"]) and man["size"] == SIZE
    out = G.join(mp, tmp_path / "parts", tmp_path / "joined.mp4")
    assert (tmp_path / "joined.mp4").read_bytes() == src.read_bytes() and out["sha256"] == man["sha256"]
    bad = tmp_path / "parts" / man["parts"][3]["name"]
    bad.write_bytes(b"z" + bad.read_bytes()[1:])
    with pytest.raises(G.TransferError):
        G.join(mp, tmp_path / "parts", tmp_path / "joined2.mp4")
    assert not (tmp_path / "joined2.mp4").exists()
