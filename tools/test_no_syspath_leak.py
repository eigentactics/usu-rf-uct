# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Importing a test module must not leave oracle/rv32 on sys.path or replace the stdlib
`queue` (rv32-capacity has its own queue.py, which then shadows the stdlib for every later test in
the same `unittest discover -s tools` run; this broke merge gates twice on 2026-11-30).

Each tools/test_*.py is imported in a fresh interpreter, with sys.path set up the way discover
sets it up (tools/ first), and the interpreter reports what changed.
"""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ANALYSIS = Path(__file__).resolve().parent
RV32_CAPACITY = ANALYSIS / "rv32-capacity"

_PROBE = r"""
import importlib, importlib.util, json, os, sys
analysis, name, cap = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, analysis)
real = lambda p: os.path.realpath(p) if p else p
def queue_origin():
    # What `import queue` gives now: the cached module if any, else what the path search finds.
    q = sys.modules.get("queue")
    if q is not None:
        return getattr(q, "__file__", None)
    spec = importlib.util.find_spec("queue")
    return spec.origin if spec else None
was_imported = "queue" in sys.modules
origin_before = queue_origin()
before = list(sys.path)
error = None
try:
    importlib.import_module(name)
except BaseException as exc:  # a module that fails to import is reported, not judged here
    error = "%s: %s" % (type(exc).__name__, exc)
origin_after = queue_origin()
print(json.dumps({
    "error": error,
    "added": [p for p in sys.path if p not in before],
    "cap_on_path": any(real(p) == real(cap) for p in sys.path),
    "queue_replaced": real(origin_after) != real(origin_before),
    "queue_before": origin_before,
    "queue_after": origin_after,
}))
"""


def probe(module_name):
    """Import one test module in a fresh interpreter; return the probe's report."""
    proc = subprocess.run(
        [sys.executable, "-B", "-c", _PROBE, str(ANALYSIS), module_name, str(RV32_CAPACITY)],
        cwd=ANALYSIS.parent, capture_output=True, text=True, timeout=300,
        env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    lines = [l for l in proc.stdout.splitlines() if l.startswith("{")]
    if not lines:
        return {"error": "probe produced no report (rc=%d): %s" % (proc.returncode, proc.stderr[-500:]),
                "added": [], "cap_on_path": False, "queue_replaced": False}
    return json.loads(lines[-1])


def leaks(report):
    return report["cap_on_path"] or report["queue_replaced"]


def test_modules():
    return sorted(p.stem for p in ANALYSIS.glob("test_*.py") if p.stem != Path(__file__).stem)


class NoSysPathLeak(unittest.TestCase):
    def test_no_test_module_leaks_rv32_capacity_or_queue(self):
        leaking = {}
        for name in test_modules():
            report = probe(name)
            if leaks(report):
                leaking[name] = report
        self.assertEqual(leaking, {}, "test modules leak rv32-capacity onto sys.path or replace "
                         "sys.modules['queue']; load helpers by path and restore both (see "
                         "test_case_exemptions.py)")

    def test_this_run_is_clean_so_far(self):
        # The import probe misses a leak made while tests run (flash_slot_audit.slot_maps()
        # inserts rv32-capacity at call time). Under `discover` every module sorted before this
        # one has run its tests in this process by now, so check the live state too.
        import importlib.util
        cap = os.path.realpath(RV32_CAPACITY)
        self.assertNotIn(cap, [os.path.realpath(p) for p in sys.path if p])
        q = sys.modules.get("queue")
        origin = getattr(q, "__file__", None) if q else importlib.util.find_spec("queue").origin
        self.assertNotEqual(os.path.dirname(os.path.realpath(origin)), cap)

    def test_probe_catches_a_leak(self):
        # Negative control: a module that does the forbidden thing is reported.
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            mod = Path(tmp) / "leaky_probe_mod.py"
            mod.write_text("import sys\nsys.path.insert(0, %r)\nsys.modules.pop('queue', None)\n"
                           "import queue\n" % str(RV32_CAPACITY))
            proc = subprocess.run(
                [sys.executable, "-B", "-c", _PROBE, tmp, "leaky_probe_mod", str(RV32_CAPACITY)],
                capture_output=True, text=True, timeout=60)
            report = json.loads(proc.stdout.splitlines()[-1])
        self.assertTrue(report["cap_on_path"])
        self.assertTrue(report["queue_replaced"])


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--report":
        for name in test_modules():
            r = probe(name)
            flag = "LEAK" if leaks(r) else ("ERR " if r["error"] else "ok  ")
            print(flag, name, "" if not leaks(r) and not r["error"] else json.dumps(r))
    else:
        unittest.main()
