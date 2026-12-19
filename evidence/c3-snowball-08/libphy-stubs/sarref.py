# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""sarref variant: also records, for get_sar_sig_ref, the input a0 and the int16s at a1/a2 before the
stub (the stub writes neither; the real callee writes both). Pilot step 3 (libwapi): grade one body with --case-edges while recording, per retail case, every
callback the body called and the RET-slot value the stub returned. Scratch analysis only.
usage: w47dyn.py NAME SOURCE OUTDIR"""
import importlib.util, json, os, struct, sys
name, source, outdir = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(outdir, exist_ok=True)
sys.path.insert(0, "oracle/rv32")
spec = importlib.util.spec_from_file_location("verify_main", "oracle/rv32/verify.py")
vm = importlib.util.module_from_spec(spec); sys.modules["verify_main"] = vm; spec.loader.exec_module(vm)
import importlib as _il
w47 = _il.import_module(os.environ["STUB_MODULE"])
CALLS = []; CUR = {"m": None, "i": None}
_init, _run, _observe = vm.Machine.__init__, vm.Machine.run, w47.observe
def init(self, *a, **k):
    self._c3_retail = bool(k.get("track"))
    _init(self, *a, **k)
def run(self, *a):
    if getattr(self, "_c3_retail", False) and len(a) >= 3:
        CUR["m"], CUR["i"] = self, a[2]
    return _run(self, *a)
def observe(machine, callback, arena, cpu, rv_mod):
    # Record what the stub actually returns: a0 after the stub (models may compute it or rewrite
    # the slot), not the slot's value before the call.
    extra = None
    if callback == "get_sar_sig_ref" and machine is CUR["m"]:
        a0, a1, a2 = (cpu.reg_read(getattr(rv_mod, f"UC_RISCV_REG_A{i}")) for i in range(3))
        extra = [a0, int.from_bytes(bytes(cpu.mem_read(a1, 2)), "little"), int.from_bytes(bytes(cpu.mem_read(a2, 2)), "little")]
    result = _observe(machine, callback, arena, cpu, rv_mod)
    if extra is not None:
        CALLS.append((CUR["i"], "SARREF", extra))
    if machine is CUR["m"]:
        CALLS.append((CUR["i"], callback, cpu.reg_read(rv_mod.UC_RISCV_REG_A0)))
    return result
vm.Machine.__init__, vm.Machine.run, w47.observe = init, run, observe
safe = name.replace("/", "_")
sys.argv = ["verify.py", name, source, "--receipt", f"{outdir}/{safe}.receipt.json", "--case-edges", f"{outdir}/{safe}.edges.json"]
try:
    vm.main()
finally:
    json.dump(CALLS, open(f"{outdir}/{safe}.calls.json", "w"))
