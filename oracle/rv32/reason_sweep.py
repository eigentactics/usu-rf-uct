# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Disconnect-reason sweep for the libmesh chain harness, P4 (C3 snowball 08; coordinator approval
2026-12-19, option 1).

net80211 hands a received deauthentication or disassociation reason, and a failed association
response's status code, to ieee80211_sta_new_state as `code << 8 | subtype`; the function stores a
byte of it as the WIFI_EVENT_STA_DISCONNECTED reason that libmesh reads. This rig runs that one
function, alone, for every 16-bit code, and records the reason byte of each event it posts.

Only ieee80211_sta_new_state's own instructions run. Every callee, named or reached through a
pointer (OSI slots, structure members, NULL), is a stub that records its arguments and returns
0: no other net80211 code runs on a swept code (coordinator condition). The rig state is a
modelling choice (`Sweep.state`): a fault for every code is a gap in that state, and the sweep
stops with it, as it does for any fault.

Assumptions, stated with the table (`mesh_disconnect_reasons.json`): beyond the old state and the
BSS node, the rig's members are zero. g_ic's +16 structure, the Wi-Fi and miscellaneous NVS
configuration blocks, and the callback table at g_ic+436 are zero-filled, and pointer members not
listed are NULL. `knobs` varies the members new_state branches on (`KNOBS`) over their whole byte
range, or 0/1/0xFFFFFFFF for a word, against every low byte in every case. No value changes a
reason byte, so in the swept states the table does not depend on those fills.

Commands: `table` prints the table (all 65,536 codes per case); `knobs` prints the codes whose
reason a knob changes (exit 3 if any).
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
        run("riscv32-esp-elf-ld", "--no-relax", "-T", "image.ld", "-e", FN, "-o", "image.elf", MEMBER, "stubs.o")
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


# Rig state (a modelling choice): a station that net80211 would accept a deauthentication or
# disassociation from (sta_recv_mgmt +0x7b2 / +0x8a6: state 5, or 2..3), with a BSS node.
# a0 is the connection (its +16 is the station, s1); the station's +152 is the old state and +228
# the BSS node. Pointer members not listed are NULL.
# (old state, frame, subtype): the states in which net80211 passes that frame's code to new_state.
# Deauthentication and disassociation: sta_recv_mgmt +0x7b2 / +0x8a6 accept them in state 5, or
# 2..3, and pass (reason << 8 | subtype) at +0x836. A failed association response: sta_recv_mgmt
# hands it to sta_recv_assoc only in state 3, which passes (status << 8 | 0x10) at +0x202 for every
# status but 0 (status 30 reaches it only when its comeback handling does not apply).
CASES = [(st, "disassoc", 0xA0) for st in (2, 3, 5)] + [(st, "deauth", 0xC0) for st in (2, 3, 5)] + \
        [(3, "assoc_resp", 0x10)]
# rig-state members new_state branches on, varied by the `knobs` command to show the table does not
# depend on the values chosen above: (structure, offset, size)
KNOBS = {"ic16+320": ("ic16", 320, 1), "misc_nvs+8": ("misc_nvs", 8, 4), "node+164 (rssi)": ("node", 164, 1)}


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
        self.calls.append(call)
        mu.reg_write(UC_RISCV_REG_A0, 0)
        mu.reg_write(UC_RISCV_REG_PC, mu.reg_read(UC_RISCV_REG_RA))

    def reset(self):
        for addr, data in self.pristine:
            self.mu.mem_write(addr, data)
        self.mu.mem_write(SANDBOX, bytes(SANDBOX_SIZE))
        self.mu.mem_write(STACK_TOP - 0x10000, bytes(0x10000))

    def state(self, old_state, knobs=()):
        """The rig structures for one run; returns a0. KNOBS: (name, value) pairs from KNOBS."""
        w = lambda addr, v: self.mu.mem_write(addr, (v & 0xFFFFFFFF).to_bytes(4, "little"))
        conn, sta, node, ic16 = SANDBOX, SANDBOX + 0x1000, SANDBOX + 0x2000, SANDBOX + 0x3000
        w(self.img.symbols["g_ic"] + 16, ic16)
        w(self.img.symbols["g_ic"] + 436, SANDBOX + 0x6000)        # a callback table: every member NULL
        for i, ptr in enumerate(("g_wifi_nvs", "g_misc_nvs")):       # NVS configuration, all zero
            w(self.img.symbols[ptr], SANDBOX + 0x4000 + i * 0x1000)
        w(conn + 16, sta)
        w(sta + 152, old_state)
        w(sta + 228, node)
        for name, value in knobs:
            base, off, size = KNOBS[name]
            addr = {"ic16": ic16, "misc_nvs": SANDBOX + 0x5000, "wifi_nvs": SANDBOX + 0x4000, "sta": sta,
                    "node": node}[base] + off
            self.mu.mem_write(addr, value.to_bytes(size, "little"))
        return conn

    def run(self, old_state, new_state, arg, knobs=()):
        from unicorn import UcError
        from unicorn.riscv_const import UC_RISCV_REG_A0, UC_RISCV_REG_RA, UC_RISCV_REG_SP, UC_RISCV_REG_PC
        self.reset()
        self.calls, self.written = [], set()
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
        return {"calls": self.calls, "fault": fault}


def reasons(calls):
    """(reason, rssi) of each WIFI_EVENT_STA_DISCONNECTED post (wifi_event_sta_disconnected_t +39/+40)."""
    out = []
    for c in calls:
        if c[0] == "wifi_event_post" and c[1] == WIFI_EVENT_STA_DISCONNECTED and c[6]:
            b = bytes.fromhex(c[6])
            out.append((b[39], b[40], c[5]))
    return out


def table(s, codes=0x10000):
    """The reason table: for each old state and subtype, the event's reason byte by the code's low byte
    (None: no WIFI_EVENT_STA_DISCONNECTED posted). Raises if a run faults, posts more than one event, or
    two codes with the same low byte disagree."""
    out = {}
    for st, sub, subtype in CASES:
        by_low = {}
        for code in range(codes):
            r = s.run(st, 0, code << 8 | subtype)
            if r["fault"]:
                raise RuntimeError(f"stopped at {st}/{sub}/{code:#x}: {r['fault']}")
            got = reasons(r["calls"])
            if len(got) > 1:
                raise RuntimeError(f"{st}/{sub}/{code:#x}: {len(got)} events")
            reason = got[0][0] if got else None
            if by_low.setdefault(code & 0xFF, reason) != reason:
                raise RuntimeError(f"{st}/{sub}/{code:#x}: the high byte changes the reason")
        out.setdefault(str(st), {})[sub] = [by_low[lo] for lo in range(256)]
    return out


def knobs(s):
    """Codes whose reason changes when one KNOBS member is varied (empty: the table does not depend on them)."""
    changed = []
    for st, sub, subtype in CASES:
        base = [[e[0] for e in reasons(s.run(st, 0, lo << 8 | subtype)["calls"])] for lo in range(256)]
        for name, (_, _, size) in KNOBS.items():
            for v in (range(256) if size == 1 else (1, 0xFFFFFFFF)):
                for lo in range(256):
                    r = s.run(st, 0, lo << 8 | subtype, ((name, v),))
                    if r["fault"]:
                        raise RuntimeError(f"stopped at {st}/{sub}/{name}={v}/{lo:#x}: {r['fault']}")
                    if [e[0] for e in reasons(r["calls"])] != base[lo]:
                        changed.append([st, sub, name, v, lo])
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
            print(json.dumps(table(s, a.codes)))
        else:
            changed = knobs(s)
            print(json.dumps(changed))
            return 3 if changed else 0


if __name__ == "__main__":
    sys.exit(main())
