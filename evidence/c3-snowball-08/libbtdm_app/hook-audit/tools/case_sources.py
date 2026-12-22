#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""Per-case sources of libbtdm_app fixture cases, in verify.py order: base (generic), searched
(btdm_cases), bttm, fixture (btdm_app_fixtures), world (btdm_world), extra (fuzz, twins).

    uv run --script case_sources.py OUT.json NAME...
"""
import json, sys, importlib.util
from pathlib import Path
ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "tools"))
import hook_audit
v = hook_audit.load_verify()
import targets, btdm_app_fixtures, btdm_world, bttm_cases
tag = []
depth = [0]
def wrap(mod, attr, label, pred=None):
    base = getattr(mod, attr)
    def w(*a, **k):
        gen = base(*a, **k)
        while True:
            depth[0] += 1
            try:
                item = next(gen)
            except StopIteration:
                return
            finally:
                depth[0] -= 1
            if depth[0] == 0:
                tag.append(label if pred is None else pred(a))
            yield item
    setattr(mod, attr, w)
wrap(targets, "searched_cases", None, pred=lambda a: "searched" if a[0] == "btdm_cases" else "searched:" + str(a[0]))
wrap(bttm_cases, "cases", "bttm"); wrap(btdm_app_fixtures, "cases", "fixture"); wrap(btdm_world, "iram_cases", "world")
out = {}
for name in sys.argv[2:]:
    tag.clear()
    # base cases: those yielded before any tagged generator; recompute by counting base_only list
    nbase = len(list(targets._cases_unlabelled(name, v.shared.ARENA, v.NVS, v.IC, v.case, base_only=True)))
    tag.clear()
    full = list(v.cases(name, v.shared.ARENA, v.NVS, v.IC, v.case))
    seq = ["base"] * nbase + list(tag)
    seq += ["extra"] * (len(full) - len(seq))
    out[name] = seq
Path(sys.argv[1]).write_text(json.dumps(out))
print(len(out))
