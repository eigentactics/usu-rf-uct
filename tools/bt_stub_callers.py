#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""BT domain screen (i), input: the stub callees each libbtdm_app body's retail runs call (bt-audit).

libbtdm_app bodies reach most callees through ROM function tables (r_ip_funcs_p and the like), so a
relocation scan (tools/mesh_stub_callers.py) cannot list them. This tool runs oracle/rv32/verify.py's
retail preflight in-process (verify.py unchanged) and records every family stub that a tracked,
unmutated retail run calls, over all of the body's cases. A callee that no case calls cannot deliver
a value to any case, so the list is complete for the screen. For each callee it also records the
most calls any one run made: a callee called more than once per run gets no twin (its per-call
sequence matters, the libmesh in-loop rule). The screen keeps only the callees with an exact result
set (btdm_stub_returns.json).

    uv run --script tools/bt_stub_callers.py OUT.json NAME...
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import hook_audit  # noqa: E402  (load_verify only)

SEEN = {}


def main():
    out, names = Path(sys.argv[1]), sys.argv[2:]
    verify = hook_audit.load_verify()
    shared = verify.shared
    base_init = shared.Machine.__init__

    def init(self, path, target, track=False, mutate=False, *a, **k):
        base_init(self, path, target, track, mutate, *a, **k)
        self._sc_track = bool(track) and not mutate
    shared.Machine.__init__ = init
    base_run = shared.Machine.run

    def run(self, args, memory, index):
        self._sc_count = {}
        try:
            return base_run(self, args, memory, index)
        finally:
            if getattr(self, "_sc_track", False):
                seen = SEEN.setdefault(self.name, {})
                for cb, n in self._sc_count.items():
                    seen[cb] = max(seen.get(cb, 0), n)
    shared.Machine.run = run
    for w in ("wave53", "wave54", "wave55", "wave56", "wave57"):
        module = __import__(f"{w}_callbacks")
        base = module.observe

        def observe(machine, callback, arena, cpu, rv_mod, _base=base):
            if getattr(machine, "_sc_track", False):
                counts = machine.__dict__.setdefault("_sc_count", {})
                counts[callback] = counts.get(callback, 0) + 1
            return _base(machine, callback, arena, cpu, rv_mod)
        module.observe = observe
    for name in names:
        sys.argv = ["verify.py", name]
        try:
            verify.main()
        except SystemExit:
            pass
    out.write_text(json.dumps({k: dict(sorted(v.items())) for k, v in sorted(SEEN.items()) if v}, indent=1) + "\n")
    print(len(SEEN), "bodies")


if __name__ == "__main__":
    main()
