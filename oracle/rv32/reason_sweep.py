# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Disconnect-outcome sweep for the libmesh chain harness, P4 (C3 snowball 08; coordinator approval
2026-12-19, option 1; corrected after review 44, 2026-12-20).

net80211 hands a received deauthentication or disassociation reason, and a failed association
response's status code, to ieee80211_sta_new_state as `code << 8 | subtype` (a0 = g_ic). This rig runs
that one function, alone, with mesh on (as in every libmesh chain), for every 16-bit code in every
context (CONTEXTS: root, next_ap, send, pending), and records each run's outcome: the
WIFI_EVENT_STA_DISCONNECTED posts in order, an event deferred because ieee80211_send_mgmt failed, and
whether it went to the next AP candidate.

Only ieee80211_sta_new_state's own instructions run. Every callee, named or reached through a
pointer (OSI slots, structure members, NULL), is a stub that records its arguments and returns
0, except ieee80211_send_mgmt, whose result is the `send` axis: no other net80211 code runs on a
swept code (coordinator condition). memcpy is a stub too, so the deferred copy's source is read at
the call. The rig state is a modelling choice (`Sweep.state`): a fault stops the sweep.

Assumptions, stated with the table (`mesh_disconnect_reasons.json`): beyond the axes, the station's
old state and a BSS node, the rig's members are zero (the NVS configuration blocks, the g_ic+436
callback table; other pointer members NULL). `knobs` varies, in every context, the station's +320
and the BSS node's +164 bytes (KNOB_BYTES), the miscellaneous NVS +8 word, and every other callee's
result, against every low byte. No value changes an outcome.

Commands: `table` prints the compact table (all 65,536 codes per case and context by default);
`knobs` prints the codes whose outcome a knob changes (exit 3 if any).
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FN = "ieee80211_sta_new_state"
MEMBER = "ieee80211_sta.o"
RETURN = 0x8000            # new_state's return address: reaching it ends the run
NULL_PAGE = 0x0            # mapped execute-only: a call through NULL is a recorded callee, a read faults
SANDBOX = 0x400000         # rig structures (STATES)
SANDBOX_SIZE = 0x40000
STACK_TOP = 0x7F0000
WIFI_EVENT_STA_DISCONNECTED = 5


class Image:
    """ieee80211_sta.o linked with a stub for every outside function and initial bytes for outside data."""

    def __init__(self, work, idf=None):
        from elftools.elf.elffile import ELFFile
        sys.path.insert(0, str(HERE))
        import mesh_chain
        idf = idf or os.environ.get("IDF_PATH") or sys.exit("IDF_PATH is not set (source export.sh)")
        self.work = Path(work)
        lib = Path(idf, "components/esp_wifi/lib/esp32c3")
        run = lambda *c: subprocess.run(c, cwd=self.work, capture_output=True, text=True, check=True)
        run("riscv32-esp-elf-ar", "x", str(lib / "libnet80211.a"), MEMBER)
        undef = [u for u in run("riscv32-esp-elf-nm", "-u", MEMBER).stdout.split() if u != "U"]
        rel = run("riscv32-esp-elf-objdump", "-r", MEMBER).stdout
        called = {m[1] for m in re.finditer(r"R_RISCV_(?:CALL|CALL_PLT|JAL)\s+([^\s+]+)", rel)}
        self.slots = mesh_chain.osi_slot_names(idf)
        data_init, outside_funcs, _ = mesh_chain.Image._outside_data(lib)
        self.functions = sorted(u for u in undef if u in called or u in outside_funcs)
        self.data = sorted(u for u in undef if u not in self.functions)
        asm = [".option norvc", ".section .text.zstubs", ".align 2"]
        for f in self.functions:
            asm += [f".globl {f}", f"{f}:", "ret"]
        asm += [".section .text.zosi", ".align 2"] + [x for i in range(len(self.slots)) for x in (f"osi_slot_{i}:", "ret")]
        asm += [".section .data.zosi", ".align 2", "g_osi_table:"] + [f".word osi_slot_{i}" for i in range(len(self.slots))]
        asm += [".section .data.zext", ".align 4"]
        self.sizes = {}
        for d in self.data:
            if d == "g_osi_funcs_p":
                asm += [".globl g_osi_funcs_p", "g_osi_funcs_p:", ".word g_osi_table"]
                continue
            init = data_init.get(d, b"")
            size = max(len(init), 64)
            self.sizes[d] = size
            asm += [".align 4", f".globl {d}", f"{d}:"]
            asm += [f".byte {', '.join(str(b) for b in init)}"] if init else []
            asm += [f".space {size - len(init)}"]
        (self.work / "stubs.S").write_text("\n".join(asm) + "\n")
        (self.work / "image.ld").write_text(
            "SECTIONS {\n  . = 0x10000;\n  .text : { *(.text .text.* .iram1 .iram1.* .iram* .wifi* .coexiram*) }\n"
            "  .rodata : { *(.rodata .rodata.* .rodata_wlog_* .srodata*) }\n  . = 0x200000;\n"
            "  .data : { *(.data .data.* .sdata* .dram*) }\n  .bss : { *(.bss .bss.* .sbss* COMMON) }\n}\n")
        gcc = ["riscv32-esp-elf-gcc", "-march=rv32imc", "-mabi=ilp32"]
        run(*gcc, "-c", "stubs.S", "-o", "stubs.o")
        # --no-relax keeps the archive's instruction offsets, so recorded call sites cite them directly
        run("riscv32-esp-elf-ld", "--no-relax", "--discard-none", "-T", "image.ld", "-e", FN, "-o", "image.elf", MEMBER, "stubs.o")
        with open(self.work / "image.elf", "rb") as f:
            elf = ELFFile(f)
            syms = list(elf.get_section_by_name(".symtab").iter_symbols())
            self.symbols = {s.name: s["st_value"] for s in syms if s.name}
            self.fn_size = next(s["st_size"] for s in syms if s.name == FN)
            # zero-filled to p_memsz: .bss is restored with the rest before every run
            self.segments = [(seg["p_paddr"], seg.data() + bytes(seg["p_memsz"] - seg["p_filesz"]))
                             for seg in elf.iter_segments() if seg["p_type"] == "PT_LOAD" and seg["p_memsz"]]
        self.callee_at = {s["st_value"]: s.name for s in syms
                          if s["st_info"]["type"] == "STT_FUNC" and s.name and s.name != FN}
        self.callee_at.update({self.symbols[f]: f for f in self.functions})
        self.callee_at.update({self.symbols[f"osi_slot_{i}"]: f"osi:{n}" for i, n in enumerate(self.slots)})


# Rig state (a modelling choice, review 44): a libmesh station, so mesh is on (g_ic+116 = 1, set by the
# real ieee80211_mesh_quick_init in every libmesh chain once esp_mesh_start runs). Both retail callers pass
# a0 = g_ic; g_ic+16 is the station (its +152 the old state, +228 the BSS node). Pointer members not
# listed are NULL.
# (old state, frame, subtype): the states in which net80211 passes that frame's code to new_state.
# Deauthentication and disassociation: sta_recv_mgmt +0x7b2 / +0x8a6 accept them in state 5, or
# 2..3, and pass (reason << 8 | subtype) at +0x836. A failed association response: sta_recv_assoc
# (state 3 only) passes (status << 8 | 0x10) at +0x202 for every status but 0 (status 30 reaches it
# only when its comeback handling does not apply).
CASES = [(st, "disassoc", 0xA0) for st in (2, 3, 5)] + [(st, "deauth", 0xC0) for st in (2, 3, 5)] + \
        [(3, "assoc_resp", 0x10)]
# The context axes, each swept both ways (review 44):
# - root: g_mesh_is_root;
# - next_ap: g_cnxMgr+0xfde, the count of further AP candidates (+0xfc8: their node pointers). With
#   mesh off or root and a non-zero count, new_state takes the next-AP path (+0x45e..0x462: no event);
# - send: ieee80211_send_mgmt's result. 0 defers the event: it is copied to .LANCHOR2 and .LANCHOR1 is
#   set (+0x4c0), and posted later by ieee80211_sta_tx_disconnect_cb, wifi_station_stop or the next
#   new_state(INIT) (+0x16e..0x192); non-zero posts it at once;
# - pending: a deferred event already waiting (.LANCHOR1 = 1), which the INIT entry posts first.
CONTEXTS = [dict(root=r, next_ap=n, send=sd, pending=pd) for r in (0, 1) for n in (0, 1) for sd in (0, 1)
            for pd in (0, 1)]
STALE_RSSI = 0x5A     # marks the pending event's copy, so its post is told apart from the new one
# rig-state members new_state branches on, varied by the `knobs` command to show the table does not
# depend on the values chosen above: (structure, offset, size). "callees" makes every other callee
# return 1 instead of 0.
KNOBS = {"sta+320": ("sta", 320, 1), "misc_nvs+8": ("misc_nvs", 8, 4), "node+164 (rssi)": ("node", 164, 1),
         "callees": (None, None, None)}


KNOB_BYTES = tuple(range(8)) + (0x80, 0xFF)   # a byte knob's values: the small states, and both extremes


def ctx_key(c):
    return ",".join(f"{k}={v}" for k, v in sorted(c.items()))


def _xreg(r):
    from unicorn.riscv_const import UC_RISCV_REG_X1
    return UC_RISCV_REG_X1 + r - 1


class Sweep:
    def __init__(self, img):
        from unicorn import Uc, UC_ARCH_RISCV, UC_MODE_RISCV32, UC_PROT_EXEC, UC_PROT_ALL, \
            UC_HOOK_BLOCK, UC_HOOK_MEM_WRITE
        self.img = img
        self.mu = mu = Uc(UC_ARCH_RISCV, UC_MODE_RISCV32)
        mu.mem_map(NULL_PAGE, 0x1000, UC_PROT_EXEC)
        mu.mem_map(RETURN, 0x1000, UC_PROT_EXEC)
        spans = {}
        for addr, data in img.segments:
            lo, hi = addr & ~0xFFF, (addr + len(data) + 0xFFF) & ~0xFFF
            spans[lo] = max(spans.get(lo, lo), hi)
        for lo, hi in sorted(spans.items()):
            mu.mem_map(lo, hi - lo, UC_PROT_ALL)
        mu.mem_map(SANDBOX, SANDBOX_SIZE, UC_PROT_ALL)
        mu.mem_map(STACK_TOP - 0x10000, 0x10000, UC_PROT_ALL)
        self.pristine = [(a, bytes(d)) for a, d in img.segments]
        self.lo = img.symbols[FN]
        self.hi = self.lo + img.fn_size
        self.ctx, self.others_return = CONTEXTS[0], 0
        mu.hook_add(UC_HOOK_BLOCK, self._block)
        mu.hook_add(UC_HOOK_MEM_WRITE, self._write)

    def _write(self, mu, access, addr, size, value, _):
        self.written.add((addr, size))

    def _block(self, mu, addr, size, _):
        from unicorn.riscv_const import UC_RISCV_REG_A0, UC_RISCV_REG_RA, UC_RISCV_REG_PC
        if self.lo <= addr < self.hi:
            return
        if addr == RETURN:
            mu.emu_stop()
            return
        a = [mu.reg_read(UC_RISCV_REG_A0 + i) for i in range(4)]
        name = self.img.callee_at.get(addr) or ("NULL" if addr < 0x1000 else f"indirect:{addr:#x}")
        ra = mu.reg_read(UC_RISCV_REG_RA)
        call = [name] + a + [ra - self.lo if self.lo <= ra < self.hi else None]
        if name == "wifi_event_post":
            call.append(bytes(mu.mem_read(a[1], a[2])).hex() if a[1] and a[2] < 256 else None)
        if name == "memcpy" and a[0] == self.img.symbols[".LANCHOR2"] and a[2] == 41:
            # the deferred event's copy (+0x4cc): memcpy is a stub, so its source is read here
            self.deferred_copy = bytes(mu.mem_read(a[1], 41))
        self.calls.append(call)
        result = 0
        if name == "ieee80211_send_mgmt":
            result = self.ctx["send"]
        elif self.others_return:
            result = self.others_return
        mu.reg_write(UC_RISCV_REG_A0, result)
        mu.reg_write(UC_RISCV_REG_PC, mu.reg_read(UC_RISCV_REG_RA))

    def reset(self):
        for addr, data in self.pristine:
            self.mu.mem_write(addr, data)
        self.mu.mem_write(SANDBOX, bytes(SANDBOX_SIZE))
        self.mu.mem_write(STACK_TOP - 0x10000, bytes(0x10000))

    def state(self, old_state, knobs=()):
        """The rig structures for one run (self.ctx's axes); returns a0 = g_ic."""
        sym = self.img.symbols
        w = lambda addr, v: self.mu.mem_write(addr, (v & 0xFFFFFFFF).to_bytes(4, "little"))
        sta, node, nvs, ap = SANDBOX + 0x1000, SANDBOX + 0x2000, SANDBOX + 0x4000, SANDBOX + 0x7000
        g_ic = sym["g_ic"]
        w(g_ic + 16, sta)
        w(g_ic + 116, 1)                                            # mesh on
        w(g_ic + 436, SANDBOX + 0x6000)                             # a callback table: every member NULL
        for i, ptr in enumerate(("g_wifi_nvs", "g_misc_nvs")):       # NVS configuration, all zero
            w(sym[ptr], nvs + i * 0x1000)
        w(sta + 152, old_state)
        w(sta + 228, node)
        self.mu.mem_write(sym["g_mesh_is_root"], bytes([self.ctx["root"]]))
        if self.ctx["next_ap"]:
            self.mu.mem_write(sym["g_cnxMgr"] + 0xFDE, b"\x01")
            w(sym["g_cnxMgr"] + 0xFC8, ap)                          # one candidate; its +964 flag is 0
        if self.ctx["pending"]:
            self.mu.mem_write(sym[".LANCHOR1"], b"\x01")
            self.mu.mem_write(sym[".LANCHOR2"] + 40, bytes([STALE_RSSI]))
        self.others_return = 0
        for name, value in knobs:
            base, off, size = KNOBS[name]
            if base is None:
                self.others_return = value
                continue
            addr = {"sta": sta, "misc_nvs": nvs + 0x1000, "wifi_nvs": nvs, "node": node}[base] + off
            self.mu.mem_write(addr, value.to_bytes(size, "little"))
        return g_ic

    def run(self, old_state, new_state, arg, knobs=()):
        from unicorn import UcError
        from unicorn.riscv_const import UC_RISCV_REG_A0, UC_RISCV_REG_RA, UC_RISCV_REG_SP, UC_RISCV_REG_PC
        self.reset()
        self.calls, self.written, self.deferred_copy = [], set(), None
        a0 = self.state(old_state, knobs)
        mu = self.mu
        for r in range(1, 32):                                   # no register carries over between runs
            mu.reg_write(_xreg(r), 0)
        mu.reg_write(UC_RISCV_REG_A0, a0)
        mu.reg_write(UC_RISCV_REG_A0 + 1, new_state)
        mu.reg_write(UC_RISCV_REG_A0 + 2, arg)
        mu.reg_write(UC_RISCV_REG_RA, RETURN)
        mu.reg_write(UC_RISCV_REG_SP, STACK_TOP - 0x100)
        fault = None
        try:
            mu.emu_start(self.lo, RETURN, count=200000)
        except UcError as e:
            pc = mu.reg_read(UC_RISCV_REG_PC)
            fault = f"{e} at " + (f"{FN}+{pc - self.lo:#x}" if self.lo <= pc < self.hi else f"{pc:#x}")
        if fault is None and mu.reg_read(UC_RISCV_REG_PC) != RETURN:
            fault = f"did not return (pc {mu.reg_read(UC_RISCV_REG_PC):#x})"
        deferred = None
        if fault is None and self.deferred_copy is not None and self.mu.mem_read(self.img.symbols[".LANCHOR1"], 1)[0]:
            deferred = self.deferred_copy[39]
        return {"calls": self.calls, "fault": fault, "deferred": deferred}


def reasons(calls):
    """(reason, rssi) of each WIFI_EVENT_STA_DISCONNECTED post (wifi_event_sta_disconnected_t +39/+40)."""
    out = []
    for c in calls:
        if c[0] == "wifi_event_post" and c[1] == WIFI_EVENT_STA_DISCONNECTED and c[6]:
            b = bytes.fromhex(c[6])
            out.append((b[39], b[40], c[5]))
    return out


def outcome(r):
    """One run's result: the posts in order ("stale" for the pending event's copy, else the reason),
    the deferred reason (or None), and whether new_state went to the next AP candidate."""
    posts = ["stale" if rssi == STALE_RSSI else reason for reason, rssi, _ in reasons(r["calls"])]
    return {"posts": posts, "deferred": r["deferred"],
            "next_ap": any(c[0] == "cnx_connect_next_ap" for c in r["calls"])}


def encode(o):
    """An outcome as a short string: the posts joined by "+" ("-" for none), then "|d<reason>" for a
    deferred event and "|next_ap" for the next-AP path. "stale" is a pending event's post."""
    text = "+".join(str(x) for x in o["posts"]) or "-"
    if o["deferred"] is not None:
        text += f"|d{o['deferred']}"
    if o["next_ap"]:
        text += "|next_ap"
    return text


def compact(t):
    """{"rows": {id: [256 encoded outcomes]}, "index": {context: {old state: {frame: id}}}}: identical
    rows stored once."""
    rows, index = {}, {}
    for ctx, sts in t.items():
        for st, frames in sts.items():
            for frame, row in frames.items():
                enc = [encode(o) for o in row]
                rid = next((k for k, v in rows.items() if v == enc), None)
                if rid is None:
                    rid = f"r{len(rows)}"
                    rows[rid] = enc
                index.setdefault(ctx, {}).setdefault(st, {})[frame] = rid
    return {"rows": rows, "index": index}


def table(s, codes=0x10000):
    """The outcome table: {context: {old state: {frame: [outcome by the code's low byte]}}}. Raises if a
    run faults, or two codes with the same low byte disagree."""
    out = {}
    for ctx in CONTEXTS:
        s.ctx = ctx
        for st, sub, subtype in CASES:
            by_low = {}
            for code in range(codes):
                r = s.run(st, 0, code << 8 | subtype)
                if r["fault"]:
                    raise RuntimeError(f"stopped at {ctx_key(ctx)}/{st}/{sub}/{code:#x}: {r['fault']}")
                o = outcome(r)
                if by_low.setdefault(code & 0xFF, o) != o:
                    raise RuntimeError(f"{ctx_key(ctx)}/{st}/{sub}/{code:#x}: the high byte changes the outcome")
            out.setdefault(ctx_key(ctx), {}).setdefault(str(st), {})[sub] = [by_low[lo] for lo in range(256)]
    return out


def knobs(s):
    """Codes whose outcome changes when one KNOBS member is varied (empty: the table does not depend on them)."""
    changed = []
    for ctx in CONTEXTS:
        s.ctx = ctx
        for st, sub, subtype in CASES:
            base = [outcome(s.run(st, 0, lo << 8 | subtype)) for lo in range(256)]
            for name, (_, _, size) in KNOBS.items():
                values = (1,) if size is None else (KNOB_BYTES if size == 1 else (1, 0xFFFFFFFF))
                for v in values:
                    for lo in range(256):
                        r = s.run(st, 0, lo << 8 | subtype, ((name, v),))
                        if r["fault"]:
                            raise RuntimeError(f"stopped at {ctx_key(ctx)}/{st}/{sub}/{name}={v}/{lo:#x}: {r['fault']}")
                        if outcome(r) != base[lo]:
                            changed.append([ctx_key(ctx), st, sub, name, v, lo])
    return changed


def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=("table", "knobs"))
    ap.add_argument("--codes", type=int, default=0x10000, help="table: sweep codes 0..CODES-1")
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as work:
        s = Sweep(Image(work))
        if a.command == "table":
            print(json.dumps(compact(table(s, a.codes))))
        else:
            changed = knobs(s)
            print(json.dumps(changed))
            return 3 if changed else 0


if __name__ == "__main__":
    sys.exit(main())
