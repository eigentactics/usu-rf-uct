# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""For coex_core_lock / coex_core_unlock.isra.0: each case's OUTP value (woken), semaphore result and
ISR flag, read from the case memory as the oracle generates it."""
import importlib.util, json, os, struct, sys
sys.path.insert(0, os.path.abspath("oracle/rv32")); os.chdir("oracle/rv32")
spec = importlib.util.spec_from_file_location("verify_main", "verify.py")
vm = importlib.util.module_from_spec(spec); sys.modules["verify_main"] = vm; spec.loader.exec_module(vm)
import verify as shared, domain_label, wave45_callbacks as w45
out = {}
for name, slot in (("coex_core_lock", "coa_slot_16"), ("coex_core_unlock.isra.0", "coa_slot_20")):
    rows = []
    for i, (args, mem) in enumerate(vm.cases(name, shared.ARENA, vm.NVS, vm.IC, vm.case)):
        m = bytes(mem); u = lambda off: struct.unpack_from("<I", m, off)[0]
        outp = None
        if u(w45.OUT_OFFSET) == w45.OUT_MAGIC:
            for s in range(w45.OUT_SLOTS):
                idx, val = struct.unpack_from("<II", m, w45.OUT_OFFSET + 4 + s * 8)
                if idx == w45.CALLBACKS.index(slot): outp = val
        rows.append({"case": i, "beyond": domain_label.reason_of(mem), "woken": outp,
                     "isr": u(w45.RET_MAP["coa_slot_32"] - shared.ARENA), "sem_ret": u(w45.RET_MAP[slot] - shared.ARENA)})
    out[name] = rows
json.dump(out, open(sys.argv[1], "w"), indent=1)
