# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""verify.py's varied-fill second pass (evidence/verifier-altfill-01).

verify.py and altfill.py are loaded by path in a child process; this test process never puts
oracle/rv32 on sys.path.

- The varied ENV_BUF words keep byte 2 zero and none of them, nor any pointer-buffer word,
  decodes to an address in the verifier's CODE window (the audit prototype's words did:
  0x10100.. is the negative control).
- On a unicorn machine with verify's CODE/STACK/ARENA map plus ENV_BUF, the fill breaks the
  period-4 pattern (offset +4 reads differently), leaves unrelated words alone, raises
  Unchanged when there is nothing to vary, and raises Skip when a written word is mapped.
- ALTFILL_EXEMPT is opt-out and validated.
- Committed evidence: F1 and the pre-fix C1-2 source are altfill behavior_failures; their
  unmutated/current sources are accepted.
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
EVIDENCE = ROOT / "evidence/verifier-altfill-01/results"
UV = ["uv", "run", "-q", "--no-project", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4"]

CHILD = r"""
import importlib.util, json, sys
from pathlib import Path
here = Path(sys.argv[1])
sys.path.insert(0, str(here))
spec = importlib.util.spec_from_file_location("verify_rv32_altfill", here / "verify.py")
v = importlib.util.module_from_spec(spec); spec.loader.exec_module(v)
a = v.altfill
import unicorn as uc
out = {}
out["env_words"] = [a.env_word(k).hex() for k in range(8)]
proto = b"".join(bytes([k & 1, ((k >> 1) & 1) ^ 1, (k >> 2) & 1, 0]) for k in range(16))
env16 = b"".join(a.env_word(k) for k in range(16))

def machine(extra=()):
    cpu = uc.Uc(uc.UC_ARCH_RISCV, uc.UC_MODE_RISCV32)
    cpu.mem_map(0x10000, 0x20000, uc.UC_PROT_ALL)      # CODE (leaf-campaign verify.py)
    cpu.mem_map(0x800000, 0x4000, uc.UC_PROT_ALL)      # STACK
    cpu.mem_map(0x400000, 0x4000, uc.UC_PROT_ALL)      # ARENA
    cpu.mem_map(0x420000, 0x30000, uc.UC_PROT_ALL)     # btdm ENV_BUF window
    for lo, n in extra:
        cpu.mem_map(lo, n, uc.UC_PROT_ALL)
    return cpu

regions = list(machine().mem_regions())
main16 = a.ENV_WORD * 16
out["bad_words"] = a.bad_windows(regions, main16, env16, [True] * 64)
out["proto_bad_words"] = a.bad_windows(regions, main16, proto, [True] * 64)
out["main_fill_windows"] = a.bad_windows(regions, bytes(64), main16, [True] * 64)
bufs = b"".join(a.arg_fill(c) for c in range(4))
out["arg_bad"] = a.bad_windows(regions, bytes(len(bufs)), bufs, [True] * len(bufs))
# A pointer next to the fill keeps its region (allowed); a fill byte that moves a mixed window
# into CODE is not.
ptr = (0x425800).to_bytes(4, "little")
out["mixed_same_region"] = a.bad_windows(regions, ptr + a.ENV_WORD, ptr + a.env_word(0), [False] * 4 + [True] * 4)
out["mixed_into_code"] = a.bad_windows(regions, b"\0\0\0\x05" + bytes(4), b"\0\0\0\x05" + b"\0\0\x01\0", [False] * 4 + [True] * 4)
cpu = machine()
cpu.mem_write(a.ENV_LO, a.ENV_WORD * 0x100 + (0x425800).to_bytes(4, "little") * 0x10)
buf = a.ARG_BUFFERS[2]
cpu.mem_write(buf, bytes(((j + 3) & 3) for j in range(a.ARG_BYTES)))
a.apply(cpu)
env = bytes(cpu.mem_read(a.ENV_LO, 0x440))
out["env_period4"] = all(env[i] == env[i + 4] for i in range(0x3fc))
out["env_byte2"] = sorted({env[i + 2] for i in range(0, 0x400, 4)})
out["env_ptrs_kept"] = env[0x400:0x440] == (0x425800).to_bytes(4, "little") * 0x10
b = bytes(cpu.mem_read(buf, a.ARG_BYTES))
out["buf_period4"] = all(b[i] == b[i + 4] for i in range(a.ARG_BYTES - 4))
out["buf_values"] = sorted(set(b))
out["other_buf_untouched"] = bytes(cpu.mem_read(a.ARG_BUFFERS[0], 16)) == bytes(16)
# BLE-mesh and flash map callback stubs immediately above CODE.  The preferred
# 0..3 pattern has pointer-like windows in that mapping, so apply selects its
# high-byte fallback instead of skipping the whole varied-fill case.
cpu = machine(extra=[(0x30000, 0x10000)])
buf = a.ARG_BUFFERS[1]
cpu.mem_write(buf, bytes(((j + 2) & 3) for j in range(a.ARG_BYTES)))
a.apply(cpu)
fallback = bytes(cpu.mem_read(buf, a.ARG_BYTES))
out["fallback_values"] = sorted(set(fallback))
out["fallback_period4"] = all(fallback[i] == fallback[i + 4] for i in range(a.ARG_BYTES - 4))
out["fallback_bad"] = a.bad_windows(list(cpu.mem_regions()), bytes(a.ARG_BYTES), fallback,
                                    [True] * a.ARG_BYTES)
try:
    a.apply(machine())
    out["unchanged"] = False
except a.Unchanged:
    out["unchanged"] = True
cpu = machine(extra=[(0x1000000, 0x1000)])
cpu.mem_write(a.ENV_LO, a.ENV_WORD * 8)
a.ENV_WORDS = (bytes([0, 0, 0, 1]),) * 8  # 0x01000000, now mapped
try:
    a.apply(cpu)
    out["skip"] = None
except a.Skip as exc:
    out["skip"] = str(exc)
out["skip_left_memory"] = bytes(cpu.mem_read(a.ENV_LO, 32)) == a.ENV_WORD * 8
out["table"] = dict(v.ALTFILL_EXEMPT)
for k in v.ALTFILL_EXEMPT:
    v.altfill_exempt(k)
out["none"] = v.altfill_exempt(next(iter(v.TARGETS)))
errors = []
name = next(iter(v.TARGETS))
for key, reason in [(name, ""), (name, "short"), ("no_such_body", "a long enough written reason here")]:
    v.ALTFILL_EXEMPT.clear(); v.ALTFILL_EXEMPT[key] = reason
    try:
        v.altfill_exempt(key); errors.append(None)
    except ValueError as exc:
        errors.append(str(exc))
out["errors"] = errors
print(json.dumps(out))
"""


@unittest.skipUnless(shutil.which("uv"), "needs uv")
class AltFill(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = subprocess.run([*UV, "python", "-B", "-c", CHILD, str(RV)], capture_output=True, text=True, cwd=ROOT)
        if p.returncode:
            raise AssertionError(p.stderr[-2000:])
        cls.out = json.loads(p.stdout.strip().splitlines()[-1])

    def test_no_fill_window_is_mapped_at_any_alignment(self):
        self.assertTrue(all(w[4:8] == "0000" for w in self.out["env_words"]), self.out["env_words"])
        self.assertEqual(self.out["bad_words"], [])
        self.assertEqual(self.out["arg_bad"], [])

    def test_prototype_and_main_fill_windows_would_be_caught(self):
        self.assertIn(0x10100, self.out["proto_bad_words"])
        self.assertIn(0x10000, self.out["proto_bad_words"])
        # the main pass's own `00 01 00 00` read at offset 3 is the CODE base
        self.assertEqual(self.out["main_fill_windows"], [0x10000])

    def test_mixed_windows(self):
        self.assertEqual(self.out["mixed_same_region"], [])
        self.assertEqual(self.out["mixed_into_code"], [0x10000])

    def test_fill_breaks_period_4(self):
        self.assertFalse(self.out["env_period4"])
        self.assertEqual(self.out["env_byte2"], [0])
        self.assertTrue(self.out["env_ptrs_kept"])
        self.assertFalse(self.out["buf_period4"])
        self.assertEqual(self.out["buf_values"], [0, 1, 2, 3])
        self.assertTrue(self.out["other_buf_untouched"])

    def test_callback_mapping_selects_safe_nonzero_fallback(self):
        self.assertEqual(self.out["fallback_values"], [4, 5, 6])
        self.assertFalse(self.out["fallback_period4"])
        self.assertEqual(self.out["fallback_bad"], [])

    def test_unchanged_and_skip(self):
        self.assertTrue(self.out["unchanged"])
        self.assertIn("0x1000000", self.out["skip"] or "")
        self.assertTrue(self.out["skip_left_memory"])

    def test_exemptions_validated(self):
        self.assertEqual(self.out["table"], {})
        self.assertIsNone(self.out["none"])
        self.assertTrue(all(e and "ALTFILL_EXEMPT" in e for e in self.out["errors"]), self.out["errors"])


class Evidence(unittest.TestCase):
    def outcome(self, name):
        return json.loads((EVIDENCE / name).read_text())

    def test_f1_and_prefix_c12_fail_in_altfill_pass(self):
        for name in ("f1-mut.json", "c12-pre.json"):
            r = self.outcome(name)
            self.assertEqual(r["outcome"], "behavior_failure", name)
            self.assertTrue(r.get("altfill_failure"), name)

    def test_current_sources_pass_with_altfill_cases(self):
        for name in ("f1-orig.json", "c12-cur.json"):
            r = self.outcome(name)
            self.assertEqual(r["outcome"], "accepted", name)
            self.assertEqual(r["altfill"]["cases"], r["cases"], name)


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
