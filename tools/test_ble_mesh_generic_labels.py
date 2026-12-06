# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Beyond-domain labels on verify_ble_mesh.py's generic cases (blemesh-dfrpr-02).

A body's case file may label generic cases with
`"generic_beyond_domain": {"<case index>": "<reason>"}` (domain_label.py's rule): the
cases still run and compare, but their branch outcomes do not count and they are never the
negative control. opcodes_aggregator_status labels generic cases 0, 2, 6, 12, 14, 16 and 18,
whose buf->data is pattern bytes. The receipt must list exactly those cases, the body must
still be accepted, and a C variant that differs only on a labelled case must still fail.

Needs uv, the RISC-V toolchain and the pinned SDK; skipped otherwise.
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from test_verify_ble_mesh_strict import AGG_LOG, HELPERS, ROOT, VERIFY, _toolchain

LABELLED = [0, 2, 6, 12, 14, 16, 18]


@unittest.skipUnless(_toolchain(), "needs uv, riscv32-esp-elf-gcc and the pinned ESP-IDF SDK")
class GenericLabels(unittest.TestCase):
    def verify(self, cand, compressed, work):
        receipt = Path(work) / f"r-{'lc' if compressed else 'std'}-{cand.parent.name}.json"
        out = subprocess.run(["uv", "run", "-q", "--script", str(VERIFY), *(["--compressed"] if compressed else []),
                              "--fn", "opcodes_aggregator_status", "--member", "agg_cli.c.o", "--cand", str(cand),
                              "--receipt", str(receipt)],
                             cwd=ROOT, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "C3_STRICT_LOGS": "1"},
                             capture_output=True, text=True, timeout=900)
        self.assertTrue(receipt.is_file(), out.stderr[-2000:])
        return json.loads(receipt.read_text())

    def test_labelled_cases_listed_and_compared(self):
        with tempfile.TemporaryDirectory(prefix="vbm-labels-") as work:
            ledger = HELPERS / "opcodes_aggregator_status.c"
            for compressed in (False, True):
                r = self.verify(ledger, compressed, work)
                self.assertEqual(r["outcome"], "accepted", r["diagnostic"])
                self.assertEqual(sorted(c["case"] for c in r["beyond_domain_cases"]), LABELLED)
                self.assertNotIn(r["negative_control_case"], LABELLED)
            # One byte more of the unmapped dump differs only on labelled cases (they are the
            # only ones that log buf->data unread); it must still fail in the standard build.
            d = Path(work) / "agg-len"
            d.mkdir()
            cand = d / "opcodes_aggregator_status.c"
            cand.write_text(ledger.read_text().replace(
                AGG_LOG, AGG_LOG.replace("bt_hex(buf->data, len)", "bt_hex(buf->data, (uint16_t)(len ? len + 1 : 0))")))
            r = self.verify(cand, False, work)
            self.assertEqual(r["outcome"], "behavior_failure", r["diagnostic"])


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
