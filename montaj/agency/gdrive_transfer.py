"""Böyük video fayllarının təhlükəsiz Drive ötürməsi (Phase 3 §5).

Yol A — Drive API v3 (OAuth access token lazımdır): streaming endirmə (HTTP Range, `.part` ilə davam, ölçü/MD5 yoxlaması, atomik ad dəyişmə)
  və resumable yükləmə (session URI, 256 KiB-ın misli parçalar, kəsilmədə `bytes */N` sorğusu ilə davam, yükləmədən sonra ölçü + MD5 yoxlaması).
  Token YALNIZ mühit dəyişəni `GDRIVE_ACCESS_TOKEN`-dən (və ya proxy-nin yerinə qoyduğu başlıqdan) oxunur: Git-ə yazılmır, loqa düşmür.
  Fayl PUBLIC edilmir: `permissions` endpoint-i heç vaxt çağırılmır (testlə təsdiqlənir). Silmə/yeniləmə əməliyyatı yoxdur (yalnız GET + yeni fayl POST/PUT).
Yol B — mövcud Drive konnektoru (OAuth istəmir, ~7,5 MB/fayl limiti): fayl ≤5,5 MB parçalara bölünür (`chunkpack`), hər parça ayrıca yüklənir/endirilir,
  manifest (sha256) ilə birləşdirilib yoxlanır.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any

import requests

API = os.environ.get("GDRIVE_API_URL", "https://www.googleapis.com")
GRAN = 256 * 1024                      # resumable parça ölçüsü bu ədədin misli olmalıdır
CHUNK = 8 * 1024 * 1024
PART = 5_500_000                       # konnektor parça ölçüsü (base64 ilə sorğu < 10 MB)


class TransferError(RuntimeError):
    pass


def _headers() -> dict[str, str]:
    """Sıra: (1) əl ilə qısamüddətli GDRIVE_ACCESS_TOKEN; (2) avtomatik yenilənən OAuth (client+refresh token, gdrive_auth); (3) proxy-inject. Token heç yerdə çap olunmur."""
    tok = os.environ.get("GDRIVE_ACCESS_TOKEN")
    if tok:
        return {"Authorization": f"Bearer {tok}"}
    from montaj.agency import gdrive_auth

    tm = gdrive_auth.TokenManager()
    if tm.configured():
        try:
            return {"Authorization": f"Bearer {tm.access_token()}"}
        except gdrive_auth.AuthError as e:
            raise TransferError(str(e)) from None
    if os.environ.get("GDRIVE_PROXY_INJECTED") == "1":           # proxy Authorization başlığını özü əlavə edir (request_credential)
        return {"Authorization": "Bearer proxy-injected"}
    raise TransferError("Drive API girişi yoxdur: GDRIVE_CLIENT_ID/GDRIVE_CLIENT_SECRET/GDRIVE_REFRESH_TOKEN (tövsiyə) və ya GDRIVE_ACCESS_TOKEN. Quraşdırma: montaj/agency/OAUTH_QURULUM.md")


def _retry(fn, tries: int = 6, base: float = 0.5):
    last: Exception | None = None
    for i in range(tries):
        try:
            return fn()
        except (requests.ConnectionError, requests.Timeout, requests.exceptions.ChunkedEncodingError) as e:
            last = e
            time.sleep(min(base * 2 ** i, 8))
    raise TransferError(f"şəbəkə xətası ({tries} cəhd): {last}")


def md5_of(path: Path, bs: int = 1 << 20) -> str:
    h = hashlib.md5()
    with path.open("rb") as f:
        while chunk := f.read(bs):
            h.update(chunk)
    return h.hexdigest()


def metadata(file_id: str) -> dict[str, Any]:
    r = _retry(lambda: requests.get(f"{API}/drive/v3/files/{file_id}", params={"fields": "id,name,size,md5Checksum,mimeType,parents"},
                                    headers=_headers(), timeout=30))
    if r.status_code != 200:
        raise TransferError(f"metadata {r.status_code}")
    return r.json()


def download(file_id: str, dest: Path, progress=None) -> dict[str, Any]:
    """Streaming + davam edən endirmə (yalnız oxuma; Drive-dakı orijinala toxunmur). Ölçü və MD5 uyğun gəlməsə atılır."""
    meta = metadata(file_id)
    size = int(meta["size"])
    part = dest.with_suffix(dest.suffix + ".part")
    dest.parent.mkdir(parents=True, exist_ok=True)
    for _ in range(12):
        have = part.stat().st_size if part.is_file() else 0
        if have >= size:
            break
        try:
            r = requests.get(f"{API}/drive/v3/files/{file_id}", params={"alt": "media"},
                             headers={**_headers(), "Range": f"bytes={have}-"}, stream=True, timeout=60)
            if r.status_code not in (200, 206):
                raise TransferError(f"endirmə {r.status_code}")
            if r.status_code == 200 and have:
                have = 0                                   # server Range-i ignor edib → əvvəldən
                part.unlink()
            with part.open("ab") as f:
                for chunk in r.iter_content(CHUNK):
                    f.write(chunk)
                    if progress:
                        progress(f.tell() / size)
        except (requests.ConnectionError, requests.Timeout, requests.exceptions.ChunkedEncodingError):
            time.sleep(0.2)
    if not part.is_file() or part.stat().st_size != size:
        raise TransferError(f"endirmə tamamlanmadı: {part.stat().st_size if part.is_file() else 0}/{size}")
    if meta.get("md5Checksum") and md5_of(part) != meta["md5Checksum"]:
        part.unlink()
        raise TransferError("MD5 uyğun gəlmir — fayl atıldı")
    part.replace(dest)
    return {"path": str(dest), "size": size, "md5": meta.get("md5Checksum") or md5_of(dest)}


def upload(src: Path, parent_id: str, name: str | None = None, mime: str = "video/mp4", chunk: int = CHUNK) -> dict[str, Any]:
    """Resumable yükləmə. Yalnız YENİ fayl yaradır (üzərinə yazmır/silmir/paylaşmır). Sonda ölçü və MD5 yoxlanır."""
    if chunk % GRAN:
        raise TransferError("parça 256 KiB-ın misli olmalıdır")
    total = src.stat().st_size
    h = {**_headers(), "X-Upload-Content-Type": mime, "X-Upload-Content-Length": str(total), "Content-Type": "application/json; charset=UTF-8"}
    r = _retry(lambda: requests.post(f"{API}/upload/drive/v3/files", params={"uploadType": "resumable", "fields": "id,name,size,md5Checksum,webViewLink"},
                                     headers=h, data=json.dumps({"name": name or src.name, "parents": [parent_id]}), timeout=30))
    if r.status_code != 200 or "Location" not in r.headers:
        raise TransferError(f"sessiya açılmadı {r.status_code}")
    session = r.headers["Location"]
    sent = 0
    result: dict[str, Any] | None = None
    with src.open("rb") as f:
        stalls = 0
        while result is None:
            f.seek(sent)
            data = f.read(min(chunk, total - sent))
            end = sent + len(data) - 1
            try:
                pr = requests.put(session, data=data, headers={**_headers(), "Content-Length": str(len(data)),
                                                              "Content-Range": f"bytes {sent}-{end}/{total}"}, timeout=120)
            except (requests.ConnectionError, requests.Timeout):
                pr = None
            if pr is not None and pr.status_code in (200, 201):
                result = pr.json()
            elif pr is not None and pr.status_code == 308:
                rng = pr.headers.get("Range")
                sent = int(rng.split("-")[1]) + 1 if rng else 0
            else:                                          # kəsilmə/5xx: server neçə bayt aldığını soruş (davam)
                stalls += 1
                if stalls > 8:
                    raise TransferError("yükləmə davam etmir")
                time.sleep(0.2)
                q = _retry(lambda: requests.put(session, headers={**_headers(), "Content-Length": "0", "Content-Range": f"bytes */{total}"}, timeout=30))
                if q.status_code in (200, 201):
                    result = q.json()
                elif q.status_code == 308:
                    rng = q.headers.get("Range")
                    sent = int(rng.split("-")[1]) + 1 if rng else 0
                else:
                    raise TransferError(f"davam sorğusu {q.status_code}")
    if int(result.get("size", -1)) != total:
        raise TransferError(f"ölçü uyğun gəlmir: {result.get('size')} ≠ {total}")
    if result.get("md5Checksum") and result["md5Checksum"] != md5_of(src):
        raise TransferError("MD5 uyğun gəlmir")
    return {"id": result["id"], "name": result.get("name"), "size": total, "md5": result.get("md5Checksum"), "link": result.get("webViewLink", "")}


# --- Yol B: konnektor üçün parçalama ---
def split(src: Path, outdir: Path, part: int = PART) -> Path:
    """Faylı ≤`part` baytlıq parçalara bölür + manifest.json (ad, ölçü, sha256, ümumi sha256). Orijinala toxunulmur."""
    outdir.mkdir(parents=True, exist_ok=True)
    whole = hashlib.sha256()
    parts = []
    with src.open("rb") as f:
        i = 0
        while data := f.read(part):
            whole.update(data)
            p = outdir / f"{src.name}.part{i:03d}"
            p.write_bytes(data)
            parts.append({"name": p.name, "size": len(data), "sha256": hashlib.sha256(data).hexdigest()})
            i += 1
    man = {"source": src.name, "size": src.stat().st_size, "sha256": whole.hexdigest(), "parts": parts}
    mp = outdir / f"{src.name}.manifest.json"
    mp.write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    return mp


def join(manifest: Path, partsdir: Path, dest: Path) -> dict[str, Any]:
    """Parçaları yoxlayıb (ölçü + sha256) birləşdirir; uyğunsuzluqda heç nə yazmır."""
    man = json.loads(manifest.read_text(encoding="utf-8"))
    for p in man["parts"]:
        f = partsdir / p["name"]
        if not f.is_file() or f.stat().st_size != p["size"] or hashlib.sha256(f.read_bytes()).hexdigest() != p["sha256"]:
            raise TransferError(f"parça pozulub/yoxdur: {p['name']}")
    tmp = dest.with_suffix(dest.suffix + ".tmp")
    whole = hashlib.sha256()
    with tmp.open("wb") as out:
        for p in man["parts"]:
            data = (partsdir / p["name"]).read_bytes()
            whole.update(data)
            out.write(data)
    if whole.hexdigest() != man["sha256"] or tmp.stat().st_size != man["size"]:
        tmp.unlink()
        raise TransferError("birləşmiş fayl manifestə uyğun gəlmir")
    tmp.replace(dest)
    return {"path": str(dest), "size": man["size"], "sha256": man["sha256"]}
