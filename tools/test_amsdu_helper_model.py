# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""wave27_callbacks.amsdu_helper_model agrees with the retail A-MSDU helpers (review 54).

Grading cannot catch an error in the model: retail and candidate both see the model's value.
oracle/rv32/amsdu_model_replay.py links the retail helpers and the real ieee80211_classify
from the pinned libnet80211.a and compares them with the model over a state grid. Here it
must report no mismatch under the posited node (evidence/c3-snowball-08/libnet80211/
strength-out/AMSDU-CASES.md), and it must report mismatches when the node premise is broken
(flag 0x800 set, or the BE ACM byte set). Those runs are positive controls showing that the
replay can see a difference. Tier 2: needs ESP-IDF (IDF_PATH and the riscv32-esp-elf tools) and uv.
"""
import json
import subprocess
import unittest
from pathlib import Path

import _needs

_needs.guard_module(__name__)

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "oracle/rv32/amsdu_model_replay.py"


def replay(*args):
    proc = subprocess.run(["uv", "run", "-q", "--script", str(SCRIPT), *args], cwd=REPO,
                          capture_output=True, text=True)
    if proc.returncode not in (0, 1):
        raise AssertionError(f"replay failed ({proc.returncode}): {proc.stdout[-400:]} {proc.stderr[-400:]}")
    return json.loads(proc.stdout.strip().splitlines()[-1])


class AmsduHelperModel(unittest.TestCase):
    def test_model_matches_retail_helpers(self):
        out = replay()
        self.assertGreater(out["compared"], 150, out)
        self.assertEqual(out["mismatches"], [], out)

    def test_broken_premise_is_seen(self):
        self.assertTrue(replay("--node-flags", "0x80802")["mismatches"])
        self.assertTrue(replay("--acm", "1")["mismatches"])


_needs.apply(globals())
