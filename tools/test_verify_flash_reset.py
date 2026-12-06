# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""verify_btdm_flash.py: every run starts from the same wide-memory state (verifier-audit-02/flash-reset).

- FlashMachine.run() zeroes the whole first wide region (ARENA..ARENA+0x60000) before it writes
  the case's arena, so nothing an earlier case stored there survives (checked with a recording
  cpu that stops the run at the arena write).
- Committed evidence: the held f_hci_le_set_per_adv_param_cmd_handler cases fail on main's
  verifier (altfill case 20, wide memory at 0x4079ee) and are accepted with the fix, both modes.
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import importlib.util
import json
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence/verifier-audit-02/flash-reset"


class _Stop(Exception):
    pass


class FlashReset(unittest.TestCase):
    def test_evidence(self):
        for mode in ("normal", "strict"):
            main = json.loads((EVIDENCE / f"main-{mode}.json").read_text())
            fixed = json.loads((EVIDENCE / f"fixed-{mode}.json").read_text())
            self.assertEqual(main["outcome"], "behavior_failure", mode)
            self.assertIn("0x4079ee", main["diagnostic"], mode)
            self.assertEqual(fixed["outcome"], "accepted", mode)

    def test_run_zeroes_wide_region_first(self):
        try:
            import unicorn  # noqa: F401
            import elftools  # noqa: F401
        except ImportError:
            self.skipTest("needs unicorn and pyelftools (uv run --with ...)")
        here = ROOT / "oracle/rv32"
        saved = list(sys.path)
        sys.path.insert(0, str(here))
        try:
            spec = importlib.util.spec_from_file_location("vbf_reset_test", here / "verify_btdm_flash.py")
            vbf = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(vbf)
        finally:
            sys.path[:] = saved
        sentinel = b"\xa5" * vbf.ARENA_BYTES
        writes = []

        class Cpu:
            def mem_write(self, address, data):
                if address == vbf.ARENA and bytes(data) == sentinel:
                    raise _Stop
                writes.append((address, len(data), bytes(data[:1])))

        m = vbf.FlashMachine.__new__(vbf.FlashMachine)
        m.cpu = Cpu()
        m.band_calls = []
        with self.assertRaises(_Stop):
            m.run((0, 0, 0, 0), sentinel, 0)
        self.assertEqual(writes[-1], (vbf.ARENA, vbf.WIDE_REGIONS[0][1], b"\x00"))
        self.assertEqual(vbf.WIDE_REGIONS[0][0], vbf.ARENA)


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
