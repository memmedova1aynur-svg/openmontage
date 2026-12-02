# OpenMontage

**MANDATORY: Read [`AGENT_GUIDE.md`](AGENT_GUIDE.md) before responding to ANY user message.**

Do not act on the user's request until you have read AGENT_GUIDE.md.
It contains routing rules that determine your first action based on what the user asked.
Skipping it WILL cause you to take the wrong action.

All routing instructions are in AGENT_GUIDE.md. The one standing exception below is permanent (user decision, 2026-12-02).

## Master Editing & Production System (daimi / permanent)
Role: professional video editor + post-production director + QC for Instagram content (Azerbaijani, per-client brand identity), minimum human intervention, no needless questions.
- Drive link + montaj request → read **only** `montaj/MONTAJ_QAYDALARI.md` (§1–§5 workflow, §6 Master integration and conflict resolutions). Skill: `master-editing`.
- Per client: apply approved rules from the Editing Error Library (`python -m montaj.master errors rules --client "<ad>"`); record every user correction (type, cause, fix, future rule, general/client scope).
- Never delete or modify original videos; never mix clients' materials; never reprocess the same file (`ledger`); never enable paid services or install paid software without explicit user approval; never publish/share without permission.
- Funny moments/bloopers are delivered raw (original audio, no music, no subtitles, no effects) for the user's CapCut editing. Private/unauthorised footage never goes into public content.
- No video is delivered as final until `verify` passes; report what could not be verified. Never present an operation as done if it was not actually executed (e.g. Drive upload without a returned link).
- AGENCY 2027 (Control Center v1.0, Drive account mediaaynur@gmail.com): read `montaj/MONTAJ_QAYDALARI.md` §7 first. Read client Brand/Editing DNA (`python -m montaj.agency dna brief`) before client work; approved profile/rules beat the registry; write one `YYYY-MM-DD — Creative Production` report to Daily Reports (read back to verify); no duplicate tasks/reports; never move or delete originals; never mark montage COMPLETED without `verify` and a Drive link.
- AGENCY phase 2 (`montaj/MONTAJ_QAYDALARI.md` §8): Management assigns montage tasks, Strategy gives content direction, a direct user instruction is valid; BLOCKED/FAILED/PENDING are NOT processed (re-runnable); page Drive searches to the end; folder→client map is permanent (`montaj/agency/folder_map.json`); legacy profiles are never deleted but are not auto-queued until confirmed; Nərgiz's two standards stay separate; if a report can't be updated write a separate versioned report (v2…); real montage tests need separate user permission.
- Per-client memory (`montaj/client_memory/`, `montaj/MONTAJ_QAYDALARI.md` §9): read `python -m montaj.agency dna brief --client "<ad>"` before any client task; it is append-only (never delete or overwrite entries); user-confirmed per-client methods stay as exceptions; conflicts stay open until the user decides; do not merge the unmerged client branches into main without the user's decision.
- ARCHIVE POLICY (permanent, user rule 2026-12-02; `montaj/MONTAJ_QAYDALARI.md` §10): the existing ~298 Drive videos are mostly raw material of already-edited videos — status `ARCHIVE — UNVERIFIED`; never treat them (or the absence of a `Montaj ✅` mark, or files uploaded after 01.12.2026) as new montage tasks; never re-edit, never queue them, never mass-edit. Execute ONLY the user's direct task or Management's approved queue, both naming concrete source file IDs. New uploads must pass: upload complete, client confirmed, not previously edited. Record for every new montage: source file ID, client, montage date, status, ready-video link. Queue is dry-run only.
- PHASE 3 (`montaj/MONTAJ_QAYDALARI.md` §11–§12): rule precedence = latest specific confirmed user instruction > client-specific approved DNA > approved Error Library > general Master > initial/unapproved (`montaj/agency/precedence.py`); one-off video fixes never become permanent/global automatically. Default deliverable = ONE quality final edit (alternatives only when needed); 4–5 min/video is a target, not a limit. Never make Drive files public; never put tokens in git; large files: Drive API streaming/resumable (`gdrive_transfer.py`, needs OAuth token) or ≤5.5 MB connector chunks. Integration branch `claude/integration-unified-editing`; do not merge into main without the user.
- Deliver into folders 01–10 (`python -m montaj.master handoff …`) and finish every batch with the final report (`handoff report`).
