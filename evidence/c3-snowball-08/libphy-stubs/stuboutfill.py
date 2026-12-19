# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""libwapi stub audit, out-parameter dependence: grade one body with --case-edges while the stubs of
callees with pointer out-parameters fill the output with FILL (00, ff or rand) after the call,
unless an opt-in model already wrote it. usage: w47outfill.py NAME SOURCE OUTDIR FILL"""
import importlib.util, json, os, random, sys
name, source, outdir, fill = sys.argv[1:5]
os.makedirs(outdir, exist_ok=True)
sys.path.insert(0, "oracle/rv32")
spec = importlib.util.spec_from_file_location("verify_main", "oracle/rv32/verify.py")
vm = importlib.util.module_from_spec(spec); sys.modules["verify_main"] = vm; spec.loader.exec_module(vm)
import importlib as _il
w47 = _il.import_module(os.environ.get('STUB_MODULE', 'wave47_callbacks'))
from unicorn import riscv_const as rv
A = [rv.UC_RISCV_REG_A0 + i for i in range(8)]
def regs(cpu): return [cpu.reg_read(r) for r in A]
def small(n, default): return n if 0 < n <= 512 else default
# callee -> (buffer address, length) from the argument registers at the call
OUT = {
    "hexstr2bin": lambda a, cpu: (a[1], small(a[2], 16)),
    "key_derivation_hmac_sha256": lambda a, cpu: (a[4], small(a[5], 32)),
    "wapi_mk_mic.constprop.0.isra.0": lambda a, cpu: (a[3], 20),
    "wapi_sm_parse_wapi_ie": lambda a, cpu: (a[2], 28),
    "wapi_sm_set_header": lambda a, cpu: (a[0], 12),
    "wapi_put_be32": lambda a, cpu: (int.from_bytes(bytes(cpu.mem_read(a[0], 4)), "little"), 4),
    "sms4_crypt": lambda a, cpu: (a[1], 16),
    "sms4_key_expansion": lambda a, cpu: (a[1], 128),
    "wapi_sm_wpi_encrypt": lambda a, cpu: (a[4], small(a[2], 16)),
    "wapi_sm_wpi_crypt.part.0": lambda a, cpu: (a[4], small(a[2], 16)),
    "wifi_get_macaddr": lambda a, cpu: (a[1], 6),
    "wapi_sm_asue_challenge": lambda a, cpu: (a[0], small(a[1], 32)),
    # wave45 (libcoexist)
    "coex_core_event_duration_get": lambda a, cpu: (a[1], 4),
    "coex_core_pti_get": lambda a, cpu: (a[1], 1),
}
CUR = {"m": None, "i": None}; LOG = []; ORD = {}
# Optional OUTSPEC: {callee: {"aN": length}} (the retail stores through argument registers); each
# listed buffer is filled. Entries there replace OUT's single-buffer lambdas for those callees.
MULTI = {}
if os.environ.get("OUTSPEC"):
    for cb, regs_len in json.load(open(os.environ["OUTSPEC"])).items():
        MULTI[cb] = [(int(r[1:]), n) for r, n in regs_len.items()]
_init, _run, _observe = vm.Machine.__init__, vm.Machine.run, w47.observe
def init(self, *a, **k):
    self._c3_retail = bool(k.get("track")); _init(self, *a, **k)
def run(self, *a):
    if getattr(self, "_c3_retail", False) and len(a) >= 3:
        CUR["m"], CUR["i"] = self, a[2]
    return _run(self, *a)
def observe(machine, callback, arena, cpu, rv_mod):
    if callback in MULTI:
        a = regs(cpu)
        spots = []
        for reg, n in MULTI[callback]:
            try:
                spots.append((a[reg], n, bytes(cpu.mem_read(a[reg], n))))
            except Exception:
                pass
        result = _observe(machine, callback, arena, cpu, rv_mod)
        for k, (addr, n, before) in enumerate(spots):
            try:
                if bytes(cpu.mem_read(addr, n)) != before:
                    if machine is CUR["m"]: LOG.append((CUR["i"], callback, "model"))
                    continue
                key = (id(machine), CUR["i"], callback, k)
                ORD[key] = ORD.get(key, 0) + 1
                data = (b"\x00" * n if fill == "00" else b"\xff" * n if fill == "ff"
                        else random.Random(f"{name}:{CUR['i']}:{callback}:{k}:{ORD[key]}").randbytes(n))
                cpu.mem_write(addr, data)
                if machine is CUR["m"]: LOG.append((CUR["i"], callback, "filled"))
            except Exception as exc:
                if machine is CUR["m"]: LOG.append((CUR["i"], callback, f"unmapped {exc}"))
        return result
    spot = None
    if callback in OUT:
        a = regs(cpu)
        try:
            addr, n = OUT[callback](a, cpu)
            before = bytes(cpu.mem_read(addr, n)); spot = (addr, n, before)
        except Exception:
            spot = None
    result = _observe(machine, callback, arena, cpu, rv_mod)
    if spot:
        addr, n, before = spot
        try:
            if bytes(cpu.mem_read(addr, n)) == before:      # no opt-in model wrote it
                # The seed must not depend on the address: out-buffers on the stack sit at different
                # addresses in retail and candidate. Each machine counts its own calls per case.
                key = (id(machine), CUR["i"], callback)
                ORD[key] = ORD.get(key, 0) + 1
                data = (b"\x00" * n if fill == "00" else b"\xff" * n if fill == "ff"
                        else random.Random(f"{name}:{CUR['i']}:{callback}:{ORD[key]}").randbytes(n))
                cpu.mem_write(addr, data)                   # both machines get the same bytes
                if machine is CUR["m"]: LOG.append((CUR["i"], callback, "filled"))
            elif machine is CUR["m"]:
                LOG.append((CUR["i"], callback, "model"))
        except Exception as exc:
            if machine is CUR["m"]: LOG.append((CUR["i"], callback, f"unmapped {exc}"))
    return result
vm.Machine.__init__, vm.Machine.run, w47.observe = init, run, observe
safe = name.replace("/", "_")
sys.argv = ["verify.py", name, source, "--receipt", f"{outdir}/{safe}.{fill}.receipt.json",
            "--case-edges", f"{outdir}/{safe}.{fill}.edges.json"]
try:
    vm.main()
finally:
    json.dump(LOG, open(f"{outdir}/{safe}.{fill}.fills.json", "w"))
