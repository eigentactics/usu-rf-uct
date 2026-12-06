#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Argument registers a retail function reads: upward-exposed a0..a7 uses.

A sequence runs real sibling bodies before a stubbed external, so the argument
registers that external's stub records beyond those the real callee reads hold
leftovers that differ between the retail and C images without meaning (the
seqdiff README, "Argument counts"). This module finds the real callee's body in
the pinned SDK archives (or the ESP32-C3 ROM ELF), disassembles it, and computes,
by backward liveness over its control-flow graph, which of a0..a7 it can read
before writing them on some path from its entry.

  * A direct call or tail call to a known function reads that function's argument
    registers (recursively; a cycle or an unknown callee counts as all eight).
  * An indirect call (jalr through a register) reads all eight: the target is not
    known. Calls define a0..a7 (caller-saved).
  * ret defines nothing and reads nothing (a0/a1 are results, not arguments).

The result over-approximates what the callee reads (an indirect call or an
unknown callee makes everything not yet written count as read), so using it to
*lower* a family ARITY never drops a register the retail callee reads.

  python3 -B tools/seqdiff/argregs.py NAME [NAME ...]
"""
import functools
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ARGS = tuple(f"a{i}" for i in range(8))
ALL = frozenset(ARGS)
IDF = Path(os.environ.get("IDF_PATH", Path.home() / "esp/esp-idf"))
ARCHIVE_DIRS = ("components/esp_wifi/lib/esp32c3", "components/esp_phy/lib/esp32c3",
                "components/esp_coex/lib/esp32c3", "components/bt/controller/lib_esp32c3_family/esp32c3")
ROM_GLOB = "esp-rom-elfs/*/esp32c3_rev3_rom.elf"
REG = re.compile(r"\b(zero|ra|sp|gp|tp|fp|t[0-6]|s[0-9]|s1[01]|a[0-7])\b")
LINE = re.compile(r"^\s*([0-9a-f]+):\s+(?:[0-9a-f]{4}(?: [0-9a-f]{4})?\s+|[0-9a-f]{8}\s+)?([a-z][\w.]*)\s*(.*)$")
STORES = {"sb", "sh", "sw", "sd", "fsw", "fsd", "c.sw", "c.swsp"}
BRANCHES = {"beq", "bne", "blt", "bge", "bltu", "bgeu", "beqz", "bnez", "blez", "bgez", "bltz", "bgtz",
            "bgt", "ble", "bgtu", "bleu"}
CALLER_SAVED = frozenset(ARGS)
# Variadic callees: a call reads their fixed parameters only. Their prologues spill
# a1..a7 for va_arg, which would otherwise count as reads of every register. The
# values a caller passes as varargs are ones it computed, so they are writes in the
# caller before the call (a caller's own incoming a4..a7 forwarded unmoved into the
# same vararg slot would be missed; documented in the README).
# Runtime and libc routines (libgcc / ROM newlib), by their C signatures.
KNOWN = {"memset": 3, "memcpy": 3, "memmove": 3, "memcmp": 3, "strlen": 1, "strcmp": 2, "strncmp": 3,
         "strcpy": 2, "strncpy": 3, "__ctzsi2": 1, "__clzsi2": 1, "__popcountsi2": 1, "__udivsi3": 2,
         "__umodsi3": 2, "__divsi3": 2, "__modsi3": 2, "__mulsi3": 2, "__muldi3": 4, "__udivdi3": 4,
         "__divdi3": 4, "__umoddi3": 4, "__moddi3": 4, "__ashldi3": 3, "__lshrdi3": 3, "__ashrdi3": 3}
VARIADIC = {"wifi_log": 4, "ets_printf": 1, "printf": 1, "esp_rom_printf": 1, "phy_printf": 1,
            "coexist_printf": 1, "esp_log_write": 3, "esp_log": 2, "sprintf": 2, "snprintf": 3}


def _tool(name):
    found = shutil.which(f"riscv32-esp-elf-{name}")
    if found:
        return found
    hits = sorted((Path.home() / ".espressif/tools/riscv32-esp-elf").glob(f"*/riscv32-esp-elf/bin/riscv32-esp-elf-{name}"))
    if not hits:
        raise FileNotFoundError(f"riscv32-esp-elf-{name}")
    return str(hits[-1])


def _cache():
    d = Path(os.environ.get("SEQDIFF_ARGREGS_CACHE", Path.home() / ".cache/c3-seqdiff-argregs"))
    d.mkdir(parents=True, exist_ok=True)
    return d


@functools.lru_cache(maxsize=None)
def _index():
    """{global function name: (kind, path, member)}: SDK archive members, then ROM."""
    out = {}
    for rel in ARCHIVE_DIRS:
        for arch in sorted((IDF / rel).glob("*.a")):
            text = subprocess.run([_tool("nm"), "-A", "--defined-only", str(arch)], capture_output=True,
                                  text=True).stdout
            for line in text.splitlines():
                m = re.match(r"^(.*?):(.*?):\s*[0-9a-f]+ ([TtW]) (\S+)$", line)
                if m and m.group(3) in "TW":
                    out.setdefault(m.group(4), ("ar", str(arch), m.group(2)))
    for n, w in _index_rom().items():
        out.setdefault(n, w)
    return out


@functools.lru_cache(maxsize=None)
def _rom_index():
    return {n: w for n, w in _index_rom().items()}


@functools.lru_cache(maxsize=None)
def _index_rom():
    out = {}
    rom = sorted((Path.home() / ".espressif/tools").glob(ROM_GLOB))
    if rom:
        text = subprocess.run([_tool("nm"), "--defined-only", str(rom[-1])], capture_output=True, text=True).stdout
        for line in text.splitlines():
            parts = line.split()
            if len(parts) == 3 and parts[1] in "TtW":
                out.setdefault(parts[2], ("rom", str(rom[-1]), None))
    return out


@functools.lru_cache(maxsize=None)
def _disassembly(kind, path, member):
    """{function name: [(addr, mnemonic, operands, reloc symbol or None)]} for one object."""
    if kind == "ar":
        key = _cache() / (Path(path).name + "-" + member + ".dis")
        if not key.exists():
            obj = subprocess.check_output(["ar", "p", path, member])
            tmp = key.with_suffix(".o")
            tmp.write_bytes(obj)
            key.write_text(subprocess.run([_tool("objdump"), "-dr", "--no-show-raw-insn", str(tmp)],
                                          capture_output=True, text=True).stdout)
            tmp.unlink()
    else:
        key = _cache() / "rom.dis"
        if not key.exists():
            key.write_text(subprocess.run([_tool("objdump"), "-d", "--no-show-raw-insn", path],
                                          capture_output=True, text=True).stdout)
    out, current, last = {}, None, None
    labels = {}
    if kind == "ar":
        lab = key.with_suffix(".labels")
        if not lab.exists():
            obj = subprocess.check_output(["ar", "p", path, member])
            tmp = key.with_suffix(".o")
            tmp.write_bytes(obj)
            lab.write_text(subprocess.run([_tool("readelf"), "-sW", str(tmp)], capture_output=True, text=True).stdout)
            tmp.unlink()
        for line in lab.read_text().splitlines():
            parts = line.split()
            if len(parts) >= 8 and parts[7].startswith(".L"):
                labels[parts[7]] = int(parts[1], 16)
    out[None] = labels
    for line in key.read_text().splitlines():
        m = re.match(r"^[0-9a-f]+ <([^>]+)>:$", line)
        if m and m.group(1).startswith(".L"):
            # A local label inside the current function (objects that keep .L
            # symbols, such as libmesh's, print "00000016 <.L2759>:"): the body
            # continues. Opening a new "function" here would cut the body at its
            # first label and under-count the registers it reads.
            continue
        if m:
            current = out.setdefault(m.group(1), [])
            last = None
            continue
        if current is None:
            continue
        r = re.match(r"^\s*[0-9a-f]+: (R_RISCV_\w+)\s+(\S+)", line)
        if r:
            if last is not None and r.group(1) in ("R_RISCV_CALL", "R_RISCV_CALL_PLT", "R_RISCV_JAL",
                                                  "R_RISCV_BRANCH", "R_RISCV_RVC_JUMP", "R_RISCV_RVC_BRANCH"):
                sym = re.sub(r"[+-]0x[0-9a-f]+$", "", r.group(2))
                current[last] = current[last][:3] + (sym,)
            continue
        m = LINE.match(line)
        if m:
            ops = re.sub(r"\s*#.*$", "", m.group(3)).strip()
            current.append((int(m.group(1), 16), m.group(2), ops, None))
            last = len(current) - 1
    return out


def _target(ops):
    m = re.search(r"\b([0-9a-f]+)\s*<([^>]+)>", ops)
    if m:
        return int(m.group(1), 16), m.group(2)
    m = re.search(r"(?:^|,)\s*(?:0x)?([0-9a-f]+)\s*$", ops)
    return (int(m.group(1), 16), None) if m else (None, None)


def _regs(ops):
    return REG.findall(re.sub(r"<[^>]*>", "", ops))


def exposed(name, _stack=()):
    return analyse(name, _stack)[0]


@functools.lru_cache(maxsize=None)
def analyse(name, _stack=(), _where=None):
    """(frozenset of a0..a7 the function can read before writing, reasons): the
    reasons list every approximation that made the set larger than exact (an
    indirect call, an unknown callee, recursion). Empty reasons: exact."""
    if name in KNOWN:
        return frozenset(ARGS[:KNOWN[name]]), ()
    if name in _stack:
        return ALL, ("recursion " + name,)
    # A file-local callee (trcResumeAmpdu.constprop.0) is found in the caller's object.
    # "rom:NAME" names the ESP32-C3 ROM's routine where an archive defines the same name.
    if name.startswith("rom:"):
        name = name[4:]
        where = _rom_index().get(name)
    else:
        where = _where if _where and name in _disassembly(*_where) else _index().get(name)
    if where is None:
        return ALL, ("unknown " + name,)
    body = _disassembly(*where).get(name)
    if not body:
        return ALL, ("no body " + name,)
    stack = _stack + (name,)
    reasons = set()
    labels = _disassembly(*where)[None]

    def callee_uses(callee):
        if callee in VARIADIC:
            return set(ARGS[:VARIADIC[callee]])
        if not callee:
            reasons.add("indirect call in " + name)
            return set(ALL)
        got, why = analyse(callee, stack, where)
        reasons.update(why)
        return set(got)

    addrs = {a: i for i, (a, _, _, _) in enumerate(body)}
    n = len(body)
    uses, defs, succ = [None] * n, [None] * n, [None] * n
    pending = {}  # register -> call symbol set by a relocated auipc
    for i, (addr, mn, ops, sym) in enumerate(body):
        # A branch or jump target is a hex offset ("bltu a1,a4,a6 <.L91>"): never a register.
        regs = _regs(ops.rsplit(",", 1)[0] if "," in ops else "") if (mn in BRANCHES or mn in ("j", "jal")) else _regs(ops)
        u, d, s = set(), set(), [i + 1] if i + 1 < n else []
        if mn == "auipc":
            d = {regs[0]} if regs else set()
            if sym:
                pending[regs[0]] = sym
        elif mn in STORES:
            u = set(regs)
        elif mn in BRANCHES:
            u = set(regs)
            tgt, label = _target(ops)
            if sym and sym.startswith(".L"):
                tgt, sym = labels.get(sym), None
            if sym and sym != name:
                u |= callee_uses(sym)   # a branch tail into another function
            elif tgt in addrs:
                s = s + [addrs[tgt]]
        elif mn in ("j", "jal") and len(regs) == 0 or (mn == "jal" and regs == ["ra"]) or (mn == "jal" and regs == ["zero"]):
            tgt, label = _target(ops)
            if sym and sym.startswith(".L"):
                tgt, sym, label = labels.get(sym), None, name
            call = mn == "jal" and regs != ["zero"]
            callee = sym or (label.split("+")[0] if label else None)
            inside = tgt in addrs and (callee is None or callee == name or sym is None and label and label.startswith(name + "+"))
            if call:
                u = callee_uses(callee)
                d = set(CALLER_SAVED)
            elif inside:
                s = [addrs[tgt]]
            else:
                u = callee_uses(callee)
                s = []
        elif mn == "jal":
            # jal rd, target with an explicit link register other than ra/zero
            d = {regs[0]}
            tgt, _ = _target(ops)
            s = [addrs[tgt]] if tgt in addrs else []
        elif mn == "ret":
            s = []
        elif mn in ("jr", "jalr"):
            m = re.match(r"^(?:(\w+),\s*)?(?:(-?\d+)\()?(\w+)\)?$", ops)
            link = "ra" if mn == "jalr" else "zero"
            base = regs[-1] if regs else "ra"
            if m:
                if m.group(1):
                    link = m.group(1)
                base = m.group(3)
            callee = pending.get(base)
            if mn == "jr" and base == "ra" and callee is None:
                s = []                                   # return
            else:
                u = callee_uses(callee)
                u |= {base} if base in ALL else set()
                if link == "zero":
                    s = []                               # tail call
                else:
                    d = set(CALLER_SAVED)
        elif mn.startswith("csr"):
            if mn in ("csrw", "csrs", "csrc", "csrwi", "csrsi", "csrci"):
                u = set(regs)
            elif regs:
                d, u = {regs[0]}, set(regs[1:])
        elif mn in ("fence", "fence.i", "ecall", "ebreak", "nop", "wfi", "mret", "unimp", "c.unimp"):
            pass
        else:
            if regs:
                d, u = {regs[0]}, set(regs[1:])
        if mn != "auipc":
            for r in d:
                pending.pop(r, None)
        uses[i], defs[i], succ[i] = frozenset(u) & ALL, frozenset(d) & ALL, s
    live = [frozenset()] * n
    changed = True
    while changed:
        changed = False
        for i in range(n - 1, -1, -1):
            out = frozenset().union(*(live[j] for j in succ[i])) if succ[i] else frozenset()
            new = uses[i] | (out - defs[i])
            if new != live[i]:
                live[i], changed = new, True
    return (live[0] if n else ALL), tuple(sorted(reasons))


def arity(name):
    """Argument registers the retail body reads (1 + the highest exposed aN), or
    None unless the analysis was exact (no indirect call, unknown callee or
    recursion anywhere below it): callers then keep their own count."""
    got, reasons = analyse(name)
    if reasons:
        return None
    return 1 + max(int(r[1]) for r in got) if got else 0


if __name__ == "__main__":
    for n in sys.argv[1:]:
        got, why = analyse(n)
        print(n, arity(n), sorted(got), list(why)[:6])
