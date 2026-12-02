"""Google OAuth — uzunmüddətli, avtomatik yenilənən giriş (istifadəçi 2026-12-02: «hər montaj üçün əl ilə yeni token istəmirəm»).

Model: istifadəçi BİR DƏFƏ öz Google hesabı ilə (rəsmi Google icazə səhifəsində) `drive.readonly` təsdiqləyir; nəticədə uzunmüddətli REFRESH token alır.
Üç dəyər YALNIZ mühit parametrlərində saxlanır (Cloud mühiti → Edit → Network secrets/Environment variables): GDRIVE_CLIENT_ID, GDRIVE_CLIENT_SECRET,
GDRIVE_REFRESH_TOKEN. Kod bunlarla ~1 saatlıq access token alır, YADDAŞDA saxlayır (diskə yazmır), bitməzdən əvvəl özü yeniləyir.
Heç bir dəyər loqa/istisna mətninə/Git-ə düşmür. Token ləğv olunubsa (`invalid_grant`) aydın xəbərdarlıq verir — yalnız onda yenidən təsdiq lazımdır.
Ən az səlahiyyət: yalnız `drive.readonly` (+ istəyə görə `drive.file`) qəbul edilir; daha geniş scope (tam `drive`) rədd olunur.
"""

from __future__ import annotations

import os
import time
from typing import Any, ClassVar

import requests

TOKEN_URL_DEFAULT = "https://oauth2.googleapis.com/token"
ALLOWED_SCOPES = {"https://www.googleapis.com/auth/drive.readonly", "https://www.googleapis.com/auth/drive.file", "openid",
                  "https://www.googleapis.com/auth/userinfo.email", "https://www.googleapis.com/auth/userinfo.profile"}
SKEW = 120   # saniyə: bitməyə qalmış yenilə


class AuthError(RuntimeError):
    pass


class TokenManager:
    _cache: ClassVar[dict[str, Any]] = {}      # yalnız yaddaş (proses daxili); diskə yazılmır

    def __init__(self, env: dict[str, str] | None = None, now=time.time):
        self.env = env if env is not None else os.environ
        self.now = now

    @property
    def token_url(self) -> str:
        return self.env.get("GDRIVE_TOKEN_URL", TOKEN_URL_DEFAULT)

    def configured(self) -> bool:
        return all(self.env.get(k) for k in ("GDRIVE_CLIENT_ID", "GDRIVE_CLIENT_SECRET", "GDRIVE_REFRESH_TOKEN"))

    def _key(self) -> str:
        return f"{self.token_url}|{self.env.get('GDRIVE_CLIENT_ID')}"

    def refresh(self) -> dict[str, Any]:
        if not self.configured():
            raise AuthError("OAuth parametrləri yoxdur (GDRIVE_CLIENT_ID / GDRIVE_CLIENT_SECRET / GDRIVE_REFRESH_TOKEN). Quraşdırma: montaj/agency/OAUTH_QURULUM.md")
        try:
            r = requests.post(self.token_url, data={"client_id": self.env["GDRIVE_CLIENT_ID"], "client_secret": self.env["GDRIVE_CLIENT_SECRET"],
                                                    "refresh_token": self.env["GDRIVE_REFRESH_TOKEN"], "grant_type": "refresh_token"}, timeout=30)
        except requests.RequestException as e:
            raise AuthError(f"token serverinə qoşulmaq olmadı ({type(e).__name__})") from None   # sirr mətnə düşməsin
        body: dict[str, Any] = {}
        try:
            body = r.json()
        except ValueError:
            pass
        if r.status_code != 200:
            err = str(body.get("error", r.status_code))
            if err == "invalid_grant":
                raise AuthError("İcazə ləğv olunub və ya müddəti bitib (invalid_grant): Google icazəsini yenidən təsdiqləyin (OAUTH_QURULUM.md §D).")
            if err in ("invalid_client", "unauthorized_client"):
                raise AuthError("OAuth client ID/secret yanlışdır (invalid_client): mühit parametrlərini yoxlayın.")
            raise AuthError(f"token yenilənmədi: {err}")
        granted = set(str(body.get("scope", "")).split())
        extra = granted - ALLOWED_SCOPES
        if extra:
            raise AuthError(f"Artıq geniş səlahiyyət verilib ({', '.join(sorted(extra))}); yalnız drive.readonly (+drive.file) qəbul edilir.")
        entry = {"access_token": body["access_token"], "expires_at": self.now() + int(body.get("expires_in", 3600)), "scopes": sorted(granted)}
        TokenManager._cache[self._key()] = entry
        return {"expires_in": int(body.get("expires_in", 3600)), "scopes": entry["scopes"]}

    def access_token(self) -> str:
        c = TokenManager._cache.get(self._key())
        if not c or c["expires_at"] - self.now() < SKEW:
            self.refresh()
            c = TokenManager._cache[self._key()]
        return c["access_token"]

    def invalidate(self) -> None:
        TokenManager._cache.pop(self._key(), None)

    def __repr__(self) -> str:
        return f"<TokenManager configured={self.configured()}>"
