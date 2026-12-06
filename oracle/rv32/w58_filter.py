#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Drop wave58_cases.json entries on which the pinned retail body faults or does not return.

A hand-built case can drive retail into a NULL store (for example a key buffer whose
malloc() the script failed); such a case is outside the function's domain and the verifier
would report it as an infrastructure failure. Only retail is run.

    uv run ... python -B oracle/rv32/w58_filter.py [NAME ...]
"""
import importlib.util
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
_spec = importlib.util.spec_from_file_location("rv32verify", HERE / "verify.py")
V = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(V)
shared = V.shared
import targets as T  # noqa: E402
from w58_merge import PATH, dump  # noqa: E402

data = json.loads(PATH.read_text())
names = sys.argv[1:] or sorted(data)
removed = 0
for name in names:
    with tempfile.TemporaryDirectory() as work:
        code, err = V.build(Path(work), name, None)
        if code:
            print(name, "build failed", err[:200])
            continue
        m = V.Machine(Path(work) / "retail.elf", name)
        all_cases = list(T.cases(name, shared.ARENA, V.NVS, V.IC, V.case))
        n_generic = len(all_cases) - len(data[name])
        keep = []
        for k, extra in enumerate(data[name]):
            index = n_generic + k
            args, mem = all_cases[index]
            try:
                m.run(args, mem, index)
                keep.append(extra)
            except (ValueError, shared.uc.UcError) as exc:
                removed += 1
                print(name, "drop case", k, str(exc)[:80])
        data[name] = keep
PATH.write_text(dump({k: v for k, v in data.items() if v}))
print("removed", removed)
