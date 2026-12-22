# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Diagnostic patch for a COPY of the tree (never the checkout): with PHYSLOT_PERTURB="cb=value,..." set,
those callbacks' results are forced to the value at the end of observe() (after stubs, hooks and
models).  The per-slot scan (perturbation-scan.json) ran regress.py once per slot and value.

usage: python3 perturb.py TREE_COPY"""
import sys, pathlib
root = pathlib.Path(sys.argv[1]) / "oracle/rv32"
hook = '''
    import os as _os2
    _pp = _os2.environ.get("PHYSLOT_PERTURB")
    if _pp:
        for _kv in _pp.split(","):
            _k, _v = _kv.split("=")
            if callback == _k:
                cpu.reg_write(rv.UC_RISCV_REG_A0, int(_v, 0) & 0xFFFFFFFF)
'''
for fam in ("wave43_callbacks.py", "wave44_callbacks.py"):
    p = root / fam; s = p.read_text()
    a = "\n\n_HOOK_AREGS"
    assert s.count(a) == 1
    s = s.replace(a, hook + a); p.write_text(s)
print("ok")
