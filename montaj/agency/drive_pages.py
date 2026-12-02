"""Drive axtarışının səhifələnmiş nəticələrini birləşdirmək (hər səhifə 100 fayla qədər; `nextPageToken` bitənə qədər).

Agent `search_files`-ı `pageToken` ilə təkrarlayır, hər səhifənin JSON-unu fayla yazır, bu modul onları birləşdirir.
`complete=True` yalnız SON səhifədə `nextPageToken` olmadıqda və ondan əvvəlkilərin hamısında olduqda — yarımçıq siyahı
tam kimi təqdim olunmur.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def merge_pages(paths: list[str | Path]) -> dict[str, Any]:
    files: dict[str, dict[str, Any]] = {}
    dups = 0
    tokens: list[bool] = []
    for p in paths:
        d = json.loads(Path(p).read_text(encoding="utf-8"))
        tokens.append(bool(d.get("nextPageToken")))
        for f in d.get("files") or []:
            if f["id"] in files:
                dups += 1
            files[f["id"]] = f
    complete = bool(tokens) and not tokens[-1] and all(tokens[:-1])
    return {"files": list(files.values()), "pages": len(tokens), "duplicates": dups, "complete": complete}
