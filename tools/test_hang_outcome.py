# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""verify.py HANG_TARGETS: an opt-in hang outcome that must not change any other target.

The ruling (coordinator, 2026-12-18, COORDINATOR-NOTES.md):
- opt-in per body;
- a case that reaches an assert's self-jump stops there and records a hang as its terminal outcome;
- retail and the candidate must both reach it;
- the default run loop is unchanged.

- Hermetic: only libpp bodies opt in; hang_check stops only at the two self-jump encodings (c.j 0,
  jal x0,0); the shared run loop takes the hang exit only when a hook set hang_at.
- Tier 3: for targets that do not opt in, the receipt verify.py writes now is byte-identical (apart
  from the oracle_files hashes) to the one written by the oracle as it was just before HANG_TARGETS
  was added. Skips when other oracle files changed since (then the oracles differ for other
  reasons)."""
import ast
import json
import os
import shutil
import subprocess
import tempfile
import textwrap
import types
import unittest
from pathlib import Path

import test_read_seq as base_test

ROOT = Path(__file__).resolve().parent.parent
RV = ROOT / "oracle/rv32"
CHANGED = {"oracle/rv32/verify.py", "tools/leaf-campaign/verify.py", "oracle/rv32/case_families/wave31.py",
           # mt_deinit (libespnow, wave48), coordinator ruling 2026-12-18
           "oracle/rv32/case_families/wave48.py", "targets/esp32c3/baseline/main/rate_helpers/mt_deinit.c",
           "tools/test_hang_outcome.py",
           # FAULT_TARGETS (wapi_sm_rx_pkt, wave47), coordinator ruling 2026-12-18
           "oracle/rv32/case_families/wave47.py", "tools/test_fault_outcome.py"}
# Families whose bodies may be listed in HANG_TARGETS: libpp's, plus wave48 for mt_deinit and
# mt_add_peer (libespnow).
HANG_FAMILIES = set(base_test.LIBPP_FAMILIES) | {"wave48"}


def hang_targets():
    tree = ast.parse((RV / "verify.py").read_text())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "HANG_TARGETS" for t in node.targets):
            call = node.value
            return set(ast.literal_eval(call.args[0])) if call.args else set()
    raise AssertionError("verify.py defines no HANG_TARGETS")


def hang_check_source():
    tree = ast.parse((RV / "verify.py").read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "hang_check":
            return ast.get_source_segment((RV / "verify.py").read_text(), node)
    raise AssertionError("verify.py defines no hang_check")


class FakeCpu:
    def __init__(self, code):
        self.code, self.stopped = code, False

    def mem_read(self, address, size):
        return self.code[address:address + size]

    def emu_stop(self):
        self.stopped = True


class OptIn(unittest.TestCase):
    def test_only_allowed_families_opt_in(self):
        targets = hang_targets()
        self.assertTrue(targets)
        for name in targets:
            self.assertIn(base_test.catalog_family(name), HANG_FAMILIES, name)
        # the non-libpp bodies listed are the ruled ones
        self.assertEqual({n for n in targets if base_test.catalog_family(n) not in base_test.LIBPP_FAMILIES}, {"mt_deinit", "mt_add_peer"})

    def test_hang_check_matches_only_self_jumps(self):
        namespace = {}
        exec(compile(textwrap.dedent(hang_check_source()), "hang_check", "exec"), namespace)
        machine = types.SimpleNamespace()
        cases = (
            (bytes.fromhex("01a0"), 2, True),          # c.j 0
            (bytes.fromhex("6f000000"), 4, True),      # jal x0,0
            (bytes.fromhex("01a2"), 2, False),         # c.j +8
            (bytes.fromhex("6f008000"), 4, False),     # jal x0,+8
            (bytes.fromhex("ef000000"), 4, False),     # jal ra,0 (a call, not a hang)
            (bytes.fromhex("8280"), 2, False),         # ret
        )
        for code, size, hang in cases:
            with self.subTest(code=code.hex()):
                machine.hang_at, cpu = None, FakeCpu(code)
                namespace["hang_check"](machine, cpu, 0, size, None)
                self.assertEqual(machine.hang_at is not None, hang)
                self.assertEqual(cpu.stopped, hang)

    def test_run_loop_gates_the_hang_exit_on_hang_at(self):
        text = (ROOT / "tools/leaf-campaign/verify.py").read_text()
        self.assertIn('if getattr(self, "hang_at", None) is not None:', text)
        self.assertNotIn("hang_at =", text)  # the shared loop never sets it; only the rv32 hook does


@unittest.skipUnless(shutil.which("uv") and os.environ.get("IDF_PATH")
                     and (ROOT / "oracle/rv32/calleeargs_live.json").is_file(),
                     "needs uv, ESP-IDF v6.1.1 (IDF_PATH) and the generated oracle tables (tier 3)")
class OtherTargetsUnchanged(base_test.OtherTargetsUnchanged):
    BODIES = ("sms4_crypt", "hal_mac_set_addr", "ppTxPkt", "pm_coex_update_wifi_time_slice_state",
              "rw_le_v9_testmode_tx_init")

    def setUp(self):
        log = base_test.git("log", "--format=%H", "-S", "HANG_TARGETS", "--", "oracle/rv32/verify.py")
        commits = log.stdout.split()
        if log.returncode or not commits:
            self.skipTest("HANG_TARGETS is not committed yet (run after committing)")
        self.base = commits[-1] + "^"
        diff = base_test.git("diff", "--name-only", self.base, "--", *base_test.ORACLE_PATHS)
        if diff.returncode:
            self.skipTest(f"git diff failed: {diff.stderr.strip()}")
        other = set(diff.stdout.split()) - CHANGED
        if other:
            self.skipTest(f"oracle files changed since the hang change: {sorted(other)[:5]}")

    def test_receipts_match_the_oracle_before_read_seq(self):
        self.skipTest("inherited read_seq comparison; see test_receipts_match_the_oracle_before_hang")

    def test_receipts_match_the_oracle_before_hang(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = self.old_oracle(Path(tmp) / "old")
            for body in self.BODIES:
                with self.subTest(body=body):
                    self.assertEqual(self.receipt(ROOT, body, Path(tmp) / f"{body}.new.json"),
                                     self.receipt(old, body, Path(tmp) / f"{body}.old.json"))


if __name__ == "__main__":
    unittest.main()
