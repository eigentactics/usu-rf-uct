#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""Audit A-1222: label mt_set_peer_rate_config's fixture cases that its only caller cannot pass.

esp_now_set_peer_rate_config (libespnow espnow.o) calls mt_set_peer_rate_config(peer, config) only
at +0x252, after: config != NULL and peer_addr != NULL (+0xd4/+0xd6), config->rate <= 42 (+0xe0),
config->phymode <= 6 (+0xe8), phymode 0 only with rate 41 or 42 (+0x160..+0x166), and peer = the
non-NULL result of malloc(36) (+0x198) that mt_get_peer filled (+0x1e6). A case breaking any of these
is labelled beyond domain in oracle/rv32/domain_overrides.json (by index and case digest, fail-closed).
Cases already labelled by another screen are left alone.

  uv run --script evidence/c3-snowball-08/audit-a1222/libespnow/label_rate_config.py [--check]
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
NAME = "mt_set_peer_rate_config"
TABLE = ROOT / "oracle/rv32" / T.DOMAIN_OVERRIDES


def word(memory, address):
    off = address - ARENA
    return int.from_bytes(bytes(memory[off:off + 4]), "little")


def reason(args, memory):
    peer, config = args[0], args[1]
    if config == 0:
        return "config NULL: the only caller (esp_now_set_peer_rate_config +0x252) passes a config it checked non-NULL at +0xd4 (A-1222)"
    if peer == 0:
        return "peer NULL: the only caller passes its malloc(36) result, checked non-NULL at +0x198 (A-1222)"
    mode, rate = word(memory, config), word(memory, config + 4)
    if rate > 42:
        return f"config rate {rate:#x} > 42: rejected by the only caller at +0xe0 (A-1222)"
    if mode > 6:
        return f"config phymode {mode:#x} > 6: rejected by the only caller at +0xe8 (A-1222)"
    if mode == 0 and rate not in (41, 42):
        return f"config phymode 0 with rate {rate}: the only caller admits phymode 0 only with rate 41 or 42 (+0x160..+0x166) (A-1222)"
    return None


def main():
    table = json.loads(TABLE.read_text())
    stream = list(T._cases_unlabelled(NAME, ARENA, NVS, IC, case))
    entries = {}
    for index, (args, memory) in enumerate(stream):
        if domain_label.reason_of(memory):
            continue
        why = reason(args, memory)
        if why:
            entries[str(index)] = {"sha256": T.case_digest(args, memory), "reason": why}
    if "--check" in sys.argv:
        ok = table.get(NAME) == entries
        print(NAME, "labels", len(entries), "match" if ok else "DIFFER")
        return 0 if ok else 1
    table[NAME] = entries
    TABLE.write_text(json.dumps(dict(sorted(table.items())), indent=1) + "\n")
    print(NAME, "labelled", len(entries), "cases:", ", ".join(entries))
    return 0


if __name__ == "__main__":
    sys.exit(main())
