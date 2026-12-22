# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Audit A-1222-full controls for two libmesh screen rules (targets._w5x_stub_domain;
evidence/c3-snowball-08/audit-a1222-full/libmesh/):

- s_history_root_backoff (w5x_global_overrides.json, 0..10): the writer census leaves it unconstrained
  (non_constant), so the fixture's 0xe8 was admitted; the rule labels it, twins it at 1 (review 74 C5), and admits 0..10.
- mesh_nwk_process_ie_change's MIE_CHANGE payload (w5x_msg_fields.json): a change mask no sender posts
  (0, the fill pattern, mixed sender groups) and a byte 19 other than 0/1 are labelled, without twins; each
  sender's masks are admitted.
Needs Unicorn (the wave51 callback module imports it); without it, UnderUv reruns the tests with uv."""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import os
from pathlib import Path
import shutil
import subprocess
import unittest

import test_w5x_stub_domain as base

setUpModule = base.setUpModule
tearDownModule = base.tearDownModule

SENDER_MASKS = (1, 2, 3, 8, 9, 10, 11, 4, 16, 20, 32, 36, 48, 52, 64)


@unittest.skipUnless(base.HAVE_UNICORN, "needs unicorn (UnderUv reruns with it)")
class MeshA1222Full(unittest.TestCase):
    case = base.A1222Screens.case

    def test_census_leaves_backoff_open(self):
        fields = {o["name"]: o["fields"] for o in base.GLOBALS["objects"].values()}
        self.assertNotIn("values", fields["s_history_root_backoff"]["0:1"])

    def test_backoff_labelled_and_clamped(self):
        body = "mesh_nwk_process_nvs_settings"
        _, out, twins = self.case(body, [("s_history_root_backoff", 0, 1, 0xe8)])
        self.assertIn("retry counter", base.candidate_reason(out, body) or "")
        self.assertEqual(len(twins), 1)
        at = base.MODULES["wave51"].LAYOUT["s_history_root_backoff"][1]
        self.assertEqual(twins[0][1][at], 1)   # review 74 C5: twins take a value one increment reaches
        self.assertIsNone(base.candidate_reason(twins[0][1], body))
        for v in (0, 10):
            _, out, twins = self.case(body, [("s_history_root_backoff", 0, 1, v)])
            self.assertIsNone(base.candidate_reason(out, body), v)
            self.assertEqual(twins, [])

    def test_ie_change_mask_and_flag(self):
        body = "mesh_nwk_process_ie_change"
        msg = 0x2800
        arena = min(base.MODULES["wave51"].RET_MAP.values())
        args = [arena + 0x2800, arena + 0x2980, arena + 0x2A00]  # the caller passes three stack addresses
        for mask in (0, 0xFFFFFFFF, 0x245448C8, 0x64, 0x0F, 0x24 | 0x01, 0x40 | 0x08):
            _, out, twins = self.case(body, [(msg, 0, 4, mask), ("g_mesh_self_organized", 0, 1, 1)], args=args)
            self.assertIn("MIE_CHANGE change mask", base.candidate_reason(out, body) or "", hex(mask))
            self.assertEqual(twins, [])
        for mask in SENDER_MASKS:
            _, out, _ = self.case(body, [(msg, 0, 4, mask), ("g_mesh_self_organized", 0, 1, 1)], args=args)
            self.assertIsNone(base.candidate_reason(out, body), hex(mask))
        _, out, twins = self.case(body, [(msg, 0, 4, 4), (msg, 19, 1, 0xFF), ("g_mesh_self_organized", 0, 1, 1)], args=args)
        self.assertIn("byte 19", base.candidate_reason(out, body) or "")
        self.assertEqual(twins, [])


@unittest.skipIf(base.HAVE_UNICORN, "ran in this process")
class UnderUv(unittest.TestCase):
    def test_with_pinned_unicorn(self):
        uv = shutil.which("uv")
        if not uv:
            self.skipTest("needs uv (pinned unicorn) or unicorn importable")
        here = Path(__file__).resolve().parent
        p = subprocess.run([uv, "run", "-q", "--no-project", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4",
                            "python", "-B", "-m", "unittest", "-v", "test_w5x_a1222full_mc.MeshA1222Full"],
                           cwd=here, capture_output=True, text=True, timeout=900,
                           env=dict(os.environ, PYTHONPATH=os.pathsep.join(filter(None, [str(here), os.environ.get("PYTHONPATH")]))))
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        names = [n for n in dir(MeshA1222Full) if n.startswith("test_")]
        for n in names:
            line = next((l for l in p.stderr.splitlines() if l.startswith(n + " ")), "")
            self.assertTrue(line.endswith(" ok"), (n, line))


if __name__ == "__main__":
    unittest.main()
