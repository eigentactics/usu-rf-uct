#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""Fixture-hook audit: find case runs where a stub or hook changes state the body reads twice.

The pattern (evidence/c3-snowball-08/libnet80211/strength-out/MGMT-OUTPUT-AUDIT.md): the body
reads a location, calls a stubbed callee, and reads the same location again. In between, the
fixture's Python callback (a `*_callbacks.py` observer, or any Python `mem_write` made while the
emulator runs) or a stub's own code changes the location. Such a case counts the re-read's other
outcome only if a retail writer could make that change in that window.

This tool runs oracle/rv32/verify.py's retail preflight (no candidate) in-process. verify.py is
loaded unchanged; only Unicorn and the leaf-campaign Machine are wrapped. For every retail run
(the tracked, unmutated machines) it records:
  - body reads: loads whose pc lies inside the graded body;
  - body writes: stores whose pc lies inside the body (these end a window);
  - foreign writes: Python `mem_write` calls made while the emulator runs (attributed to the
    nearest `*_callbacks.py` or verify.py frame and the callee name in it), and guest stores
    whose pc lies outside the body (attributed to the image symbol that holds the pc).
A hit is a byte the body read or wrote, which a foreign write then changed, and which the body
read again before writing it itself. Each hit records the case index, the writer, the address and the two
body pcs (offsets from the body entry).

    uv run --script tools/hook_audit.py NAME [NAME...] --out DIR   (one JSON file per body)
"""
import argparse
import importlib.util
import json
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RV32 = ROOT / "oracle/rv32"


def load_verify():
    sys.path.insert(0, str(RV32))
    spec = importlib.util.spec_from_file_location("rv32verify", RV32 / "verify.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["rv32verify"] = module
    spec.loader.exec_module(module)
    return module


class Recorder:
    def __init__(self):
        self.runs = []          # finished runs: dicts with hits
        self.current = None     # (machine, index, events) while a tracked run executes
        self.in_emu = False
        self.symbols = {}       # id(machine) -> sorted [(start, end, name)]


REC = Recorder()


def symbolize(machine, pc):
    for start, end, name in REC.symbols.get(id(machine), ()):
        if start <= pc < end:
            return f"{name}+{pc - start:#x}"
    return f"{pc:#x}"


def arg_relation(u, address, const):
    """'aK+off' when the written address lies within 0x800 bytes above argument register aK at the
    write (stubs run at the callee's entry, so these are the call's arguments), else 'other'."""
    best = None
    for k in range(8):
        v = u.reg_read(const.UC_RISCV_REG_A0 + k)
        if v >= 0x1000 and 0 <= address - v < 0x800 and (best is None or address - v < best[1]):
            best = (k, address - v)
    return f"a{best[0]}+{best[1]:#x}" if best else "other"


def writer_frame():
    """The callback frame that issued a Python mem_write: file:line, function, callee name.

    The innermost frame in a fixture module wins: a `*_callbacks.py` observer, or (libbtdm_app)
    a module under btdm_app_fixtures/, case_families/ or another oracle/rv32 fixture file such as
    btdm_world.py. verify.py itself is the fallback, so a fixture's helper call is attributed to
    the fixture rather than to verify.py's shared write helpers."""
    fallback = None
    inner = None  # the innermost frame outside this tool, named when only verify.py's run frame matched
    for frame, line in traceback.walk_stack(None):
        path = frame.f_code.co_filename
        if path.endswith("hook_audit.py"):
            continue
        if inner is None and "unicorn" not in path:
            inner = f"{Path(path).parent.name}/{Path(path).name}:{line}:{frame.f_code.co_name}"
        if "rv32" not in path:
            continue
        callee = frame.f_locals.get("name") or frame.f_locals.get("callback")
        label = f"{Path(path).name}:{line}:{frame.f_code.co_name}", callee if isinstance(callee, str) else None
        if path.endswith("verify.py"):
            fallback = fallback or (f"{label[0]} <- {inner}", label[1])
            continue
        if path.endswith("_callbacks.py") or "/rv32/" in path:
            return label
    return fallback or ("?", None)


def install(verify):
    shared = verify.shared
    uc = shared.uc
    const = uc.riscv_const if hasattr(uc, "riscv_const") else __import__("unicorn.riscv_const").riscv_const
    PC = const.UC_RISCV_REG_PC

    base_init = shared.Machine.__init__

    def init(self, path, target, track=False, mutate=False, *a, **k):
        base_init(self, path, target, track, mutate, *a, **k)
        self._audit = bool(track) and not mutate
        try:
            from elftools.elf.elffile import ELFFile
            with open(path, "rb") as stream:
                table = ELFFile(stream).get_section_by_name(".symtab")
                syms = sorted((s["st_value"], s["st_value"] + max(s["st_size"], 1), s.name)
                              for s in table.iter_symbols()
                              if s["st_info"]["type"] == "STT_FUNC" and s.name)
            REC.symbols[id(self)] = syms
        except Exception:  # symbol names are only labels
            REC.symbols[id(self)] = []
    shared.Machine.__init__ = init

    base_run = shared.Machine.run

    def run(self, args, memory, index):
        if not getattr(self, "_audit", False):
            return base_run(self, args, memory, index)
        events = []
        lo, hi = self.entry, self.entry + self.size
        cpu = self.cpu

        def on_read(u, access, address, size, value, data):
            pc = u.reg_read(PC)
            if lo <= pc < hi:
                events.append(("R", pc - lo, address, size, bytes(u.mem_read(address, size))))

        def on_write(u, access, address, size, value, data):
            pc = u.reg_read(PC)
            new = (value & ((1 << (8 * size)) - 1)).to_bytes(size, "little")
            if lo <= pc < hi:
                events.append(("B", pc - lo, address, size, new))
            else:
                old = bytes(u.mem_read(address, size))
                if old != new:
                    events.append(("G", f"{symbolize(self, pc)} [{arg_relation(u, address, const)}]",
                                   address, size, old, new))
        h1 = cpu.hook_add(uc.UC_HOOK_MEM_READ, on_read)
        h2 = cpu.hook_add(uc.UC_HOOK_MEM_WRITE, on_write)
        REC.current = (self, index, events)
        try:
            return base_run(self, args, memory, index)
        finally:
            REC.current = None
            cpu.hook_del(h1)
            cpu.hook_del(h2)
            REC.runs.append({"case": index, "hits": analyse(events)})
    shared.Machine.run = run

    base_emu = uc.Uc.emu_start

    def emu_start(self, *a, **k):
        REC.in_emu = True
        try:
            return base_emu(self, *a, **k)
        finally:
            REC.in_emu = False
    uc.Uc.emu_start = emu_start

    base_write = uc.Uc.mem_write

    def mem_write(self, address, data):
        cur = REC.current
        if REC.in_emu and cur is not None and cur[0].cpu is self:
            data_b = bytes(data)
            old = bytes(self.mem_read(address, len(data_b)))
            if old != data_b:
                where, callee = writer_frame()
                rel = arg_relation(self, address, const)
                cur[2].append(("P", (f"{where}:{callee}" if callee else where) + f" [{rel}]",
                               address, len(data_b), old, data_b))
        return base_write(self, address, data)
    uc.Uc.mem_write = mem_write


def analyse(events):
    read_before = {}   # byte -> body pc of the latest body read
    pending = {}       # byte -> (writer, read pc, old, new) after a foreign change
    hits = {}
    for ev in events:
        kind = ev[0]
        if kind == "R":
            _, pc, address, size, _ = ev
            for b in range(address, address + size):
                if b in pending:
                    writer, rpc, old, new = pending.pop(b)
                    key = (writer, rpc, pc)
                    h = hits.setdefault(key, {"writer": writer, "read_pc": hex(rpc), "reread_pc": hex(pc),
                                              "bytes": []})
                    h["bytes"].append([hex(b), old, new])
                read_before[b] = pc
        elif kind == "B":
            # The body's own store also fixes what the body knows the byte holds (a later re-read
            # after a foreign change is the same pattern), and it ends any pending window.
            _, pc, address, size, _ = ev
            for b in range(address, address + size):
                pending.pop(b, None)
                read_before[b] = pc
        else:
            _, writer, address, size, old, new = ev
            for i, b in enumerate(range(address, address + size)):
                if old[i] != new[i] and b in read_before:
                    pending[b] = (f"{'python' if kind == 'P' else 'guest'} {writer}", read_before[b], old[i], new[i])
    return list(hits.values())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="+")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    verify = load_verify()
    install(verify)
    for name in a.names:
        REC.runs = []
        receipt = a.out / f"{name}.receipt.json"
        sys.argv = ["verify.py", name, "--receipt", str(receipt)]
        try:
            verify.main()
        except SystemExit:
            pass
        outcome = json.loads(receipt.read_text()).get("outcome") if receipt.exists() else "no-receipt"
        hits = [dict(case=r["case"], **h) for r in REC.runs for h in r["hits"]]
        (a.out / f"{name}.json").write_text(json.dumps({"function": name, "outcome": outcome,
                                                        "runs": len(REC.runs), "hits": hits}, indent=1) + "\n")
        print(name, outcome, len(REC.runs), len(hits), flush=True)


if __name__ == "__main__":
    main()
