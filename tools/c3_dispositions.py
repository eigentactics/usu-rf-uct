#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Terminal C3 body dispositions, read from the published evidence dispositions files.

Each snowball round records dispositions (no-c3-caller, disabled-by-esp-idf, rig-gap, ...) in an
`evidence/**/dispositions*.json` file; later files supersede earlier ones for the same body
(`dispositions-supersede-NN.json`, the snowball-08 per-archive files). The terminal disposition of
a body is its last record, with the files taken in (date, path) order. A body listed in a file's
`withdrawn` table loses that file's earlier disposition.

Used by tools/test_readme_figures.py: under the coordinator's revised A-1222-full N ruling
(2026-12-22, extended the same day to disabled-by-esp-idf), bodies whose terminal disposition
puts them outside the default domain (no-c3-caller or disabled-by-esp-idf) keep their graded
evidence_strength, but the README's C3 strength columns count only bodies with an in-domain
caller and give the others their own column.

    python3 -B tools/c3_dispositions.py [DISPOSITION]   (per-archive counts of ledger entries)
"""
import collections
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NO_CALLER = "no-c3-caller"
NOT_DEFAULT = (NO_CALLER, "disabled-by-esp-idf")  # no caller in a default-configuration build
# Dead code (owner, 2026-12-23): no ESP-IDF build of a C3 app can call the body at all, so it is never
# made `whole`. superseded-by-esp-idf bodies are never linked (ESP-IDF's strong definition wins).
DEAD = (NO_CALLER, "superseded-by-esp-idf")


def _records(data):
    """(name, record) pairs of one dispositions file, whatever its schema generation."""
    bodies = data.get("bodies")
    if not isinstance(bodies, dict):
        # libpp snowball-08: the body table is under "dispositions", each row carrying "now"
        cand = data.get("dispositions")
        if isinstance(cand, dict) and cand and all(isinstance(v, dict) for v in cand.values()):
            bodies = cand
        else:
            raise ValueError("no body table")
    for name, rec in bodies.items():
        if not isinstance(rec, dict):
            raise ValueError(f"{name}: record is not an object")
        disp = rec.get("disposition", rec.get("now"))
        if not isinstance(disp, str) or not disp:
            raise ValueError(f"{name}: no disposition")
        # "no-c3-caller (snowball-05 disposition restored; ...)" -> "no-c3-caller"
        yield name, re.split(r"[\s(]", disp.strip(), maxsplit=1)[0], rec.get("member")


def load(root=ROOT):
    """{(archive file name, body name): [(disposition, member, file)]} in supersession order."""
    files = []
    for path in sorted((root / "evidence").glob("**/dispositions*.json")):
        data = json.loads(path.read_text())
        if not isinstance(data, dict) or not str(data.get("archive", "")).endswith(".a"):
            raise ValueError(f"{path}: not a dispositions file (no archive)")
        files.append((str(data.get("date", "")), str(path.relative_to(root)), data))
    out = collections.defaultdict(list)
    for _, rel, data in sorted(files, key=lambda f: (f[0], f[1])):
        archive = Path(data["archive"]).name
        try:
            for name, disp, member in _records(data):
                out[(archive, name)].append((disp, member, rel))
        except ValueError as e:
            raise ValueError(f"{rel}: {e}") from None
        for name in (data.get("withdrawn") or {}):
            out[(archive, name)].append(("withdrawn", None, rel))
    return out


def terminal(key, entry, table):
    """The terminal disposition of a ledger entry, or None."""
    name, _, member = key.partition("@")
    recs = table.get((Path(entry.get("archive", "libnet80211.a")).name, name), [])
    if member:
        recs = [r for r in recs if r[1] in (None, member) or (r[1] or "").startswith(member)]
    return recs[-1][0] if recs else None


def no_caller_keys(ledger, table=None, dispositions=(NO_CALLER,)):
    table = load() if table is None else table
    return {k for k, e in ledger["entries"].items() if terminal(k, e, table) in dispositions}


def dead_keys(ledger, table=None):
    """Entries whose terminal disposition is no-c3-caller or superseded-by-esp-idf (dead code)."""
    return no_caller_keys(ledger, table, DEAD)


def not_default_keys(ledger, table=None):
    """Entries whose terminal disposition is no-c3-caller or disabled-by-esp-idf."""
    return no_caller_keys(ledger, table, NOT_DEFAULT)


def main(argv):
    want = argv[1] if len(argv) > 1 else NO_CALLER
    ledger = json.loads((ROOT / "ledger/esp32c3.json").read_text())
    table = load()
    counts = collections.defaultdict(collections.Counter)
    for k, e in ledger["entries"].items():
        if terminal(k, e, table) == want:
            counts[Path(e.get("archive", "libnet80211.a")).name[:-2]][str(e.get("evidence_strength"))] += 1
    for archive, c in sorted(counts.items()):
        print(f"{archive}: {sum(c.values())} ({', '.join(f'{s} {n}' for s, n in sorted(c.items()))})")
    print(f"total {want}: {sum(sum(c.values()) for c in counts.values())}")


if __name__ == "__main__":
    main(sys.argv)
