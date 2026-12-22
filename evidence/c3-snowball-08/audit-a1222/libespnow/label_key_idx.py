#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""SUPERSEDED (2026-12-22): review 70's re-review approved CONSTRUCTION-mt_get_key_idx-0x3a-v2.md, so these
labels were removed from oracle/rv32/domain_overrides.json. `--check` now verifies that no label for the body
remains; running without --check refuses to write. The original purpose, kept for the record:

Audit A-1222 / review 70 item 4: label mt_get_key_idx.constprop.0's cases 1, 5, 9, 15, 16 and 17.

These are the only witnesses of arm 0x3a->0x3e (every one of the 25 key indices masked on interface 0
or 1): each answers 1 to every ieee80211_mt_key_is_mask call (audit A-1222 arms.json). Review 70 found
that CONSTRUCTION-mt_get_key_idx-0x3a.md cannot reach 25 masked indices (at most 23 adds with the
default encrypt limit 7), so no in-domain state is shown to produce this combination (12-19 consistency
rule). The cases are labelled beyond domain in oracle/rv32/domain_overrides.json, by index and case
digest (fail-closed), until a construction is approved (review 70 lists three candidates).

  uv run --script evidence/c3-snowball-08/audit-a1222/libespnow/label_key_idx.py [--check]
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "oracle/rv32"))
sys.path.insert(0, str(ROOT / "tools/leaf-campaign"))
from cases import case, IC, NVS  # noqa: E402
import domain_label  # noqa: E402
import targets as T  # noqa: E402

ARENA = 0x400000
NAME = "mt_get_key_idx.constprop.0"
INDICES = (1, 5, 9, 15, 16, 17)
REASON = ("every ieee80211_mt_key_is_mask answer 1 (all 25 key indices masked): no in-domain state is shown "
          "to produce it; the A-1222 construction was rejected (review 70 item 4: at most 23 adds with "
          "the default encrypt limit 7)")
TABLE = ROOT / "oracle/rv32" / T.DOMAIN_OVERRIDES


def main():
    table = json.loads(TABLE.read_text())
    if "--check" in sys.argv:
        ok = NAME not in table
        print(NAME, "labels", "absent (superseded by construction v2)" if ok else "PRESENT")
        return 0 if ok else 1
    raise SystemExit("superseded by CONSTRUCTION-mt_get_key_idx-0x3a-v2.md (review 70 re-review): not relabelling")


def _original_main():  # kept for the record; no longer called
    table = json.loads(TABLE.read_text())
    stream = list(T._cases_unlabelled(NAME, ARENA, NVS, IC, case))
    entries = {}
    for index in INDICES:
        args, memory = stream[index]
        if domain_label.reason_of(memory):
            raise SystemExit(f"case {index} is already labelled: {domain_label.reason_of(memory)}")
        entries[str(index)] = {"sha256": T.case_digest(args, memory), "reason": REASON}
    if "--check" in sys.argv:
        ok = table.get(NAME) == entries
        print(NAME, "labels", len(entries), "match" if ok else "DIFFER")
        return 0 if ok else 1
    table[NAME] = entries
    TABLE.write_text(json.dumps(dict(sorted(table.items())), indent=1) + "\n")
    print(NAME, "labelled", len(entries), "cases:", ", ".join(entries), "of", len(stream))
    return 0


if __name__ == "__main__":
    sys.exit(main())
