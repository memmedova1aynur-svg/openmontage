"""python -m montaj.studio <komanda>: profiles | bootstrap | gate <müştəri> | pending | dept-selftest | score-demo"""

from __future__ import annotations

import json
import sys

from montaj.studio import pending, profile


def main(argv: list[str] | None = None) -> int:
    a = list(sys.argv[1:] if argv is None else argv)
    cmd = a[0] if a else "profiles"
    from montaj.agency import dna, services
    names = dna.known_names()
    if cmd == "bootstrap":
        d = services.load()["clients"]
        for n in names:
            profile.bootstrap(n, (d.get(n) or {}).get("client_id"))
        print(f"{len(names)} profil yazıldı/yeniləndi: {profile.root()}")
    elif cmd == "profiles":
        for n in names:
            c = profile.completeness(n)
            print(f"{n}: approved={len(c['approved'])} derived={len(c['derived'])} pending={len(c['pending'])}")
    elif cmd == "gate":
        print(json.dumps(profile.production_gate(a[1]), ensure_ascii=False))
    elif cmd == "pending":
        print(json.dumps(pending.all_pending(names), ensure_ascii=False, indent=1))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
