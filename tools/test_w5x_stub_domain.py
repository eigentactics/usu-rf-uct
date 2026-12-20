# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""libmesh domain screen (i): stub results must be ones the real callee returns (targets._w5x_stub_domain).

- A case whose RET_MAP slot holds a value outside a checked callee's exact set is labelled
  beyond domain, naming the callee and value.
- It gets an in-domain twin, but only when every out-of-set callee is twinnable. A callee is not
  twinnable when its result is coupled to a side effect (it stores through an argument pointer or
  into a global, transitively), or when the body calls it inside a loop (an iterator: the per-call
  sequence matters). Setting only the return would not be a real callee outcome then
  (coordinator, 2026-12-19; the mesh_xon_task_main / xon_task_main and esp_mesh_scan_done_vote
  twins).
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import json
import os
from pathlib import Path
import shutil
import subprocess
import unittest

import syspath_guard

with syspath_guard.rv32_capacity():
    import domain_label
    import targets
    try:  # the callback modules import unicorn; without it, TwinsUnderUv reruns Twins with it
        import wave50_callbacks
        import wave51_callbacks
        HAVE_UNICORN = True
    except ImportError:
        HAVE_UNICORN = False

setUpModule = syspath_guard.enter
tearDownModule = syspath_guard.leave

RV32 = Path(__file__).resolve().parent / "rv32-capacity"
CALLERS = json.loads((RV32 / "w5x_stub_callers.json").read_text())
EXACT = json.loads((RV32 / "w5x_stub_returns.json").read_text())["exact"]
COUPLING = json.loads((RV32 / "w5x_stub_coupling.json").read_text())
MODULES = {"wave50": wave50_callbacks, "wave51": wave51_callbacks} if HAVE_UNICORN else {}


def checked(name):
    module = MODULES[targets.TARGETS[name][3]]
    return {cb for cb, used in CALLERS.get(name, {}).items() if used and cb in EXACT and cb in module.RET_MAP}


def untwinnable(name):
    return set(COUPLING["coupled"]) | set(COUPLING["in_loop"].get(name, []))


def run_one(name, cb, value):
    """Label one case whose `cb` slot holds `value` and every other checked slot a real result."""
    module = MODULES[targets.TARGETS[name][3]]
    arena = min(module.RET_MAP.values())
    mem = bytearray(max(module.RET_MAP.values()) - arena + 4)
    for other in checked(name):
        off = module.RET_MAP[other] - arena
        mem[off:off + 4] = min(EXACT[other]).to_bytes(4, "little")
    off = module.RET_MAP[cb] - arena
    mem[off:off + 4] = value.to_bytes(4, "little")
    stub = targets._w5x_stub_domain(name, arena, targets.TARGETS[name][3])
    _, out = stub(((), bytes(mem)))
    return out, list(stub.twins), off


def out_of_set(cb):
    real = set(EXACT[cb])
    return next(v for v in (0x5a5a5a5a, 0x1234, 7, 3) if v not in real)


def find(pred):
    for name in sorted(CALLERS):
        if name not in targets.TARGETS or targets.TARGETS[name][3] not in MODULES:
            continue
        for cb in sorted(checked(name)):
            if pred(name, cb):
                return name, cb
    raise unittest.SkipTest("no such body/callee pair in the tables")


class CouplingTable(unittest.TestCase):
    def test_reported_cases(self):
        self.assertIn("xon_task_main", COUPLING["coupled"])
        self.assertIn("esp_wifi_scan_get_cur_ap_info", COUPLING["in_loop"]["esp_mesh_scan_done_vote"])
        self.assertIn("esp_wifi_scan_get_cur_ap_record", COUPLING["in_loop"]["esp_mesh_scan_done_vote"])

    def test_in_loop_callees_are_called_by_that_body(self):
        for body, callees in COUPLING["in_loop"].items():
            self.assertTrue(set(callees) <= set(CALLERS.get(body, {})), body)


@unittest.skipUnless(HAVE_UNICORN, "unicorn not importable here (TwinsUnderUv runs these with it)")
class Twins(unittest.TestCase):
    def test_twinnable_callee_labels_and_twins(self):
        name, cb = find(lambda n, c: c not in untwinnable(n))
        out, twins, off = run_one(name, cb, out_of_set(cb))
        self.assertIn(cb, domain_label.reason_of(out))
        self.assertEqual(len(twins), 1)
        twin = twins[0][1]
        self.assertIsNone(domain_label.reason_of(twin))
        self.assertIn(int.from_bytes(twin[off:off + 4], "little"), EXACT[cb])

    def test_coupled_callee_labels_without_twin(self):
        name, cb = find(lambda n, c: c in COUPLING["coupled"])
        out, twins, _ = run_one(name, cb, out_of_set(cb))
        self.assertIn(cb, domain_label.reason_of(out))
        self.assertEqual(twins, [])

    def test_iterator_callee_labels_without_twin(self):
        name, cb = find(lambda n, c: c in COUPLING["in_loop"].get(n, []) and c not in COUPLING["coupled"])
        out, twins, _ = run_one(name, cb, out_of_set(cb))
        self.assertIn(cb, domain_label.reason_of(out))
        self.assertEqual(twins, [])

    def test_in_set_value_is_untouched(self):
        name, cb = find(lambda n, c: True)
        out, twins, _ = run_one(name, cb, min(EXACT[cb]))
        self.assertIsNone(domain_label.reason_of(out))
        self.assertEqual(twins, [])


@unittest.skipIf(HAVE_UNICORN, "Twins ran in this process")
class TwinsUnderUv(unittest.TestCase):
    def test_twins_with_pinned_unicorn(self):
        uv = shutil.which("uv")
        if not uv:
            self.skipTest("needs uv (pinned unicorn) or unicorn importable")
        here = Path(__file__).resolve().parent
        p = subprocess.run([uv, "run", "-q", "--no-project", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4",
                            "python", "-B", "-m", "unittest", "test_w5x_stub_domain.Twins"],
                           cwd=here, capture_output=True, text=True, timeout=900,
                           env=dict(os.environ, PYTHONPATH=os.pathsep.join(filter(None, [str(here), os.environ.get("PYTHONPATH")]))))
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        self.assertIn("Ran 4 tests", p.stderr)
        self.assertNotIn("skipped", p.stderr)


if __name__ == "__main__":
    unittest.main()
