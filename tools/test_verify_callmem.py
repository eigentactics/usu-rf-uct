# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""verify.py's store/call-order comparison, callmem (evidence/verifier-audit-01,
class A; section-callmem.md).

verify.py is loaded by path in a child process (its sibling modules resolve the way they do
when it runs as a script); this test process never puts oracle/rv32 on sys.path.

- CallTrace records (record name, arena hash) on every append except mmio_w store records,
  and hashes the arena as it is at the append.
- callmem_difference reports nothing for equal sequences and the first difference otherwise,
  including a sequence that is a prefix of the other.
- The exemption table is opt-out: every entry needs a written reason.
- The A1 and A2 mutants are behavior_failures in both modes on the committed evidence, with
  a callmem diagnostic, and the unmutated copies are accepted.
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RV = ROOT / "oracle/rv32"
UV = ["uv", "run", "-q", "--no-project", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4"]

CHILD = r"""
import importlib.util, json, sys
from pathlib import Path
here = Path(sys.argv[1])
sys.path.insert(0, str(here))
spec = importlib.util.spec_from_file_location("verify_rv32_callmem", here / "verify.py")
v = importlib.util.module_from_spec(spec); spec.loader.exec_module(v)
out = {}

class Cpu:
    def __init__(self):
        self.mem = bytearray(v.shared.ARENA_BYTES)
    def mem_read(self, address, size):
        assert address == v.shared.ARENA and size == v.shared.ARENA_BYTES
        return bytes(self.mem)

class M:
    pass

m = M(); m.cpu = Cpu(); m.callmem = []
t = v.CallTrace(m)
t.append(("coex_core_lock", 1))
m.cpu.mem[8] = 1
t.append(("mmio_w", 0x60000000, 4, 0))
t.append(("coex_core_unlock", 1))
t.append("0123abcd")
out["records"] = len(t)
out["labels"] = [label for label, _ in m.callmem]
out["first_two_differ"] = m.callmem[0][1] != m.callmem[1][1]
out["last_two_equal"] = m.callmem[1][1] == m.callmem[2][1]
a = list(m.callmem)
out["equal"] = v.callmem_difference(a, list(a))
b = list(a); b[1] = (b[1][0], bytes(32))
out["hash"] = v.callmem_difference(a, b)
out["prefix"] = v.callmem_difference(a, a[:2])
out["table"] = dict(v.CALLMEM_EXEMPT)
for k in v.CALLMEM_EXEMPT:
    v.callmem_exempt_reason(k)
out["none"] = v.callmem_exempt_reason("no_such_body")
errors = []
for entry in ["", "   ", 3]:
    v.CALLMEM_EXEMPT["probe"] = entry
    try:
        v.callmem_exempt_reason("probe")
        errors.append(None)
    except ValueError as exc:
        errors.append(str(exc))
out["errors"] = errors
print(json.dumps(out))
"""


@unittest.skipUnless(shutil.which("uv"), "needs uv")
class CallMem(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = subprocess.run([*UV, "python", "-B", "-c", CHILD, str(RV)], capture_output=True, text=True, cwd=ROOT)
        if p.returncode:
            raise AssertionError(p.stderr[-2000:])
        cls.out = json.loads(p.stdout.strip().splitlines()[-1])

    def test_every_call_record_but_mmio_w_is_hashed(self):
        self.assertEqual(self.out["records"], 4)
        self.assertEqual(self.out["labels"], ["coex_core_lock", "coex_core_unlock", "observe_band"])

    def test_hash_is_the_arena_at_the_append(self):
        self.assertTrue(self.out["first_two_differ"])
        self.assertTrue(self.out["last_two_equal"])

    def test_differences(self):
        self.assertIsNone(self.out["equal"])
        self.assertEqual(self.out["hash"]["position"], 1)
        self.assertEqual(self.out["hash"]["candidate"], ["coex_core_unlock", "0" * 16])
        d = self.out["prefix"]
        self.assertEqual((d["position"], d["retail_calls"], d["candidate_calls"], d["candidate"]), (2, 3, 2, None))

    def test_exemptions_need_a_reason(self):
        self.assertIsNone(self.out["none"])
        self.assertTrue(all(e and "CALLMEM_EXEMPT" in e for e in self.out["errors"]), self.out["errors"])
        for name, reason in self.out["table"].items():
            self.assertTrue(reason.strip(), name)


class ClassAEvidence(unittest.TestCase):
    def test_a1_a2_fail_both_modes_and_unmutated_pass(self):
        results = ROOT / "evidence/verifier-audit-01/results/callmem"
        for stem in ("A1-coex_core_register_start_cb-store-after-unlock", "A2-chm_set_current_channel-store-before-phy"):
            r = json.loads((results / f"{stem}.json").read_text())
            self.assertEqual(r["baseline"]["outcome"], "accepted", stem)
            for mode in ("normal", "strict"):
                self.assertEqual(r[mode]["outcome"], "behavior_failure", (stem, mode))
                self.assertIn("callmem", r[mode]["diagnostic"], (stem, mode))


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
