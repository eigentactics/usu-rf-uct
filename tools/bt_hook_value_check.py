#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""libbtdm_app hook value check (bt-audit, 2026-12-21): are the values a fixture hook writes ones
the retail callee writes in that case's state? (The 12-19 synthetic-output rule, as
evidence/c3-snowball-08/libnet80211/hook-audit/VALUE-AUDIT.md applied it to libnet80211.)

It runs oracle/rv32/verify.py's retail preflight in-process (verify.py unchanged) and wraps the
libbtdm_app hook entry points: btdm_app_fixtures.after_call, and the wave54/wave55 observers for
the two callees whose world/stub effects write out-parameters. For each tracked, unmutated
retail run it records, per hooked call, what the hook delivered and what the retail callee
would deliver from the same memory, using these models of the retail callees (read from the
pinned mask ROM, rev3, and the pinned archive; no disassembly is stored):

  ip_slot_1196  r_llm_activity_free_get(&id): *id = 0, then the first index i < cfg[13]
                (r_sdk_config_get_opts()->ble_max_act) whose activity p_llm_env->act[i]+64 (68-byte
                entries at p_llm_env+8) is 0; returns 0 with *id = i, else 7 with *id = cfg[13].
  lld_priv_rpa_res(rpa, target, &ral): on a match returns non-zero and stores
                ral = 0x0c60 + 52 k, k < 10 (lld.o); otherwise returns 0 and stores nothing.
  ip_slot_432   r_lld_adv_ext_pkt_prepare(..., &rem): *rem -= min(*rem, 254 - hdr) when *rem != 0;
                hdr (the extended header length) is at most 63, so *rem <= 191 always gives 0.
  ip_slot_1940  r_lld_per_adv_dynamic_pti_get(act, out): out[0..8] from the coexistence PTI
                configuration (bt_rf_coex_cfg_p->[56]); bytes 9.. are never written.
  mod_slot_480  r_bt_rma_get_ant_by_act(act, x, &tx, &rx): with no matching rule, tx/rx =
                cfg[28]/cfg[29] (txant_dft/rxant_dft), which esp_bt_controller_init does not
                validate: any byte (12-21 ruling R1).

    uv run --script tools/bt_hook_value_check.py NAME... --out FILE.json
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import hook_audit  # noqa: E402  (load_verify only)

ARENA = 0x400000
RAL = {0x0c60 + 52 * k for k in range(10)}
CUR = {"case": None, "machine": None}
OUT = []


def u8(cpu, a):
    return bytes(cpu.mem_read(a, 1))[0]


def u16(cpu, a):
    return int.from_bytes(bytes(cpu.mem_read(a, 2)), "little")


def u32(cpu, a):
    return int.from_bytes(bytes(cpu.mem_read(a, 4)), "little")


def p_llm_env_slot(name):
    import btdm_app_fixtures
    mod = btdm_app_fixtures.module(name)
    seen = [mod] + [v for v in vars(mod).values() if type(v) is type(mod)] if mod else []
    for m in seen:
        if hasattr(m, "P_LLM_ENV"):
            return ARENA + m.P_LLM_ENV
    return None


def free_get_expected(machine, cpu):
    model = getattr(machine, "ret_by_cb", None) or {}
    cfg = model.get("plf_slot_56")
    slot = p_llm_env_slot(machine.name)
    if cfg is None or slot is None:
        return None, "no modelled config or p_llm_env"
    try:
        nb = u8(cpu, cfg + 13)
        table = u32(cpu, u32(cpu, slot) + 8)
        for i in range(nb):
            if u8(cpu, table + 68 * i + 64) == 0:
                return (0, i), None
        return (7, nb), None
    except Exception as exc:  # unmapped: retail would fault before answering
        return None, f"unmapped ({exc})"


def record(kind, **row):
    OUT.append(dict(body=CUR["machine"].name, case=CUR["case"], callee=kind, **row))


def install(verify):
    shared = verify.shared
    import btdm_app_fixtures
    import wave54_callbacks
    import wave55_callbacks
    rv = shared.rv

    base_run = shared.Machine.run

    def run(self, args, memory, index):
        tracked = getattr(self, "_vc_track", False)
        if tracked:
            CUR["case"], CUR["machine"] = index, self
        try:
            return base_run(self, args, memory, index)
        finally:
            if tracked:
                CUR["case"] = CUR["machine"] = None
    shared.Machine.run = run

    base_init = shared.Machine.__init__

    def init(self, path, target, track=False, mutate=False, *a, **k):
        base_init(self, path, target, track, mutate, *a, **k)
        self._vc_track = bool(track) and not mutate
    shared.Machine.__init__ = init

    base_after = btdm_app_fixtures.after_call

    def after_call(machine, callback, cpu, rv_, pre):
        active = CUR["machine"] is machine
        regs = pre[1] if pre else None
        if active and callback == "ip_slot_1196" and regs:
            before = u8(cpu, regs[0])
            expected, why = free_get_expected(machine, cpu)   # from the state the callee sees
            base_after(machine, callback, cpu, rv_, pre)
            ret = cpu.reg_read(rv.UC_RISCV_REG_A0)           # what the body receives (stub, then hook)
            after = u8(cpu, regs[0])
            ok = expected is not None and ret == expected[0] and (ret != 0 or after == expected[1])
            record(callback, delivered=[ret, after], before=before, expected=expected, why=why,
                   consistent=ok, written=after != before)
            return
        if active and callback == "lld_priv_rpa_res" and regs:
            base_after(machine, callback, cpu, rv_, pre)
            ret = cpu.reg_read(rv.UC_RISCV_REG_A0)
            value = u16(cpu, regs[2]) if ret else None
            record(callback, delivered=[ret, value], consistent=(not ret) or value in RAL)
            return
        if active and callback == "mod_slot_480" and regs:
            base_after(machine, callback, cpu, rv_, pre)
            record(callback, delivered=[u8(cpu, regs[2]), u8(cpu, regs[3])], consistent=True,
                   why="txant_dft/rxant_dft: any byte (R1)")
            return
        base_after(machine, callback, cpu, rv_, pre)
    btdm_app_fixtures.after_call = after_call

    def wrap_observe(module, callee):
        base = module.observe

        def observe(machine, callback, arena, cpu, rv_mod):
            if CUR["machine"] is not machine or callback != callee:
                return base(machine, callback, arena, cpu, rv_mod)
            a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
            sp = cpu.reg_read(rv.UC_RISCV_REG_SP)
            if callee == "ip_slot_432":
                rem_ptr = u32(cpu, sp + 16)
                rem = u16(cpu, rem_ptr) if 0x400000 <= rem_ptr < 0x900000 else None
                result = base(machine, callback, arena, cpu, rv_mod)
                after = u16(cpu, rem_ptr) if rem is not None else None
                ok = rem is not None and (after == rem or (after == 0 and rem <= 191))
                record(callee, delivered=[cpu.reg_read(rv.UC_RISCV_REG_A0), after], before=rem, consistent=ok,
                       why=None if ok else "*rem cleared from a length retail may only reduce")
                return result
            before = bytes(cpu.mem_read(a1, 16))
            result = base(machine, callback, arena, cpu, rv_mod)
            after = bytes(cpu.mem_read(a1, 16))
            if after != before:
                beyond = [i for i in range(9, 16) if after[i] != before[i]]
                record(callee, delivered=after.hex(), before=before.hex(), consistent=False,
                       why=("writes bytes retail never writes: " + str(beyond)) if beyond else
                       "PTI configuration values: the bt_rf_coex_cfg_p table writers are not censused")
            return result
        module.observe = observe
    wrap_observe(wave54_callbacks, "ip_slot_432")
    wrap_observe(wave55_callbacks, "ip_slot_1940")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="+")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    verify = hook_audit.load_verify()
    install(verify)
    for name in a.names:
        sys.argv = ["verify.py", name]
        try:
            verify.main()
        except SystemExit:
            pass
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(OUT, indent=1) + "\n")
    bad = [r for r in OUT if not r["consistent"]]
    print(f"{len(OUT)} hooked calls, {len(bad)} inconsistent, in "
          f"{len({(r['body'], r['case']) for r in bad})} cases")


if __name__ == "__main__":
    main()
