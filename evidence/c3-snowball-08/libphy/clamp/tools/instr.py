# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Diagnostic patch for a COPY of the tree (never the checkout): with PHYCLAMP_LOG=PREFIX set, every
g_phyFuns slot-40 and slot-256 call and every get_iq_value call of a wave43/wave44 target appends one JSON
row [callee, target, case index, result == ROM/libphy value, ...] to PREFIX.<pid>, after all stubs, hooks
and models.  The ROM values: rom_get_data_sat(v, hi, lo), rom_abs_temp(v), and get_iq_value's two
signed fields of the word it is passed.

usage: python3 instr.py TREE_COPY"""
import sys, pathlib
root = pathlib.Path(sys.argv[1]) / "oracle/rv32"
v = root / "verify.py"; s = v.read_text()
s = s.replace("    def run(self, *args):\n", "    def run(self, *args):\n        self._case_index = args[2] if len(args) > 2 else None\n", 1)
v.write_text(s)
hook = '''
    import os as _os
    _p = _os.environ.get("PHYCLAMP_LOG")
    if _p and callback in ("phyfun_slot_40", "phyfun_slot_256", "get_iq_value"):
        import json as _j
        from unicorn import riscv_const as _rv
        def _s(x): x &= 0xFFFFFFFF; return x - (1 << 32) if x & 0x80000000 else x
        _got = _s(cpu.reg_read(_rv.UC_RISCV_REG_A0))
        if callback == "phyfun_slot_40":
            _v, _hi, _lo = _s(regs[0]), _s(regs[1]), _s(regs[2])
            _want = _hi if _v > _hi else (_lo if _v < _lo else _v)
            _rec = [_v, _hi, _lo, _got, _want]
        elif callback == "phyfun_slot_256":
            _want = _s(abs(_s(regs[0])) & 0xFFFFFFFF); _rec = [_s(regs[0]), _got, _want]
        else:
            _w, _m = regs[1] & 0xffff, regs[2]
            _f = (_w >> 6) & 0xff
            _i = (_f & 63) - (64 if _f & 32 else 0) if _m else (_f & 31) - (32 if _f & 16 else 0)
            _q = (_w & 63) - (64 if _w & 32 else 0)
            try:
                _b = bytes(cpu.mem_read(regs[0], 2)); _gi, _gq = [x - 256 if x > 127 else x for x in _b]
            except Exception:
                _gi = _gq = None
            _got, _want = [_gi, _gq], [_i, _q]; _rec = [_w, _m]
        with open(f"{_p}.{_os.getpid()}", "a") as _f:
            _f.write(_j.dumps([callback, getattr(machine, "name", None), getattr(machine, "_case_index", None), _got == _want, *_rec]) + "\\n")
'''
for fam in ("wave43_callbacks.py", "wave44_callbacks.py"):
    p = root / fam; s = p.read_text()
    a = "\n\n_HOOK_AREGS"
    assert s.count(a) == 1, fam
    # appended at the end of observe() (the last function before _HOOK_AREGS): final values
    s = s.replace(a, hook + a)
    p.write_text(s)
print("ok")
