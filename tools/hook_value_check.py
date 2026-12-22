#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""Hook value check (the 2026-12-19 synthetic-output rule) for stubbed callees with a closed
retail model. Companion to tools/hook_audit.py.

verify.py's retail preflight runs in-process, unchanged. The tool wraps the family observer
that handles each callee below. At every call it computes what the retail callee would return
and write on the memory and arguments of that call, then compares that with what the fixture
hook did. Each mismatch is reported with its case index.

  scan_parse_owe_opclass_chan (scan_beacon family): retail scan_parse_owe_opclass_chan.
      constprop.0.isra.0. Needs g_wifi_nvs->+1045 and an element longer than 10 bytes; reads
      the SSID length at +12; the remaining-length cases 1 (no write, 0), 2 (writes the two
      bytes after the SSID, 1) and anything else (writes 0, 0, 1).
  The same model checks wave22's asm stub, which returns its OWE_OPCL_RET word and stores
      only *a2 = 6.
  chm_set_snd_chan (wave24): retail chm_set_snd_chan writes primary+1 = 2 when channel > min+3,
      else 1 when channel < max-3 and channel < 10, else 0 (channel 14: always 0), where (min, max)
      is (1, 14) under the auto country policy and (schan, schan+nchan-1) of the stored country
      otherwise. A fixture value is a mismatch only when no stored country gives it: schan and nchan
      run over 1..14, a superset of what esp_wifi_set_country accepts (schan+nchan <= 15) and what
      wifi_nvs_load leaves (wifi_nvs_validate_country resets the country unless schan and nchan
      are 1..14 and the policy is 0 or 1).

Digests are targets.case_digest (arguments, memory, extras) of the unlabelled case stream, the key
oracle/rv32/domain_overrides.json checks.

    uv run --script tools/hook_value_check.py NAME... --out DIR
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hook_audit  # noqa: E402

CURRENT = {"case": None, "name": None}
FINDINGS = []
DIGESTS = {}  # case index -> targets.case_digest of the unlabelled case (twins have none)


def u8(cpu, a):
    return cpu.mem_read(a, 1)[0]


def u32(cpu, a):
    return int.from_bytes(cpu.mem_read(a, 4), "little")


def owe_model(cpu, ie, nvs_ptr_addr):
    nvs = u32(cpu, nvs_ptr_addr)
    if not u8(cpu, nvs + 1045) or not ie:
        return 0, None
    n = u8(cpu, ie + 1)
    if n <= 10:
        return 0, None
    ssid = u8(cpu, ie + 12)
    if n <= ssid + 10:
        return 0, None
    rem = n - 11 - ssid
    if rem == 1:
        return 0, None
    if rem == 2:
        return 1, (u8(cpu, ie + ssid + 13), u8(cpu, ie + ssid + 14))
    return 1, (0, 0)


def snd_mode(chan, lo, hi):
    """Retail chm_get_snd_chan_mode then chm_set_snd_chan: the byte written to primary+1."""
    if chan == 14:
        return 0
    mode = (1 if (chan < hi - 3 and chan < 10) else 0) | (2 if chan > lo + 3 else 0)
    return 2 if mode & 2 else mode & 1


def snd_values(chan):
    out = {snd_mode(chan, 1, 14)}                     # auto policy: ieee80211_regdomain_min/max_chan
    for schan in range(1, 15):
        for nchan in range(1, 15):
            out.add(snd_mode(chan, schan, (schan + nchan - 1) & 0xFF))
    return out


def install(verify):
    import scan_beacon_callbacks as sb
    import wave24_callbacks as w24
    rv = verify.shared.rv
    nvs_ptr = verify.NVS_PTR
    base_sb = sb.observe

    def sb_observe(machine, name, cpu):
        if name != "scan_parse_owe_opclass_chan" or CURRENT["case"] is None:
            return base_sb(machine, name, cpu)
        a = [cpu.reg_read(rv.UC_RISCV_REG_A0 + i) for i in range(3)]
        want_ret, want_vals = owe_model(cpu, a[0], nvs_ptr)
        before = (u8(cpu, a[1]), u8(cpu, a[2])) if a[1] and a[2] else None
        out = base_sb(machine, name, cpu)
        got_ret = cpu.reg_read(rv.UC_RISCV_REG_A0)
        after = (u8(cpu, a[1]), u8(cpu, a[2])) if a[1] and a[2] else None
        ok = bool(got_ret) == bool(want_ret) and (after == (want_vals if want_vals is not None else before))
        if not ok:
            FINDINGS.append({"case": CURRENT["case"], "callee": name, "model": [want_ret, want_vals],
                             "fixture": [got_ret, after]})
        return out
    sb.observe = sb_observe

    base_24 = w24.observe

    def w24_observe(machine, name, arena, cpu, rv_):
        if name != "chm_set_snd_chan" or CURRENT["case"] is None:
            return base_24(machine, name, arena, cpu, rv_)
        a0 = cpu.reg_read(rv_.UC_RISCV_REG_A0)
        out = base_24(machine, name, arena, cpu, rv_)
        if a0:
            chan, got = u8(cpu, a0), u8(cpu, a0 + 1)
            allowed = snd_values(chan)
            if got not in allowed:
                FINDINGS.append({"case": CURRENT["case"], "callee": name, "channel": chan,
                                 "model": sorted(allowed), "fixture": got})
        return out
    w24.observe = w24_observe

    import wave22_callbacks as w22
    base_22 = w22.observe

    def w22_observe(machine, name, arena, cpu, rv_):
        # wave22's stub (asm) for scan_parse_owe_opclass_chan returns the OWE_OPCL_RET word and, when
        # it is non-zero, stores 6 to *a2 and leaves *a1 alone. Compare that with the retail model.
        if name == "scan_parse_owe_opclass_chan" and CURRENT["case"] is not None:
            a = [cpu.reg_read(rv_.UC_RISCV_REG_A0 + i) for i in range(3)]
            want_ret, want_vals = owe_model(cpu, a[0], nvs_ptr)
            stub_ret = int.from_bytes(cpu.mem_read(w22.OWE_OPCL_RET, 4), "little")
            cur = (u8(cpu, a[1]), u8(cpu, a[2])) if a[1] and a[2] else None
            stub_vals = (cur[0], 6) if (stub_ret and cur) else cur
            want = want_vals if want_vals is not None else cur
            if bool(stub_ret) != bool(want_ret) or stub_vals != want:
                FINDINGS.append({"case": CURRENT["case"], "callee": name, "model": [want_ret, want],
                                 "fixture": [stub_ret, stub_vals]})
        return base_22(machine, name, arena, cpu, rv_)
    w22.observe = w22_observe

    shared = verify.shared
    base_run = shared.Machine.run

    def run(self, args, memory, index):
        if not getattr(self, "_audit", False):
            return base_run(self, args, memory, index)
        CURRENT["case"] = index
        try:
            return base_run(self, args, memory, index)
        finally:
            CURRENT["case"] = None
    shared.Machine.run = run


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="+")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    verify = hook_audit.load_verify()
    hook_audit.install(verify)   # marks the audited (tracked, unmutated) retail machines
    install(verify)
    for name in a.names:
        FINDINGS.clear()
        DIGESTS.clear()
        import targets
        DIGESTS.update({i: targets.case_digest(args, memory) for i, (args, memory) in enumerate(
            targets._cases_unlabelled(name, verify.shared.ARENA, verify.NVS, verify.IC, verify.case))})
        receipt = a.out / f"{name}.receipt.json"
        sys.argv = ["verify.py", name, "--receipt", str(receipt)]
        try:
            verify.main()
        except SystemExit:
            pass
        outcome = json.loads(receipt.read_text()).get("outcome") if receipt.exists() else "no-receipt"
        (a.out / f"{name}.json").write_text(json.dumps({"function": name, "outcome": outcome,
                                                        "mismatches": FINDINGS,
                                                        "digests": {str(c): DIGESTS.get(c) for c in sorted({f["case"] for f in FINDINGS})}},
                                                       indent=1) + "\n")
        print(name, outcome, len(FINDINGS), sorted({f["case"] for f in FINDINGS})[:40], flush=True)


if __name__ == "__main__":
    main()
