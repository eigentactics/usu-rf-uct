# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""verify.py's comparison of stores outside the compared memory, widemem
(evidence/verifier-audit-01, class L; section-widemem.md).

verify.py is loaded by path in a child process (its sibling modules resolve the way they do
when it runs as a script); this test process never puts oracle/rv32 on sys.path.

- widemem_parts keeps writable regions only, leaves out the arena (compared by the run's
  result) and, of the stack mapping, keeps only the caller's frame above the incoming stack
  arguments.
- widemem_observe hashes per 4 KiB page and zeroes exempt bytes on both sides, so a store
  inside an exempt range is invisible and one byte outside it is not.
- widemem_difference reports nothing for equal lists and the first differing page otherwise.
- The exemption table is opt-out: every entry needs a written reason and ranges that lie in
  compared memory and outside the arena.
- The L1 mutant is a behavior_failure in both modes on the committed evidence, with a widemem
  diagnostic, and the unmutated copy is accepted.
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
spec = importlib.util.spec_from_file_location("verify_rv32_widemem", here / "verify.py")
v = importlib.util.module_from_spec(spec); spec.loader.exec_module(v)
uc = v.shared.uc
RW, RX = uc.UC_PROT_READ | uc.UC_PROT_WRITE, uc.UC_PROT_READ | uc.UC_PROT_EXEC
out = {}
A, AB, ST, SP = v.shared.ARENA, v.shared.ARENA_BYTES, v.shared.STACK, v.shared.INITIAL_SP
regions = [(0x10000, 0x2ffff, RX), (A, A + 0x2ffff, RW), (ST, ST + 0x3fff, RW), (0x60000000, 0x60000fff, uc.UC_PROT_ALL)]
out["parts"] = [[a, b] for a, b in v.widemem_parts(regions, 0)]
out["parts_args"] = [[a, b] for a, b in v.widemem_parts(regions, 3)]
out["expect"] = [[A + AB, A + 0x30000], [SP, ST + 0x4000], [0x60000000, 0x60001000]]
out["sp_args"] = SP + 12

mem = {}
def read(address, size):
    return bytes(mem.get(address + i, 0) for i in range(size))
parts = [(0x410000, 0x412000)]
base = v.widemem_observe(read, parts)
out["pages"] = [hex(p) for p, _ in base]
ex = ((0x410100, 0x410103),)
mem[0x410102] = 7
masked_before = v.widemem_observe(read, parts, ex)
mem[0x410102] = 9
out["inside_exempt_equal"] = v.widemem_observe(read, parts, ex) == masked_before
mem[0x410104] = 1
d = v.widemem_difference(masked_before, v.widemem_observe(read, parts, ex))
out["outside_exempt"] = d
out["equal"] = v.widemem_difference(base, list(base))
out["prefix"] = v.widemem_difference(base, base[:1])

out["table"] = {k: [r, [[hex(a), hex(b)] for a, b in rs]] for k, (r, rs) in v.WIDEMEM_EXEMPT.items()}
for k in v.WIDEMEM_EXEMPT:
    v.widemem_exempt_ranges(k)
out["none"] = v.widemem_exempt_ranges("no_such_body")
errors = []
for entry in [("", ((0x410000, 0x410003),)), ("   ", ((0x410000, 0x410003),)), (3, ((0x410000, 0x410003),)),
              ("reason", ()), ("reason", ((0x410004, 0x410000),)), ("reason", ((A + 0x10, A + 0x20),))]:
    v.WIDEMEM_EXEMPT["probe"] = entry
    try:
        v.widemem_exempt_ranges("probe")
        errors.append(None)
    except ValueError as exc:
        errors.append(str(exc))
out["errors"] = errors
try:
    v.widemem_check_window("probe", ((0x500000, 0x500003),), v.widemem_parts(regions, 0))
    out["window"] = None
except ValueError as exc:
    out["window"] = str(exc)
v.widemem_check_window("probe", ((0x410000, 0x410003),), v.widemem_parts(regions, 0))
print(json.dumps(out))
"""


@unittest.skipUnless(shutil.which("uv"), "needs uv")
class WideMem(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = subprocess.run([*UV, "python", "-B", "-c", CHILD, str(RV)], capture_output=True, text=True, cwd=ROOT)
        if p.returncode:
            raise AssertionError(p.stderr[-2000:])
        cls.out = json.loads(p.stdout.strip().splitlines()[-1])

    def test_parts(self):
        self.assertEqual(self.out["parts"], self.out["expect"])
        self.assertEqual(self.out["parts_args"][1][0], self.out["sp_args"])

    def test_pages_and_masks(self):
        self.assertEqual(self.out["pages"], ["0x410000", "0x411000"])
        self.assertTrue(self.out["inside_exempt_equal"])
        d = self.out["outside_exempt"]
        self.assertEqual((d["position"], d["pages_differing"], d["retail"][0]), (0, 1, "0x410000"))

    def test_differences(self):
        self.assertIsNone(self.out["equal"])
        d = self.out["prefix"]
        self.assertEqual((d["position"], d["retail_pages"], d["candidate_pages"], d["candidate"]), (1, 2, 1, None))

    def test_exemptions_are_validated(self):
        self.assertEqual(self.out["none"], [])
        self.assertTrue(all(e and "WIDEMEM_EXEMPT" in e for e in self.out["errors"]), self.out["errors"])
        self.assertIn("outside the compared memory", self.out["window"] or "")
        self.assertEqual(sorted(self.out["table"]), ["llm_hci_env_init", "r_lld_con_tx_prog",
                                                     "r_lld_con_tx_prog_new_packet_hack", "rx_pbus_set", "tx_pbus_set"])
        for name, (reason, ranges) in self.out["table"].items():
            self.assertGreater(len(reason.strip()), 80, name)
            self.assertTrue(ranges, name)


class ClassLEvidence(unittest.TestCase):
    def test_l1_fails_both_modes_and_unmutated_passes(self):
        r = json.loads((ROOT / "evidence/verifier-audit-01/results/widemem/"
                        "L1-r_llc_hci_con_upd_info_send-interval-offset.json").read_text())
        self.assertEqual(r["baseline"]["outcome"], "accepted")
        for mode in ("normal", "strict"):
            self.assertEqual(r[mode]["outcome"], "behavior_failure", mode)
            self.assertIn("widemem", r[mode]["diagnostic"], mode)


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
