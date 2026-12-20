# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""The wave49 re-entrant log-hook fixture (wave49_callbacks.LOG_HOOK_TARGETS; C3 snowball 07,
coordinator approval 2026-12-19) cannot pass vacuously:
- a case without a hook runs with no hook state and no freed ranges;
- each stored hook case applies its hook (the run reaches the hooked _log_write) and ends as stored:
  the stop-only cases fault where the stored fault_at says, the others return;
- a planted read after free faults: a stop+start case whose hook also marks the g_config_data word
  freed (the body reloads the table pointer after the hook) stops with "use after free";
- a planted freed range nothing reads leaves the run unchanged.
Needs uv, ESP-IDF's toolchain and the generated oracle tables."""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import json
import os
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RV = ROOT / "oracle/rv32"

CHECK = r"""
import sys, json, tempfile, importlib.util
from pathlib import Path
sys.path.insert(0, sys.argv[1])
_spec = importlib.util.spec_from_file_location("rv32_verify", Path(sys.argv[1]) / "verify.py")
V = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(V)
import targets as T, wave49_callbacks as W
name = "sc_recv_callback_broadcast"
A = V.shared.ARENA
d = Path(tempfile.mkdtemp())
code, err = V.build(d, name, None)
assert not code, err
m = V.Machine(d / "retail.elf", name)
stored = json.loads((Path(sys.argv[1]) / "sc_chains" / f"{name}.json").read_text())["cases"]
cases = list(T.cases(name, A, V.NVS, V.IC, V.case))
hooked = [(a, mem) for a, mem in cases if getattr(mem, "log_hook", None)]
plain = [(a, mem) for a, mem in cases if not getattr(mem, "log_hook", None)]
out = {"plain": 0, "plain_bad": [], "hooked": [], "planted": None, "inert": None}
for a, mem in plain:
    m.run(a, mem, 0)
    if m._w49_hook is not None or m._w49_uaf_hooks or m._w49_uaf is not None:
        out["plain_bad"].append(len(out["plain_bad"]))
    out["plain"] += 1
def where(m):
    if not m.fault_at:
        return None
    pc = m.fault_at[2]
    return pc
for (a, mem), c in zip(hooked, [c for c in stored if "log_hook" in c]):
    try:
        r = m.run(a, mem, 0)
        res = "ret"
    except ValueError as e:
        res = "error: " + str(e)[:60]
    out["hooked"].append([c.get("fault_at"), res, m._w49_log_n >= c["log_hook"]["ordinal"],
                          bool(m.fault_at), len(m._w49_uaf_hooks)])
# planted read after free: a stop+start case that returns normally
base = next((a, mem) for (a, mem), c in zip(hooked, [c for c in stored if "log_hook" in c])
            if c["log_hook"]["action"] == "stop+start" and "fault_at" not in c)
g = W.LAYOUT["g_config_data"][1]
def planted(extra):
    mem = T.CaseMemory(bytes(base[1]))
    h = dict(base[1].log_hook)
    h["freed"] = list(h["freed"]) + [extra]
    mem.log_hook = h
    try:
        m.run(base[0], mem, 0)
        return "ret"
    except ValueError as e:
        return str(e)[:40]
out["planted"] = planted((g, g + 4))
out["inert"] = planted((0x3ff0, 0x3ff4))   # arena bytes nothing reads
print(json.dumps(out))
"""


@unittest.skipUnless(shutil.which("uv") and os.environ.get("IDF_PATH") and (RV / "calleeargs_live.json").is_file(),
                     "needs uv, ESP-IDF and the generated oracle tables")
class LogHook(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = subprocess.run(["uv", "run", "-q", "--no-project", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4",
                            "python", "-B", "-c", CHECK, str(RV)], capture_output=True, text=True, cwd=ROOT)
        if p.returncode:
            raise AssertionError(p.stderr[-3000:])
        cls.out = json.loads(p.stdout.strip().splitlines()[-1])

    def test_no_hook_no_state(self):
        self.assertGreater(self.out["plain"], 50)
        self.assertEqual(self.out["plain_bad"], [])

    def test_hooks_apply_and_end_as_stored(self):
        self.assertGreater(len(self.out["hooked"]), 0)
        for fault_at, res, reached, faulted, freed_hooks in self.out["hooked"]:
            with self.subTest(fault_at=fault_at):
                self.assertTrue(reached)
                self.assertEqual(res, "ret")
                self.assertEqual(faulted, fault_at is not None)
                self.assertGreater(freed_hooks, 0)

    def test_planted_read_after_free_faults(self):
        self.assertTrue(self.out["planted"].startswith("use after free"), self.out["planted"])

    def test_planted_range_nothing_reads_is_inert(self):
        self.assertEqual(self.out["inert"], "ret")


_needs.apply(globals())
