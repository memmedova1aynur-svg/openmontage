"""İkinci, MÜSTƏQİL ASR: Meta MMS-1b-all (CTC, azj-script_latin). Whisper ilə fərqli yazılan sözlər = yoxlanmalı söz.

CTC modeli “düzəltmir”, eşitdiyini hərflə yazır; Whisper isə dil modeli ilə normallaşdırır. Fərq adətən
(a) ASR səhvinə (vaxid/vahid), (b) danışanın özünün səhv dediyi sözə işarədir.
"""

from __future__ import annotations

import difflib
from pathlib import Path
from typing import Any

import numpy as np

MODEL = "facebook/mms-1b-all"
LANG = "azj-script_latin"
_m = None


def _get():
    global _m
    if _m is None:
        from transformers import AutoProcessor, Wav2Vec2ForCTC

        proc = AutoProcessor.from_pretrained(MODEL, target_lang=LANG)
        model = Wav2Vec2ForCTC.from_pretrained(MODEL, target_lang=LANG, ignore_mismatched_sizes=True).eval()
        _m = (proc, model)
    return _m


def transcribe(audio16k: np.ndarray, chunk_s: float = 20.0) -> list[dict[str, Any]]:
    """Söz + təxmini vaxt (CTC kadr sərhədi). Qaytarır: [{'w','s','e'}]"""
    import torch

    proc, model = _get()
    words: list[dict[str, Any]] = []
    n = int(chunk_s * 16000)
    for off in range(0, len(audio16k), n):
        seg = audio16k[off: off + n]
        if len(seg) < 3200:
            continue
        inp = proc(seg, sampling_rate=16000, return_tensors="pt")
        with torch.no_grad():
            logits = model(**inp).logits[0]
        ids = logits.argmax(-1).tolist()
        fr = len(seg) / 16000 / len(ids)
        blank = proc.tokenizer.pad_token_id
        vocab = {v: k for k, v in proc.tokenizer.get_vocab().items()}
        cur, st, prev = "", None, None
        for i, t in enumerate(ids + [blank]):
            if t != prev:
                ch = vocab.get(t, "") if t != blank else ""
                if ch == "|" or t == blank and cur and prev is not None and False:
                    pass
                if ch == "|" or t == blank and prev == blank:
                    pass
                if ch == "|":
                    if cur:
                        words.append({"w": cur, "s": off / 16000 + st * fr, "e": off / 16000 + i * fr})
                        cur, st = "", None
                elif ch:
                    if st is None:
                        st = i
                    cur += ch
            prev = t
        if cur:
            words.append({"w": cur, "s": off / 16000 + st * fr, "e": off / 16000 + len(ids) * fr})
    return words


def norm(w: str) -> str:
    return "".join(c for c in w.lower() if c.isalpha())


def compare(whisper_words: list[dict[str, Any]], mms_words: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Söz ardıcıllığı hizalaması (vaxt yox — CTC vaxtları qaba). Fərqli yazılan sözlər: Whisper vs MMS."""
    wa = [norm(w["w"]) for w in whisper_words]
    mb = [norm(m["w"]) for m in mms_words]
    keep_a = [i for i, x in enumerate(wa) if x]
    keep_b = [i for i, x in enumerate(mb) if x]
    A_ = [wa[i] for i in keep_a]
    B_ = [mb[i] for i in keep_b]
    sm = difflib.SequenceMatcher(None, A_, B_, autojunk=False)
    out = []
    for tag, i0, i1, j0, j1 in sm.get_opcodes():
        if tag == "equal":
            continue
        ws = [whisper_words[keep_a[i]] for i in range(i0, i1)]
        ms = [mms_words[keep_b[j]] for j in range(j0, j1)]
        wt, mt = " ".join(x["w"] for x in ws), " ".join(x["w"] for x in ms)
        sim = difflib.SequenceMatcher(None, "".join(A_[i0:i1]), "".join(B_[j0:j1])).ratio()
        out.append({"t": round(ws[0]["s"], 2) if ws else None, "whisper": wt, "mms": mt, "similar": round(sim, 2)})
    return out
