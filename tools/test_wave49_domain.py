# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""wave49 (libsmartconfig.a) case domain and the shared beyond-domain accounting.

Every wave49 case is enumerated with verify.py's own case factory, recording the
memory writes each case makes.

- A case that leaves g_osi_funcs_p NULL or its _log_write slot (+332) NULL is outside
  every libsmartconfig body's domain: esp_wifi_init installs both, with a non-NULL log
  slot, before SmartConfig can start (coordinator ruling, 2026-11-29). Such cases still
  run and compare, labelled beyond_domain, and their branch outcomes don't count
  (domain_label.py). Every such case must carry the label, and no other case may.
- No case may write the OSI allocator window (wave49_callbacks.ALLOC_BASE .. ALLOC_END).
  The calloc stub hands out blocks from there, so case data in it would be overwritten
  by allocations and hide node-content mutants.

The accounting tests show that a labelled case's outcomes don't count toward coverage,
that its comparisons still fail on a mismatch, and that the receipt lists it.
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RV = ROOT / "oracle/rv32"
sys.path.insert(0, str(ROOT / "tools"))  # tools/ is already on sys.path under discover
import syspath_guard  # noqa: E402

with syspath_guard.rv32_capacity():
    import domain_label
    from targets import _W49_ARG_RULES, _w49_rule_admits

# rv32-capacity stays on sys.path only while this module's own tests run (syspath_guard.py).
setUpModule = syspath_guard.enter
tearDownModule = syspath_guard.leave

REASON = "NULL OSI adapter / log slot: esp_wifi_init installs both"

SCAN = r"""
import importlib.util, json, sys
from struct import unpack
from pathlib import Path
here = Path(sys.argv[1])
sys.path.insert(0, str(here)); sys.path.insert(0, str(here / "case_families"))
spec = importlib.util.spec_from_file_location("verify_rv32", here / "verify.py")
v = importlib.util.module_from_spec(spec); spec.loader.exec_module(v)
import wave49_callbacks as w49, domain_label
import targets as TT
A = v.shared.ARENA
OSI_PTR, OSI_TBL = 0x840, 0x2500
log = []
def rec(args, writes=()):
    log.append(list(writes))
    return v.case(args, writes)
cleared, labelled, in_alloc, total = [], [], [], 0
overrides = json.loads((here / "domain_overrides.json").read_text())
for name in sorted(k for k, t in v.TARGETS.items() if t[3] == "wave49"):
    if name in overrides and not (here / "sc_cases" / f"{name}.json").is_file() and \
            any(int(i) >= len(list(TT.cases(name, A, v.NVS, v.IC, v.case, base_only=True))) for i in overrides[name]):
        # a per-case label names a generated pool case (audit A-1222-full); without the pool the indices
        # mean other cases, and targets.cases refuses them (fail closed): the body is checked in tier 3
        continue
    log.clear()
    produced = list(v.cases(name, A, v.NVS, v.IC, rec))
    for i, (args, memory) in enumerate(produced):
        total += 1
        why = domain_label.reason_of(memory)
        if why:
            labelled.append([name, i, why])
        ptr = unpack("<I", memory[OSI_PTR:OSI_PTR + 4])[0]
        slot = unpack("<I", memory[OSI_TBL + 332:OSI_TBL + 336])[0]
        if ptr == 0 or (ptr == A + OSI_TBL and slot == 0):
            cleared.append([name, i])
    for i, writes in enumerate(log):
        for addr, data in writes:
            lo = addr - A
            if lo < w49.ALLOC_END and lo + len(data) > w49.ALLOC_BASE:
                in_alloc.append([name, i, hex(lo), len(data)])
print(json.dumps(dict(total=total, cleared=cleared, labelled=labelled, in_alloc=in_alloc,
                      beyond_osi=w49.BEYOND_OSI, stub_returns=w49.STUB_RETURNS,
                      keep_real={k: sorted(v) for k, v in w49.KEEP_REAL.items()},
                      global_fields={n: [[g, at, w, sorted(a) if isinstance(a, frozenset) else list(a),
                                          "set" if isinstance(a, frozenset) else "range"]
                                         for g, at, w, a in TT._w49_global_fields(n)]
                                     for n in sorted(k for k, t in v.TARGETS.items() if t[3] == "wave49")})))
"""

UV = ["uv", "run", "-q", "--no-project", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4"]


# Stub-result labels (targets._w49_stub_domain): "<callee> result 0x<v> is not one the callee returns".
STUB_LABEL = re.compile(r"(\w+) result (0x[0-9a-f]+) is not one the callee returns")
BAND_LABEL = re.compile(r"g_wifi_nvs band mode (0x[0-9a-f]+): (?:the word is in \{0, 1\} on the C3 "
                        r"\(PROOF-band-mode\.md\)|held \(private\); see coordinator)")
FLAG_LABEL = ("band-mode flag (g_change_ap) set only for band AUTO; out of domain on C3, review 29 "
              "(PROOF-g_change_ap.md)")
# Audit A-1222 (targets._w49_global_fields, _W49_PRECONDITIONS): a loaded global field out of its census set,
# and a documented-precondition callee result.
GLOBAL_LABEL = re.compile(r"global ([\w.]+)\+(\d+) = (0x[0-9a-f]+): no in-domain writer stores it "
                          r"\(w49_global_writers\.json, w49_global_facts\.json; audit A-1222\)")
PRECOND_LABEL = re.compile(r"smartconfig_get_status result (0x[0-9a-f]+): not a status shown reachable at entry .*")
# Audit A-1222-full (targets._W49_ARG_RULES): an argument or argument-memory field that real callers fix.
ARG_RULE_LABEL = re.compile(r"(.*) \(value (0x[0-9a-f]+); audit A-1222-full\)")
# Labels for in-adapter cases whose arguments are beyond domain (targets.sc_extra_cases).
ARGUMENT_LABELS = {"sc_is_sync_frame": "sc_is_sync_frame a4 (RX channel) 0: the primary channel is 1..14"}


@unittest.skipUnless(shutil.which("uv"), "needs uv")
class Wave49Domain(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = subprocess.run([*UV, "python", "-B", "-c", SCAN, str(RV)], capture_output=True, text=True, cwd=ROOT)
        if p.returncode:
            raise AssertionError(p.stderr[-2000:])
        cls.scan = json.loads(p.stdout.strip().splitlines()[-1])

    def test_cases_enumerated(self):
        self.assertGreater(self.scan["total"], 1000)

    def test_adapter_cases_are_exactly_the_labelled_ones(self):
        # Pre-init public-API cases (targets.w49_pre_init_cases; review 26 and coordinator ruling
        # 2026-12-18) leave the adapter NULL because that is the real state before esp_wifi_init:
        # they are the only unlabelled NULL-adapter cases, and they come last in their body's list.
        # Argument-domain labels (targets.sc_extra_cases) mark cases beyond domain for another
        # reason than the adapter; they are checked by name below, not counted as adapter cases.
        pre_init = {("esp_smartconfig_get_rvd_data", 12)}
        cleared = sorted(set(map(tuple, self.scan["cleared"])) - pre_init)
        labelled = sorted((n, i) for n, i, why in self.scan["labelled"] if why == self.scan["beyond_osi"])
        self.assertEqual(cleared, labelled)
        other = [(n, i, why) for n, i, why in self.scan["labelled"] if why != self.scan["beyond_osi"]]
        callers = json.loads((RV / "w49_stub_callers.json").read_text())
        overrides = json.loads((RV / "domain_overrides.json").read_text())
        stub_reasons = set()
        for n, i, why in other:
            with self.subTest(case=(n, i)):
                b = BAND_LABEL.fullmatch(why)
                if b is not None:
                    # targets._w49_stub_domain: the band word is in {0, 1} on the C3, for the
                    # bodies that read it; only a word other than 1 is labelled
                    self.assertIn(n, ("TOUCH_Deal_with", "sc_recv_completed"))
                    self.assertNotEqual(int(b.group(1), 16), 1)
                    stub_reasons.add(why)
                    continue
                if why == FLAG_LABEL:
                    # targets._w49_stub_domain: g_change_ap is 0 in domain (PROOF-g_change_ap.md); only
                    # the bodies that read it label a set byte (coordinator, 2026-12-19)
                    self.assertIn(n, ("sc_get_ssid_passwd", "sc_cmp_bssid_crc", "sc_recv_completed"))
                    stub_reasons.add(why)
                    continue
                g = GLOBAL_LABEL.fullmatch(why)
                if g is not None:
                    # the field is one the body (or a KEEP_REAL callee) loads, and the value is out of its set
                    fields = {f[0]: f for f in self.scan["global_fields"].get(n, [])}
                    f = fields.get(f"{g.group(1)}+{g.group(2)}")
                    self.assertIsNotNone(f)
                    v, adm = int(g.group(3), 16), f[3]
                    self.assertFalse(adm[0] <= v <= adm[1] if f[4] == "range" else v in adm)
                    stub_reasons.add(why)
                    continue
                pc = PRECOND_LABEL.fullmatch(why)
                if pc is not None:
                    self.assertEqual(n, "esp_smartconfig_start_local")
                    self.assertNotIn(int(pc.group(1), 16), (0, 1))
                    stub_reasons.add(why)
                    continue
                ov = overrides.get(n, {}).get(str(i))
                if ov is not None and why == ov["reason"]:
                    # oracle/rv32/domain_overrides.json: a per-case label, keyed by index and case digest
                    # (targets.cases checks the digest; audit A-1222-full decoder-state and length labels)
                    stub_reasons.add(why)
                    continue
                ar = ARG_RULE_LABEL.fullmatch(why)
                if ar is not None:
                    # the rule is one of this body's, and the value it names is outside the rule's set
                    rules = {r[4]: r for r in _W49_ARG_RULES.get(n, ())}
                    self.assertIn(ar.group(1), rules)
                    self.assertFalse(_w49_rule_admits(rules[ar.group(1)][2], int(ar.group(2), 16)))
                    stub_reasons.add(why)
                    continue
                m = STUB_LABEL.fullmatch(why)
                if m is None:
                    self.assertEqual(why, ARGUMENT_LABELS.get(n))
                    continue
                # targets._w49_stub_domain: a stub result the real callee cannot return, for a
                # callee this body calls (C3 snowball 07 stub audit, tools/stub_retsets.py).
                cb, value = m.group(1), int(m.group(2), 16)
                self.assertIn(cb, self.scan["stub_returns"])
                # the body's own stub calls and those of its real callees (wave49_callbacks.KEEP_REAL)
                self.assertIn(cb, {c for m in (n, *self.scan["keep_real"].get(n, [])) for c in callers.get(m, [])})
                self.assertNotIn(value, self.scan["stub_returns"][cb])
                stub_reasons.add(why)
        self.assertLessEqual(pre_init, set(map(tuple, self.scan["cleared"])))
        reasons = {why for _, _, why in self.scan["labelled"]}
        self.assertIn(REASON, reasons)
        # argument labels exist only where their searched cases do (generated pools)
        self.assertLessEqual(reasons, {REASON, *ARGUMENT_LABELS.values(), *stub_reasons})
        # The 73 shared and per-body NULL-adapter cases (2026-11-29 scan).
        self.assertEqual(len(cleared), 73)

    def test_no_case_writes_the_allocator_window(self):
        self.assertEqual(self.scan["in_alloc"], [])


class Accounting(unittest.TestCase):
    """domain_label.Accounting on hand-made edge sets (pc -> successors)."""

    def test_labelled_outcomes_roll_back_and_are_recorded(self):
        edges = {0x100: {0x104}, 0x200: set(), 0x300: {0x304, 0x400}}
        acct = domain_label.Accounting()
        snap = acct.before(edges)
        edges[0x100].add(0x180)        # the labelled case reaches the other outcome
        edges[0x200].add(0x204)
        edges = acct.after(7, "why", edges, snap)
        self.assertEqual(edges, {0x100: {0x104}, 0x200: set(), 0x300: {0x304, 0x400}})
        self.assertTrue(acct.completes(0x100, edges))
        self.assertFalse(acct.completes(0x200, edges))   # one outcome is never reached
        r = acct.receipt(0x100, edges)
        self.assertEqual(r["beyond_domain_cases"], [{"case": 7, "reason": "why"}])
        self.assertEqual(set(r["beyond_domain_sites"]), {"0x0", "0x100"})
        self.assertEqual(r["beyond_domain_sites"]["0x0"]["outcomes"], ["0x80"])

    def test_label_keeps_bytes_and_extras(self):
        class Extra(bytes):
            overlay = ()
        m = Extra(b"\x01\x02")
        m.overlay = ((1, b"x"),)
        out = domain_label.label(m, "why")
        self.assertEqual(bytes(out), b"\x01\x02")
        self.assertEqual(out.overlay, ((1, b"x"),))
        self.assertEqual(domain_label.reason_of(out), "why")
        self.assertIsNone(domain_label.reason_of(b"\x01\x02"))
        self.assertEqual(domain_label.reason_of({"beyond_domain": "j"}), "j")
        with self.assertRaises(ValueError):
            domain_label.label(b"", "")

    @unittest.skipUnless(shutil.which("uv"), "needs uv")
    def test_ble_mesh_branch_verdict_honours_the_label(self):
        p = subprocess.run([*UV, "python", "-B", "-c", BLE_VERDICT, str(RV)], capture_output=True, text=True,
                           cwd=ROOT, env={**os.environ, "C3_MESH_BRANCHES": "1"})
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        self.assertEqual(p.stdout.split(), ["weak_fixture", "accepted"])


BLE_VERDICT = r"""
import sys; sys.path.insert(0, sys.argv[1])
import verify_ble_mesh as vb, domain_label
class RM: entry = 0x100
rm = RM(); rm.edges = {0x104: {0x108}}
acct = domain_label.Accounting()
snap = acct.before(rm.edges); rm.edges[0x104].add(0x140)
rm.edges = acct.after(3, "why", rm.edges, snap)
print(vb.branch_verdict("k", rm, "m")[1], vb.branch_verdict("k", rm, "m", acct)[1])
"""


def _toolchain():
    return shutil.which("uv") and shutil.which("riscv32-esp-elf-gcc")


@unittest.skipUnless(_toolchain(), "needs uv and the RISC-V toolchain (source ESP-IDF)")
class VerifierAccounting(unittest.TestCase):
    """End to end on sc_ht40_get_qos_auth_group_info, whose cases 20 and 21 clear the adapter (and whose generic
    cases 1..11 hold a fill-pattern ht40_state, labelled by the A-1222 global screen)."""
    NAME = "sc_ht40_get_qos_auth_group_info"
    SOURCE = ROOT / "targets/esp32c3/baseline/main/rate_helpers/sc_ht40_get_qos_auth_group_info.c"

    def _verify(self, source):
        with tempfile.TemporaryDirectory() as d:
            receipt = Path(d) / "r.json"
            p = subprocess.run(["uv", "run", "-q", "--script", str(RV / "verify.py"), self.NAME, str(source),
                                "--receipt", str(receipt)], capture_output=True, text=True, cwd=ROOT)
            self.assertTrue(receipt.is_file(), p.stderr[-2000:])
            return p.returncode, json.loads(receipt.read_text())

    def test_labelled_cases_do_not_count_but_are_listed(self):
        code, r = self._verify(self.SOURCE)
        self.assertEqual(code, 0, r.get("diagnostic"))
        # 20 and 21 clear the adapter; since audit A-1222 the global screen also labels the generic cases whose
        # ht40_state holds the fixture's fill pattern (1..11: no writer stores it)
        labelled = {c["case"]: c for c in r["beyond_domain_cases"]}
        self.assertEqual(sorted(labelled), [*range(1, 12), 20, 21])
        for i in range(1, 12):
            self.assertIn("global ht40_state+0 = ", str(labelled[i]))
        self.assertEqual(sorted(r["beyond_domain_sites"]), ["0x1aa", "0x1b0", "0xbe", "0xc4"])
        edges = r["conditional_branch_edges"]
        for site in ("0xbe", "0xc4", "0x1aa", "0x1b0"):
            self.assertEqual(len(edges[site]), 1, site)       # one-way: labelled outcomes excluded
        self.assertNotIn(r["negative_control_case"], labelled)

    def test_labelled_case_still_fails_on_a_mismatch(self):
        # `osi != 0` -> `osi != 1`: differs from retail only when g_osi_funcs_p is NULL,
        # which only the labelled cases set.
        text = self.SOURCE.read_text()
        self.assertEqual(text.count("if (osi != 0) {"), 2)
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "sc_ht40_get_qos_auth_group_info.c"
            bad.write_text(text.replace("if (osi != 0) {", "if (osi != 1) {", 1))
            code, r = self._verify(bad)
        self.assertNotEqual(code, 0)
        self.assertIn(r.get("case"), (20, 21))


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
