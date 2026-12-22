#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Independent re-derivation of the argument registers PROOF-constant-args.md relies on
(phy-sweep, 2026-12-22): for each (caller, callee, register) it lists every call or tail call to
the callee in the caller (by relocation, so through any symbol form the member uses) and walks
back from the call instruction to the last instruction that writes the register. Two shapes are
accepted, and anything else is reported "open": a load-immediate of a constant, or a register copy
whose source is itself resolved by the same walk. At a join the walk follows every predecessor
(fall-through, branch and jump), and reports each path's value; a call on the way makes an a/t
register "open" (s registers survive calls); a cycle adds nothing the other paths do not; reaching
the function's first instruction gives the caller's own incoming register, which is chased to the
caller's call sites. A labelled instruction in a function with an indirect jump (a jump table: any
jump through a register that is not a return or a tail call) also gets an "open"
predecessor, since the table's targets are not followed (fails closed). So a value that only some
paths set is never reported as a constant. Output: one row per call site with the offset of
the call (function-relative), the register and the constant; no instruction text.

    python3 -B callsite_args.py LIBPHY_A > callsite-args.out.txt

Needs riscv32-esp-elf-objdump on PATH (ESP-IDF export.sh)."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

# (member, caller, callee, register): the call sites PROOF-constant-args.md cites
CHECKS = [
    ("phy_hw_freq.o", "freq_i2c_data_write", "freq_get_i2c_data", "a7"),
    ("phy_hw_freq.o", "freq_i2c_data_write", "freq_i2c_write_set", "a7"),
    ("phy_rx_gain.o", "set_rx_gain_table", "gen_rx_gain_table", "a6"),
    ("phy_tx_cal.o", "rfcal_txiq", "get_power_atten", "a4"),
    ("phy_tx_cal.o", "tx_cap_init", "get_power_atten", "a4"),
    ("phy_rx_cal.o", "set_rx_gain_cal_iq", "get_rfcal_rxiq_data", "a2"),
    ("phy_rx_cal.o", "rxiq_cover_mg_mp", "rxiq_get_mis", "a2"),
    ("phy_init.o", "rf_cal_data_backup", "phy_rfcal_data_sub", "a1"),
    ("phy_rfpll.o", "ram2_rfpll_cap_track", "ram2_rfpll_cap_correct", "a1"),
    ("phy_tx_cal.o", "tx_pwctrl_init_cal", "rfcal_pwrctrl", "a2"),
    ("phy_tx_cal.o", "tx_pwctrl_init_cal", "rfcal_pwrctrl", "a7"),
    ("phy_tx_cal.o", "tx_ict_stg0_cal", "rfcal_pwrctrl", "a2"),
    ("phy_tx_cal.o", "tx_ict_stg0_cal", "rfcal_pwrctrl", "a7"),
    ("phy_tx_cal.o", "tx_cap_init", "rfcal_txcap", "a2"),
    ("phy_rx_gain.o", "set_rx_gain_param", "set_rx_gain_cal_dc", "a0"),
    ("phy_rx_gain.o", "set_rx_gain_param", "set_rx_gain_cal_dc", "a1"),
    ("phy_rx_gain.o", "set_rx_gain_param", "set_rx_gain_cal_dc", "a2"),
    ("phy_rx_gain.o", "set_rx_gain_param", "set_rx_gain_cal_iq", "a0"),
    ("phy_rx_gain.o", "set_rx_gain_param", "set_rx_gain_cal_iq", "a3"),
    ("phy_init.o", "bb_init", "txdc_cal_init", "a3"),
    ("phy_tx_cal.o", "rfcal_track", "txdc_cal_init", "a3"),
]
CONTROLS_OPEN = [("set_rx_gain_cal_iq", "pbus_rx_dco_cal", "a0"),
                 ("ram2_rfpll_cap_track", "ram2_rfpll_cap_correct", "a0"),
                 ("tx_cap_init", "rfcal_txcap", "a3"), ("freq_i2c_data_write", "freq_get_i2c_data", "a0")]
PBUS = ["phy_ftm_delay_cal", "rfrx_sat_cal_init", "set_adc_rand", "set_rx_gain_cal_iq", "rfrx_sat_check",
        "phy_rx_gain_check"]

INSN = re.compile(r"^\s*([0-9a-f]+):\s+(\S+)\s*(.*)$")
LABEL = re.compile(r"^([0-9a-f]{8}) <(.+)>:$")
RELOC = re.compile(r"^\s*([0-9a-f]+):\s+(R_RISCV_\S+)\s+(\S+)")


def functions(listing):
    """{name: [(offset, mnemonic, operands, is_label_start)], call relocs}"""
    out, cur, start, label_next = {}, None, 0, False
    for line in listing.splitlines():
        m = LABEL.match(line)
        if m:
            name, addr = m.group(2), int(m.group(1), 16)
            if "." not in name[:2] and not name.startswith(".L"):
                cur, start = name, addr
                out[cur] = {"insns": [], "calls": [], "start": start}
            label_next = True
            continue
        if cur is None:
            continue
        r = RELOC.match(line)
        if r:
            if r.group(2) == "R_RISCV_CALL" or r.group(2) == "R_RISCV_CALL_PLT":
                out[cur]["calls"].append((int(r.group(1), 16) - start, r.group(3)))
            continue
        m = INSN.match(line)
        if m:
            out[cur]["insns"].append((int(m.group(1), 16) - start, m.group(2), m.group(3), label_next))
            label_next = False
    return out


BRANCHES = ("beq", "bne", "blt", "bge", "bltu", "bgeu", "beqz", "bnez", "blez", "bgez", "bltz", "bgtz")
NOWRITE = BRANCHES + ("sw", "sh", "sb", "j", "jr", "ret")
CALLEE_SAVED = {f"s{i}" for i in range(12)}


def target(ops):
    m = re.search(r"\b([0-9a-f]+) <", ops)
    return int(m.group(1), 16) if m else None


def is_tail(insns, k):
    """A jump through a register is a tail call when it follows a relocated auipc, or when the frame
    is released (sp raised) earlier in its own block."""
    if k and insns[k - 1][1] == "auipc":
        return True
    j = k - 1
    while j >= 0 and not insns[j + 1][3] and insns[j][1] not in BRANCHES + ("j", "jr", "ret"):
        o, mn, ops, _ = insns[j]
        r = [x.strip() for x in ops.split(",")]
        if mn == "addi" and r[:2] == ["sp", "sp"] and int(r[2], 0) > 0:
            return True
        j -= 1
    return False


def has_jump_table(insns):
    return any(mn == "jr" and ops.strip() != "ra" and not is_tail(insns, k)
               for k, (_, mn, ops, _) in enumerate(insns))


def preds(insns, i, start):
    """Indices of the instructions that can transfer to insns[i]; "jt" when a jump-table jump may."""
    off = insns[i][0]
    out = []
    if insns[i][3] and off != 0 and has_jump_table(insns):
        out.append("jt")
    if i > 0 and insns[i - 1][1] not in ("j", "jr", "ret"):
        out.append(i - 1)
    for k, (o, mn, ops, _) in enumerate(insns):
        if (mn in BRANCHES or mn == "j") and target(ops) is not None and target(ops) - start == off:
            out.append(k)
    return out


def resolve(insns, start, idx, reg, seen=frozenset()):
    """Values reg can hold just before insns[idx], one per path: an int (a constant), ("entry", reg)
    (the caller's own incoming register, unchanged), or "open: why". Calls clobber a/t registers;
    s registers survive them (callee-saved). Joins follow every predecessor; a cycle adds nothing."""
    if idx in seen:
        return []   # a cycle adds no definition the other paths do not already contribute
    seen = seen | {idx}
    out = []
    ps = preds(insns, idx, start)
    if insns[idx][0] == 0:
        ps = ps + [None]
    elif not ps:
        return ["open: no predecessor"]
    for i in ps:
        if i is None:
            out.append(("entry", reg))
            continue
        if i == "jt":
            out.append("open: jump-table predecessor")
            continue
        off, mn, ops, _ = insns[i]
        regs = [o.strip() for o in ops.split(",")]
        if mn in ("jal", "jalr") and reg not in CALLEE_SAVED:
            out.append("open: call before")
        elif regs and regs[0] == reg and mn not in NOWRITE and not (mn == "jalr" and len(regs) == 1):
            if mn == "li" and len(regs) == 2:
                out.append(int(regs[1], 0))
            elif mn == "mv" and len(regs) == 2:
                out += resolve(insns, start, i, regs[1], seen)
            else:
                out.append("open: written by a non-constant")
        else:
            out += resolve(insns, start, i, reg, seen)
    return out


def chase(fns, caller, v, depth=0):
    """A pass-through: the caller's incoming register, resolved at every call site of the caller in
    libphy.a (recursively, up to 4 levels). The caller sets of these pass-through callers are
    checked against phy_caller_args.json (no other default-build caller) in the proof."""
    reg = v[1]
    vals = []
    for name, fn in fns.items():
        for off, sym in fn["calls"]:
            if sym == caller:
                idx = next(i for i, x in enumerate(fn["insns"]) if x[0] == off)
                vals += [chase(fns, name, x, depth + 1) if isinstance(x, tuple) and depth < 4 else x
                         for x in resolve(fn["insns"], 0, idx, reg)]
    ints = {x for x in vals if isinstance(x, int)}
    if vals and len(ints) == 1 and all(isinstance(x, int) for x in vals):
        return ints.pop()
    return f"open: pass-through {caller} {reg} -> {sorted(map(str, vals))}"


def main():
    lib = sys.argv[1]
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["ar", "x", str(Path(lib).resolve())], cwd=d, check=True)
        listings = {}
        checks = CHECKS + [("phy_rx_cal.o" if c in ("set_rx_gain_cal_iq", "rfrx_sat_cal_init", "rfrx_sat_check")
                            else None, c, "pbus_rx_dco_cal", r) for c in PBUS for r in ("a3", "a4")]
        fns = {}
        for f in sorted(Path(d).glob("*.o")):
            fns.update(functions(subprocess.run(["riscv32-esp-elf-objdump", "-dr", "--no-show-raw-insn", str(f)],
                                                capture_output=True, text=True, check=True).stdout))
    bad = 0
    for _member, caller, callee, reg in checks:
        fn = fns[caller]
        sites = [off for off, sym in fn["calls"] if sym == callee]
        if not sites:
            print(f"{caller} -> {callee} {reg}: NO CALL SITE")
            bad += 1
        for off in sites:
            # the call pair starts at the relocation offset (auipc); walk back from it
            idx = next(i for i, x in enumerate(fn["insns"]) if x[0] == off)
            vals = resolve(fn["insns"], 0, idx, reg)
            vals = [chase(fns, caller, v) if isinstance(v, tuple) else v for v in vals] or ["open: no path"]
            shown = sorted({str(v) for v in vals})
            print(f"{caller} +0x{off + 4:x} -> {callee} {reg} = {' | '.join(shown)} (paths: {len(vals)})")
            bad += any(isinstance(v, str) for v in vals)
    # Controls: registers set from a non-constant (an incoming pass-through with an unconstrained
    # caller, an address) must come out open (a walk
    # that invented a constant would show here), and the set_rx_gain_param join must show both paths.
    ctl_bad = 0
    for caller, callee, reg in CONTROLS_OPEN:
        fn = fns[caller]
        for off, sym in fn["calls"]:
            if sym == callee:
                idx = next(i for i, x in enumerate(fn["insns"]) if x[0] == off)
                vals = [chase(fns, caller, v) if isinstance(v, tuple) else v
                        for v in resolve(fn["insns"], 0, idx, reg)] or ["open: no path"]
                ok = any(isinstance(v, str) for v in vals)
                ctl_bad += not ok
                print(f"control {caller} +0x{off + 4:x} -> {callee} {reg}: {'open (expected)' if ok else 'CONSTANT (control failed)'}")
    fn = fns["set_rx_gain_param"]
    off = next(o for o, sym in fn["calls"] if sym == "set_rx_gain_cal_dc")
    idx = next(i for i, x in enumerate(fn["insns"]) if x[0] == off)
    join = sorted(v for v in resolve(fn["insns"], 0, idx, "a2") if isinstance(v, int))
    ctl_bad += join != [1, 3]
    print(f"control set_rx_gain_param join a2 paths: {join} ({'expected [1, 3]' if join == [1, 3] else 'control failed'})")
    # Jump tables fail closed: at a switch target in freq_get_i2c_data (0xfa, reached only through its
    # table) a register the arms use must come out open, not as the fall-through's value.
    fn = fns["freq_get_i2c_data"]
    idx = next(i for i, x in enumerate(fn["insns"]) if x[0] == 0xfa)
    jt = resolve(fn["insns"], 0, idx, "a5")
    ok = any(isinstance(v, str) and "jump-table" in v for v in jt)
    ctl_bad += not ok
    print(f"control freq_get_i2c_data 0xfa a5 (switch target): {'open (expected)' if ok else 'control failed'}")
    print(f"open: {bad}; controls failed: {ctl_bad}")
    bad += ctl_bad
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
