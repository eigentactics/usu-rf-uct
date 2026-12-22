# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""verify.py FAULT_TARGETS: an opt-in fault outcome that must not change any other target.

The ruling (coordinator, 2026-12-18): opt-in per body. A load or store whose data address is in the
NULL region (below FAULT_REGION) ends the run with a ("fault", kind, data address) marker. The kind
comes from the Unicorn hook type (read / write), never from the instruction. Fetch faults are not
admitted. Any other unmapped access still raises.

- Hermetic: only the approved bodies opt in (APPROVED: wapi_sm_rx_pkt in wave47; sc_init_sniffer_glob,
  TOUCH_Init_guide_glob, KISS_Find_channel_end, _trans and _direct, sc_channel_timer_cb_local and
  sc_recv_callback_broadcast (the stop-only log-hook path, 2026-12-19) in wave49); fault_check, on a real Unicorn RV32 CPU, records
  load and store faults in the NULL region with their data address, records nothing for an unmapped
  access above it (which still raises), and never fires for a low page a fixture maps; no fetch hook
  is registered; the shared run loop returns the marker only when fault_at is set.
- Tier 3: for targets that do not opt in, receipts are byte-identical to the oracle before
  FAULT_TARGETS (same harness as test_hang_outcome)."""
import ast
import importlib.util
import os
import shutil
import tempfile
import textwrap
import types
import unittest
from pathlib import Path

import test_read_seq as base_test

ROOT = Path(__file__).resolve().parent.parent
RV = ROOT / "oracle/rv32"
CHANGED = {"oracle/rv32/verify.py", "tools/leaf-campaign/verify.py", "oracle/rv32/case_families/wave47.py",
           "tools/test_fault_outcome.py", "tools/test_hang_outcome.py"}
FAULT_FAMILIES = {"wave47", "wave48", "wave49"}
# Opted-in bodies, each by a coordinator ruling: wapi_sm_rx_pkt (2026-12-18); sc_init_sniffer_glob and
# TOUCH_Init_guide_glob (libsmartconfig allocation failure, 2026-12-18; review 27 cases).
APPROVED = {"wapi_sm_rx_pkt", "sc_init_sniffer_glob", "TOUCH_Init_guide_glob",
            "KISS_Find_channel_end", "KISS_Find_channel_trans", "KISS_Find_channel_direct",
            "sc_channel_timer_cb_local", "sc_recv_callback_broadcast",
            # libespnow pre-init entry (audit A-1222; coordinator ruling 2026-12-22 on [P-abort] with a
            # hardware citation: evidence/c3-snowball-08/audit-a1222/libespnow/PROOF-P-abort-pmp-null.md)
            "esp_now_add_peer", "esp_now_unregister_send_cb"}


def fault_targets():
    tree = ast.parse((RV / "verify.py").read_text())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "FAULT_TARGETS" for t in node.targets):
            call = node.value
            return set(ast.literal_eval(call.args[0])) if call.args else set()
    raise AssertionError("verify.py defines no FAULT_TARGETS")


def fault_region():
    tree = ast.parse((RV / "verify.py").read_text())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "FAULT_REGION" for t in node.targets):
            return ast.literal_eval(node.value)
    raise AssertionError("verify.py defines no FAULT_REGION")


def fault_check_source():
    text = (RV / "verify.py").read_text()
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.FunctionDef) and node.name == "fault_check":
            return ast.get_source_segment(text, node)
    raise AssertionError("verify.py defines no fault_check")


def rv32_word(op):
    return op.to_bytes(4, "little")


LW_A1_4_A0 = rv32_word((4 << 20) | (10 << 15) | (2 << 12) | (11 << 7) | 0x03)    # lw a1, 4(a0)
SW_A1_8_A0 = rv32_word((11 << 20) | (10 << 15) | (2 << 12) | (8 << 7) | 0x23)    # sw a1, 8(a0)
CODE = 0x100000


class OptIn(unittest.TestCase):
    def test_only_approved_bodies_opt_in(self):
        self.assertEqual(fault_targets(), APPROVED)
        for name in fault_targets():
            self.assertIn(base_test.catalog_family(name), FAULT_FAMILIES, name)

    def test_no_fetch_hook(self):
        text = (RV / "verify.py").read_text()
        self.assertIn("UC_HOOK_MEM_READ_UNMAPPED", text)
        self.assertNotIn("UC_HOOK_MEM_FETCH", text)


@unittest.skipUnless(importlib.util.find_spec("unicorn"), "needs unicorn")
class FaultCheck(unittest.TestCase):
    def run_one(self, insn, a0, low_page=False):
        import unicorn
        from unicorn import riscv_const as rv
        namespace = {"FAULT_REGION": fault_region(),
                     "shared": types.SimpleNamespace(uc=unicorn, rv=rv)}
        exec(compile(textwrap.dedent(fault_check_source()), "fault_check", "exec"), namespace)
        cpu = unicorn.Uc(unicorn.UC_ARCH_RISCV, unicorn.UC_MODE_RISCV32)
        cpu.mem_map(CODE, 0x1000)
        cpu.mem_write(CODE, insn)
        if low_page:
            cpu.mem_map(0, 0x1000)
        machine = types.SimpleNamespace(fault_at=None)
        cpu.hook_add(unicorn.UC_HOOK_MEM_READ_UNMAPPED | unicorn.UC_HOOK_MEM_WRITE_UNMAPPED
                     | unicorn.UC_HOOK_MEM_READ_PROT | unicorn.UC_HOOK_MEM_WRITE_PROT,
                     lambda *a: namespace["fault_check"](machine, *a))
        cpu.reg_write(rv.UC_RISCV_REG_A0, a0)
        raised = False
        try:
            cpu.emu_start(CODE, CODE + 4, count=1)
        except unicorn.UcError:
            raised = True
        return machine.fault_at, raised

    def test_load_in_null_region(self):
        fault, raised = self.run_one(LW_A1_4_A0, 0)
        self.assertTrue(raised)
        self.assertEqual(fault[:2], ("load", 4))
        self.assertEqual(fault[2], CODE)

    def test_store_in_null_region(self):
        fault, raised = self.run_one(SW_A1_8_A0, 0)
        self.assertTrue(raised)
        self.assertEqual(fault[:2], ("store", 8))

    def test_unmapped_above_region_is_not_a_fault(self):
        fault, raised = self.run_one(LW_A1_4_A0, fault_region())   # data address FAULT_REGION + 4
        self.assertTrue(raised)          # still an error (a fixture gap), not a modelled fault
        self.assertIsNone(fault)

    def test_mapped_low_page_is_not_a_fault(self):
        fault, raised = self.run_one(LW_A1_4_A0, 0, low_page=True)
        self.assertFalse(raised)
        self.assertIsNone(fault)


class PerRunReset(unittest.TestCase):
    def test_fault_at_reset_unconditionally_beside_hang_at(self):
        # A fault in one case must not leak into the next case on the same Machine: run() resets
        # fault_at with a top-level (unconditional) statement, next to hang_at's reset.
        text = (RV / "verify.py").read_text()
        resets = {}
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.FunctionDef) and node.name == "run":
                for stmt in node.body:          # top level of run(): not under any condition
                    if isinstance(stmt, ast.Assign) and isinstance(stmt.value, ast.Constant) and stmt.value.value is None:
                        for t in stmt.targets:
                            if isinstance(t, ast.Attribute) and t.attr in ("hang_at", "fault_at"):
                                resets[t.attr] = stmt.lineno
        self.assertIn("hang_at", resets)
        self.assertIn("fault_at", resets)
        self.assertEqual(resets["fault_at"], resets["hang_at"] + 1)


class RunLoopGate(unittest.TestCase):
    def test_marker_only_when_fault_at_is_set(self):
        text = (ROOT / "tools/leaf-campaign/verify.py").read_text()
        self.assertIn('fault = getattr(self, "fault_at", None)', text)
        self.assertIn("if fault is None:\n                raise", text)
        self.assertIn('(("fault", fault[0], fault[1]),)', text)
        self.assertNotIn("fault_at =", text)   # only the rv32 hook sets it


@unittest.skipUnless(shutil.which("uv") and os.environ.get("IDF_PATH")
                     and (ROOT / "oracle/rv32/calleeargs_live.json").is_file(),
                     "needs uv, ESP-IDF v6.1.1 (IDF_PATH) and the generated oracle tables (tier 3)")
class OtherTargetsUnchanged(base_test.OtherTargetsUnchanged):
    BODIES = ("sms4_crypt", "hal_mac_set_addr", "ppTxPkt", "pm_coex_update_wifi_time_slice_state",
              "wapi_sm_check_header", "rw_le_v9_testmode_tx_init")

    def setUp(self):
        log = base_test.git("log", "--format=%H", "-S", "FAULT_TARGETS", "--", "oracle/rv32/verify.py")
        commits = log.stdout.split()
        if log.returncode or not commits:
            self.skipTest("FAULT_TARGETS is not committed yet (run after committing)")
        self.base = commits[-1] + "^"
        diff = base_test.git("diff", "--name-only", self.base, "--", *base_test.ORACLE_PATHS)
        if diff.returncode:
            self.skipTest(f"git diff failed: {diff.stderr.strip()}")
        other = set(diff.stdout.split()) - CHANGED
        if other:
            self.skipTest(f"oracle files changed since the fault change: {sorted(other)[:5]}")

    def test_receipts_match_the_oracle_before_read_seq(self):
        self.skipTest("inherited read_seq comparison; see test_receipts_match_the_oracle_before_fault")

    def test_receipts_match_the_oracle_before_fault(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = self.old_oracle(Path(tmp) / "old")
            for body in self.BODIES:
                with self.subTest(body=body):
                    self.assertEqual(self.receipt(ROOT, body, Path(tmp) / f"{body}.new.json"),
                                     self.receipt(old, body, Path(tmp) / f"{body}.old.json"))


if __name__ == "__main__":
    unittest.main()
