#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Prepare fixtures for libphy.a bodies automatically, for the families/phy_auto.py family.

For one body this derives the declaration and callee facts from the pinned code, searches cases,
sweeps the retail mutations and classifies the survivors it can prove equivalent:
  declaration  an ESP-IDF header (esp_phy, esp_rom) or the C3 reconstruction of the same function, if it
               covers the argument registers the S3 body reads (catalog.args_read); else one uint32_t
               per such register, marked generic
  result       compared by default; void only on positive evidence: a void declaration (ESP-IDF or
               C3), or callers exist in the pinned archives or the ROM, none can read a10 after the
               call, and the body's address is never taken.  A result still in a10 at the caller's
               next call is read only if that callee's own code reads a2 (passed_on).  The evidence
               is recorded per body.
  callees      one integer kind per argument register the callee's own body reads: a pinned archive
               body, a ROM function (rom.py), or the ROM function behind a g_phyFuns slot (only if every
               libphy override of the slot reads the same registers); a stack pointer argument is
               compared as the bytes the body wrote behind it; memcpy and memset are performed;
               a callee's results are drawn from the values its own body can return
  cases        random draws (fixed seed per body) over argument values, arena seeds, zero or
               all-ones state tables, MMIO read models for the registers the body touches and
               results for the callees it reaches; kept: one per distinct path, plus one per
               retail mutation that the kept cases do not catch; wide inputs and upper argument
               bits; every call of a repeated callee returning a different word; and a callee
               changing a word the body loads again after the call (what a callee can reach: Reach)
  survivors    class (a) with the argument equiv.py derives, where it derives one
It writes families/searched/libphy/<name>.json with a status.  Only "ready" bodies (preflight
passes: every branch outcome taken, no pointer lint, every survivor classified) join the family;
the others keep their reason and wait for hand work.

Usage: phy_prepare.py [NAME ...] [--jobs N] [--pool N]        (default: every libphy body not in another family)
"""
if __package__ in (None, ""):
    import sys
    from pathlib import Path
    _here = Path(__file__).resolve().parent
    sys.path[:] = [p for p in sys.path if Path(p or ".").resolve() != _here]
    sys.path.insert(0, str(_here.parent))
    __package__ = "oracle"

import argparse
import collections
import functools
import importlib.util
import itertools
import json
import os
import random
import re
import tempfile
import time
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from . import build as builder
from . import case_search, catalog, engines, equiv, insn, layout, objfile, packet, rom, sweep, targets, verify
from .machine import Machine, digest, observe

ARCHIVE = "libphy.a"
OUT = layout.HERE / "families" / "searched" / "libphy"
# Hand-written case seeds (published authored inputs, no retail observations): families/seeds/libphy/NAME.json holds
# {"cases": [...], "notes": {...}} in the stored encoding.  Every search carries them first, like the cases of a stored
# fixture; one the retail body cannot run inside the fixture's domain is dropped as any carried case is.  They exist
# for mutants a random draw does not reach (a callee result between two thresholds, an exact MMIO bit pattern).
SEEDS = layout.HERE / "families" / "seeds" / "libphy"
VALUES = (0, 1, 2, 3, 4, 5, 7, 8, 0xF, 0x10, 0x1F, 0x20, 0x3F, 0x40, 0x7F, 0x80, 0xFF, 0x100, 0x1FF, 0x3FF, 0x7FF, 0xFFF, 0x7FFF,
          0x8000, 0xFFFF, 0x10000, 0xFFFFFF, 0x7FFFFFFF, 0x80000000, 0xFFFFFF00, 0xFFFFFFFF)
RESULTS = (0, 1, 2, 3, 0xFF, 0x100, 0xFFFF, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF)
BOUND = 30000
# Per-body hints for bodies the generic draw cannot run (s3-phy-infra, 2026-12-05).  Only the bodies named here are
# affected; every other body draws exactly as before.
#   POINTER_ARGS   argument positions (6 and up: stack words) that are always arena pointers, one region each: the
#                  body dereferences them unconditionally, so a drawn integer faults on every case
#   SIZING_DRAWS   draws of the stack-pointer sizing probe (default SIZING_DEFAULT), for a body whose calls passing a frame
#                  pointer sit on paths the first 150 draws do not reach
#   EXTRA_CALLEES  argument kinds of a libc callee the ROM scan has no body for (sprintf: destination, format)
POINTER_ARGS = {"get_tx_gain_value": (3, 4, 5, 6, 7, 8),      # a5..a7 (s8i / s16i), stack words 0..2 (tables)
                "ram_wifi_get_tx_gain": (2, 8, 9, 10),        # a4 (l8ui), stack words 2..4 (s8i / s16i / s8i through them)
                "ram_bt_get_tx_gain": (6, 7)}                 # stack words 0 and 1 (s8i through them)
SIZING_DRAWS = {"register_chipv7_phy": 2000, "wr_rx_gain_mem": 2000}
SIZING_DEFAULT = 400            # s3-phy-cases: pointer draws reach more calls; the probe looks longer (was 150)
EXTRA_CALLEES = {"get_phy_version_str": {"sprintf": "if"}}


@functools.lru_cache(maxsize=None)
def c3_prototypes():
    """{C3 function: (return type, parameters)} from the C3 catalog (read only)."""
    path = layout.REPO / "tools" / "rv32-capacity" / "catalog.py"
    if not path.is_file():
        return {}
    spec = importlib.util.spec_from_file_location("s3oracle_c3_catalog", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return {name: (row[1], row[2]) for name, row in module.TARGETS.items()}


@functools.lru_cache(maxsize=None)
def phy_map():
    path = layout.REPO / "targets" / "esp32s3" / "phy-map" / "phy_map.json"
    return json.loads(path.read_text())["archives"][ARCHIVE]["symbols"] if path.is_file() else {}


def _incoming(code, entry, register=2, indirect=None):
    """What a callee's own code does with one incoming argument register (a2..a7):
    (read before written on some path, written before every return, offset of its first write or None).
    (True, False, None) where the code cannot be followed: an instruction that is not decoded, a jump table
    without its targets, control leaving the decoded code, or a call other than call8/callx8 (only those leave
    the caller's a0..a7 alone)."""
    by_pc = {one.pc: one for one in code}
    loop_back = {one.ops[-1]: one.pc + one.size for one in code if one.name in insn.LOOPS}
    written_at, work = {entry: False}, [entry]
    read, returns, untouched_return = False, 0, False
    writes_at = sorted(one.pc for one in code if one.name and register in insn.roles(one.name, one.ops)[1])
    while work:
        pc = work.pop()
        one, written = by_pc.get(pc), written_at[pc]
        if one is None or one.name is None or (one.name in insn.CALLS and one.name not in ("call8", "callx8")):
            return True, False, None
        reads, writes = insn.roles(one.name, one.ops)
        if register in reads and not written:
            read = True
        after = written or register in writes
        fall = one.pc + one.size
        if one.name in insn.RETURNS:
            returns += 1
            untouched_return = untouched_return or not after
            successors = []
        elif one.name == "j":
            successors = [one.ops[-1]]
        elif one.name == "jx":
            if indirect is None:
                return True, False, None
            successors = list(indirect)
        elif one.name in insn.BRANCHES or one.name in insn.LOOPS:
            successors = [fall, one.ops[-1]]
        else:
            successors = [fall]
        if fall in loop_back and one.name not in insn.RETURNS and one.name != "j":
            successors.append(loop_back[fall])
        for nxt in successors:
            merged = after if nxt not in written_at else written_at[nxt] and after
            if nxt not in written_at or merged != written_at[nxt]:
                written_at[nxt] = merged
                work.append(nxt)
    first = writes_at[0] - entry if writes_at else None
    return read, bool(returns) and not untouched_return, first


@functools.lru_cache(maxsize=None)
def _definitions(name):
    """[(where, code, entry, indirect targets or None)] for every definition of a function: each pinned archive
    body of that name, and the ROM function of that name."""
    out = []
    for archive in catalog.PINNED_ARCHIVES:
        try:
            body = catalog.find(name, archive)
        except (KeyError, ValueError, OSError):
            continue
        out.append((archive, catalog.instructions(body), body["offset"], catalog.branch_targets(body)))
    by_name, _ = rom.symbols()
    if name in by_name and 0x40000000 <= by_name[name][0] < 0x40060000:
        address, size = by_name[name]
        try:
            _, section = rom._bytes_at(address, 1)
            out.append(("ROM", insn.follow(section.data, section.addr, address, address + (size or 0x400)), address, None))
        except KeyError:
            pass
    return out


@functools.lru_cache(maxsize=None)
def passed_on(callee, position=0):
    """A result that is still in a10 + position when the caller makes its next call arrives in that callee's
    a2 + position.  (read, overwritten, text): does the callee read it (before writing the register, on some
    path), does it write the register before every return, and the fact in words.  `callee` is a function name
    or ("slot", offset) for a g_phyFuns slot, which is its ROM function and, where libphy overrides the slot,
    that override as well.  Fail closed: an unknown callee, a slot that is not resolved or that something else
    may write, and code that cannot be followed all count as a read."""
    register = 2 + position
    if isinstance(callee, tuple):
        offset = callee[1]
        rom_name = {o: n for o, n, _ in rom.phyfuns()}.get(offset)
        writers = rom.slot_writers()
        if rom_name is None or writers["unknown"] or any(row["function"] != rom.OVERRIDER[1] or row["value"] != rom.overrides().get(offset)
                                                         for row in writers["writes"] if row["offset"] in (offset, None)):
            return True, False, f"g_phyFuns slot {offset:#x} is not resolved"
        names, label = [rom_name] + ([rom.overrides()[offset]] if offset in rom.overrides() else []), f"g_phyFuns slot {offset:#x} ("
    elif callee:
        names, label = [callee], ""
    else:
        return True, False, "the callee is not known"
    read, overwritten, parts = False, True, []
    for name in names:
        found = _definitions(name)
        if not found:
            return True, False, f"{name} has no code in the pinned archives or the ROM"
        for where, code, entry, indirect in found:
            reads, writes, first = _incoming(code, entry, register, indirect)
            read, overwritten = read or reads, overwritten and writes
            parts.append(f"{name}" + (f" [{where}]" if len(found) > 1 or isinstance(callee, tuple) else "") + ": "
                         + (f"reads a{register} before writing it, or cannot be followed" if reads else
                            f"writes a{register} at +{first:#x} before any read" + ("" if writes else ", but not on every path to a return")
                            if first is not None else f"neither reads nor writes a{register}"))
    return read, overwritten, label + "; ".join(parts) + (")" if label else "")


def _shape(code, index, register, joins, depth=0):
    """How the caller formed `register` before code[index]: ("z", bits, how) zero-extended, ("s", bits,
    how) sign-extended, ("c", value, how) a constant, or None (raw bits, or not known).  Walks back
    through the straight-line code only: a join, a jump, or a call that does not preserve the
    register ends the walk with None."""
    position = index
    while position > 0:
        previous = code[position - 1]
        if code[position].pc in joins or previous.name is None or previous.name in ("j", "jx") or previous.name in insn.RETURNS:
            return None
        if previous.pc + previous.size != code[position].pc:
            return None
        if previous.name in insn.CALLS:
            if register >= 8 or previous.name not in ("call8", "callx8"):
                return None
        else:
            name, ops = previous.name, previous.ops
            _, writes = insn.roles(name, ops)
            if register in writes:
                if name == "extui":
                    return ("z", ops[3], "extui")
                if name in ("l8ui", "l16ui"):
                    return ("z", 8 if name == "l8ui" else 16, name)
                if name == "l16si":
                    return ("s", 16, name)
                if name == "sext":
                    return ("s", ops[2] + 1, "sext")
                if name in ("movi", "movi.n"):
                    return ("c", ops[1], "movi")
                if name == "srli" and ops[2]:
                    return ("z", 32 - ops[2], "srli")
                if depth < 4 and (name == "mov.n" or (name == "or" and ops[1] == ops[2])):
                    return _shape(code, position - 1, ops[1], joins, depth + 1)
                return None
        position -= 1
    return None


def _result_walk(code, by_pc, loop_back, start, target_at, at):
    """Is the result of the call whose return address is `start` read on any path?  (read, notes).
    A walk of the caller's control-flow graph from the call, every successor, to a fixed point (round 8): a
    path ends where a10 is written or the function returns; the result is read if on ANY path
      * an instruction reads a10;
      * a later call8/callx8 is reached and its callee reads a2 before writing it (passed_on) - where the callee
        writes a2 before every return the path ends there, and where it may leave a2 alone the value is back in
        a10 and the path goes on;
    and, fail closed, if a path reaches an indirect jump, an instruction that is not decoded, a call form that
    is not modelled, a callee that is not known, or leaves the decoded code."""
    notes, seen, work = [], set(), [start]
    while work:
        pc = work.pop()
        if pc in seen:
            continue
        seen.add(pc)
        one = by_pc.get(pc)
        if one is None:
            return True, [("read", f"a path leaves the decoded code at {at(pc)} with a10 unchanged")]
        if one.name is None:
            return True, [("read", f"an instruction at {at(pc)} is not decoded")]
        if one.name in insn.RETURNS:
            continue
        reads, writes = insn.roles(one.name, one.ops)
        if 10 in reads:
            return True, [("read", f"a10 is read by `{one.text.split(', 0x4')[0]}` at {at(pc)}")]
        if one.name in insn.CALLS:
            if one.name not in ("call8", "callx8"):
                return True, [("read", f"a10 reaches `{one.name}` at {at(pc)}, a call form that is not modelled")]
            read, overwritten, fact = passed_on(target_at.get(pc))
            text = f"a10 reaches the call at {at(pc)} as its first argument; {fact}"
            if read:
                return True, [("read", text)]
            notes.append(("passed", text if overwritten else text + "; it comes back in a10"))
            if overwritten:
                continue
        elif one.name == "jx":
            return True, [("read", f"an indirect jump at {at(pc)} is reached with a10 unchanged")]
        elif 10 in writes:
            continue
        work.extend(equiv.successors(one, loop_back))
    return False, notes


def _scan(code, symbol_of, called_literal, direct, events, taken, where="", base=0):
    """Walk one function linearly, following which register holds a function address, the g_phyFuns
    table or one of its slots.  Appends (callee, result read, shapes of a10..a15, notes) to `events` and adds
    to `taken` every function whose address is used for anything but an immediate call.  Whether the result
    of each call is read is decided by _result_walk over the function's control-flow graph; `notes` say why:
    ("read", text) or ("passed", text), with `where` and offsets from `base`."""
    over = rom.overrides()
    held = {}
    joins = {one.ops[-1] for one in code if one.name and (one.name in insn.BRANCHES or one.name in insn.LOOPS or one.name == "j")}
    joins |= {one.pc + one.size for one in code if one.name in insn.LOOPS}
    if any(one.name == "jx" for one in code):
        joins = {one.pc for one in code}              # a jump table: any instruction may be a target
    shapes = lambda position: tuple(_shape(code, position, register, joins) for register in range(10, 16))
    at = lambda pc: f"{where}+{pc - base:#x}"
    mine, target_at = [], {}                          # target_at: pc of a call -> its callee (a name, ("slot", offset) or None)
    for position, one in enumerate(code):
        if one.name is None:
            held = {}
            continue
        reads, writes = insn.roles(one.name, one.ops)
        # Only call8/callx8 put the arguments in a10..a15 and the result in a10.  Any other call counts as a caller
        # that reads the result and passes raw bits: it is evidence of nothing (fail closed).
        if one.name in ("callx8", "callx4", "callx12", "callx0"):
            tag = held.get(one.ops[0])
            target_at[one.pc] = tag[1] if tag and tag[0] == "fn" else ("slot", tag[1]) if tag and tag[0] == "slot" else None
            callee = tag[1] if tag and tag[0] == "fn" else over.get(tag[1]) if tag and tag[0] == "slot" else None
            if callee:
                mine.append((callee, one, position, one.name == "callx8"))
            held = {r: t for r, t in held.items() if r < 8 and r != one.ops[0]} if one.name == "callx8" else {}
            continue
        if one.name in ("call8", "call4", "call12", "call0"):
            target_at[one.pc] = direct(one)
            if direct(one):
                mine.append((direct(one), one, position, one.name == "call8"))
            held = {r: t for r, t in held.items() if r < 8} if one.name == "call8" else {}
            continue
        for register in reads:                       # a function address used other than by a call
            tag = held.get(register)
            if tag and tag[0] == "fn" and one.name != "mov.n":
                taken.add(tag[1])
        new = None
        if one.name == "l32r":
            name = symbol_of(one)
            if name in ("g_phyFuns", "rom_phyFuns"):
                new = ("var", name)
            elif name:
                new = ("fn", name)
        elif one.name in ("l32i", "l32i.n"):
            source = held.get(one.ops[1])
            if source and source[0] == "var" and one.ops[2] == 0:
                new = ("table",)
            elif source and source[0] == "table":
                new = ("slot", one.ops[2])
        elif one.name == "mov.n":
            new = held.get(one.ops[1])
        for register in writes:
            held.pop(register, None)
        if new and writes:
            held[next(iter(writes))] = new
    by_pc = {one.pc: one for one in code}
    loop_back = {one.ops[-1]: one.pc + one.size for one in code if one.name in insn.LOOPS}
    for callee, one, position, windowed8 in mine:
        if windowed8:
            read, notes = _result_walk(code, by_pc, loop_back, one.pc + one.size, target_at, at)
            notes = [(kind, f"{at(one.pc)}: {text}") for kind, text in notes]
            events.append((callee, read, shapes(position), tuple(notes)))
        else:
            events.append((callee, True, (None,) * 6, (("read", f"{at(one.pc)}: {one.name} is not a call8/callx8"),)))


@functools.lru_cache(maxsize=None)
def call_facts():
    """({callee: [calls, calls whose result is read]}, {functions whose address is taken}) over every
    body of the pinned archives and every function of the ROM ELF, including calls through g_phyFuns
    slots that libphy overrides (rom.overrides)."""
    events, taken = _call_events()
    out = {}
    for callee, read, _, _ in events:
        row = out.setdefault(callee, [0, 0])
        row[0] += 1
        row[1] += read
    return out, taken


@functools.lru_cache(maxsize=None)
def call_notes():
    """{callee: dict(readers=[why each call that counts as a read does], passed=[where a result reached the next
    call in a10 and what that callee does with a2])} over the same code as call_facts."""
    out = {}
    for callee, _, _, notes in _call_events()[0]:
        for kind, text in notes:
            out.setdefault(callee, dict(readers=[], passed=[]))["readers" if kind == "read" else "passed"].append(text)
    return out


@functools.lru_cache(maxsize=None)
def arg_facts():
    """{callee: [shapes of a10..a15 at each call site]} (see _shape) over the same code as call_facts."""
    out = {}
    for callee, _, shapes, _ in _call_events()[0]:
        out.setdefault(callee, []).append(shapes)
    return out


def narrow_arguments(name, needed, declared=None):
    """Arguments whose domain is their low N bits, on positive evidence only (integrator rule,
    2026-12-04): every pinned caller extends the register before the call and the body's address is
    never taken.  A narrow source type alone is not evidence, nor is the ABI's promotion convention.
    {index: dict(kind "z" or "s", bits, basis, sites)}; `declared` {index: "type (source)"} is cited
    where the evidence holds."""
    sites = arg_facts().get(name, [])
    _, taken = call_facts()
    if not sites or name in taken or name in rom.overrides().values():
        return {}
    out = {}
    for index in range(min(needed, 6)):
        shapes = [site[index] for site in sites]
        if any(shape is None for shape in shapes):
            continue
        zero = [bits for kind, bits, _ in shapes if kind == "z"]
        sign = [bits for kind, bits, _ in shapes if kind == "s"]
        constants = [value for kind, value, _ in shapes if kind == "c"]
        if sign:
            # Sign-extending callers are evidence too, but the prover has no fact for "a sign-extended N-bit value",
            # so a survivor that depends on the other bits could not be argued: the argument stays fully in the domain.
            continue
        if not zero:
            # Only constants: the callers show the values they pass, not a width.  A width needs at least one
            # caller that extends a computed value; constants then only have to fit it.
            continue
        kind, bits = "z", max(zero)
        fits = all(0 <= value < (1 << bits) for value in constants)
        if not fits or bits >= 32:
            continue
        how = {}
        for shape in shapes:
            label = f"movi {shape[1]}" if shape[0] == "c" else f"{shape[2]} {shape[1]}"
            how[label] = how.get(label, 0) + 1
        forms = ", ".join(f"{label} x{count}" for label, count in sorted(how.items()))
        said = (declared or {}).get(index)
        basis = ((f"declared {said} in the source and " if said else "") +
                 f"every pinned caller extends a{2 + index} ({len(sites)} call(s): {forms}); address never taken")
        out[index] = dict(kind=kind, bits=bits, basis=basis, sites=[list(shape) for shape in shapes])
    return out


@functools.lru_cache(maxsize=None)
def _call_events():
    events, taken = [], set()
    functions = {name for name, row in catalog.global_symbols().items() if row[0] == "func"}
    for archive in catalog.PINNED_ARCHIVES:
        try:
            table = catalog.members(archive)
        except (OSError, ValueError):
            continue
        for member, obj in table.items():
            for section in obj.sections:             # function pointers kept in data
                if section.kind in ("rodata", "data"):
                    taken.update(r.symbol.name for r in obj.relocs(section) if r.type == objfile.R_XTENSA_32 and r.symbol.name in functions)
        for body in catalog.load()["bodies"]:
            if body["archive"] != archive:
                continue
            obj = table[body["member"]]
            section = obj.section(body["section"])
            relocs = obj.relocs(section)
            pool = {r.offset: r.symbol.name for r in relocs if r.type == objfile.R_XTENSA_32}
            direct = {r.offset: r.symbol.name for r in relocs if r.type == objfile.R_XTENSA_SLOT0_OP and r.symbol.type == objfile.STT_FUNC}
            keep = functions | {"g_phyFuns", "rom_phyFuns"}
            _scan(catalog.instructions(body), lambda one: pool.get(one.ops[1]) if pool.get(one.ops[1]) in keep else None,
                  None, lambda one: direct.get(one.pc), events, taken, f"{archive} {body['names'][0]}", body["offset"])
    by_name, by_address = rom.symbols()
    for name, (address, size) in sorted(by_name.items()):
        if not 0x40000000 <= address < 0x40060000 or not size:
            continue
        try:
            data, section = rom._bytes_at(address, 1)
        except KeyError:
            continue
        code = insn.follow(section.data, section.addr, address, address + size)

        def symbol_of(one):
            try:
                word = int.from_bytes(rom._bytes_at(one.ops[1], 4)[0], "little")
            except KeyError:
                return None
            found = by_address.get(word)
            return found if found in ("g_phyFuns", "rom_phyFuns") or (found and 0x40000000 <= word < 0x40060000) else None
        _scan(code, symbol_of, None, lambda one: by_address.get(one.ops[0]), events, taken, f"ROM {name}", address)
    return events, taken


@functools.lru_cache(maxsize=None)
def idf_declarations():
    """{function: (return type, parameters, header)} from the ESP-IDF esp_phy and esp_rom headers."""
    import re
    out = {}
    pattern = re.compile(r"^[ \t]*((?:const\s+|unsigned\s+|signed\s+|struct\s+)*[A-Za-z_]\w*(?:\s*\*+)?)\s*\b([A-Za-z_]\w*)\s*\(([^;{}()]*)\)\s*;", re.M)
    for component in ("esp_phy", "esp_rom"):
        for path in sorted((layout.idf_path() / "components" / component).rglob("*.h")):
            try:
                text = path.read_text(errors="replace")
            except OSError:
                continue
            for ret, name, params in pattern.findall(text):
                if ret.split()[-1] not in ("return", "else", "typedef"):
                    out.setdefault(name, (" ".join(ret.split()), " ".join(params.split()), str(path.relative_to(layout.idf_path()))))
    return out


def c3_declaration(name):
    """(return type, parameters, source path) of the C3 reconstruction of the same function, if any."""
    import re
    row = phy_map().get(name, {})
    source = row.get("c3_source")
    if not source or not (layout.REPO / source).is_file():
        return None
    c3_name = row.get("c3_name") or name
    found = re.search(r"^([A-Za-z_][\w \t\*]*?)\b" + re.escape(c3_name) + r"\s*\(([^(){};]*)\)\s*\{", (layout.REPO / source).read_text(), re.M)
    return (" ".join(found[1].split()), " ".join(found[2].split()), source) if found else None


def _split(params):
    """The parameters of a parameter list, split at its top-level commas."""
    out, depth, start = [], 0, 0
    text = params.strip()
    if text in ("", "void"):
        return []
    for position, char in enumerate(text):
        depth += char == "("
        depth -= char == ")"
        if char == "," and depth == 0:
            out.append(text[start:position])
            start = position + 1
    return out + [text[start:]]


def _count(params):
    return 0 if params.strip() in ("", "void") else params.count(",") + 1


def derive(name):
    """The target fields of one libphy body, each with the evidence it rests on."""
    body = catalog.find(name, ARCHIVE)
    reads, complete = catalog.args_read(body)
    needed = max(reads) - 1 if reads else 0
    idf, c3 = idf_declarations().get(name), c3_declaration(name)
    # Declaration: an ESP-IDF header, else the C3 reconstruction, each only if it covers the argument
    # registers the S3 body reads; else generic.
    candidates = [(idf[0], idf[1], "idf:" + idf[2])] if idf else []
    candidates += [(c3[0], c3[1], "c3:" + c3[2])] if c3 else []
    words = s3_stack_words(name)
    s3_arity = 6 + words if words else needed
    proto = next((row for row in candidates if _count(row[1]) >= needed), None)
    mismatch = None
    if proto and ((words and _count(proto[1]) != s3_arity) or (not words and _count(proto[1]) > 6)):
        # issue 3 (s3-oracle-fix): the declaration is the C3 (or ESP-IDF) one, and the S3 body takes another number of
        # arguments: the packet states the S3 arity from the S3 code and flags the declaration, never states it
        who = "the ESP-IDF declaration" if proto[2].startswith("idf:") else "the C3 declaration"      # blind: no source path
        mismatch = (f"{who} has {_count(proto[1])} parameter(s) ({proto[1]}); the S3 body reads "
                    f"{needed} argument register(s)" + (f" and {words} incoming stack word(s), so it takes {s3_arity}" if words else
                                                       ", and no incoming stack word"))
        proto = None
    params = proto[1] if proto else ", ".join(f"uint32_t a{i}" for i in range(s3_arity)) or "void"
    source = proto[2] if proto else (f"generic from the S3 code: one uint32_t per argument register the body reads"
                                     + (f" and per incoming stack word it reads ({words})" if words else ""))
    # Result (integrator rule): compared by default.  Void only on positive evidence: (ii) an ESP-IDF or C3
    # declaration that returns void, or (i) there are callers in the pinned archives or the ROM, none reads
    # a10 after the call, and the body's address is never taken (no slot or pointer dispatch).
    facts, taken = call_facts()
    calls, used = facts.get(name, (0, 0))
    dispatched = name in taken or name in rom.overrides().values()
    declared = [(who, row[0]) for who, row in (("ESP-IDF " + (idf[2] if idf else ""), idf), ("C3 reconstruction", c3)) if row]
    void_declared = [who for who, ret in declared if ret == "void"]
    value_in_idf = bool(idf and idf[0] != "void")
    # ret_basis states the evidence, never the conclusion "is void": a later archive whose caller reads a10
    # changes the facts below, and recheck() then reopens the fixture.
    # Callers that discard a10 make the result void only where a2 is not deliberately written: `movi a2, K` as the
    # last write of a2 on every path to every return is positive evidence of an int return (2a, round 8), and the
    # result stays compared.
    constants = packet.constant_returns(body)
    # Result policy (coordinator ruling after review 03, fail closed): a2 is compared when on some return path its
    # last write is a value nothing reads before the return (written for the return).  Void needs positive evidence:
    # an ESP-IDF (or ESP-IDF ROM header) declaration of void, or callers that all discard a10 and an a2 that is only
    # ever a leftover (read by the body before every return it reaches) or the incoming a2 passed through.
    # Callers discarding a10 alone is not enough; a C3 reconstruction's declaration is not evidence.
    sources = packet.result_sources(body)
    idf_void = bool(idf and idf[0] == "void")
    if idf_void and not used:
        void, basis, evidence = True, "declared-void", f"declared void (ESP-IDF {idf[2]})"
    elif calls and not used and not dispatched and not value_in_idf and sources["deliberate"]:
        void, basis = False, "compared"
        evidence = (f"compared: a2 is written for the return (last write at +"
                    + ", +".join(f"{pc - body['offset']:#x}" for pc in sources["deliberate"])
                    + f" reaches a return unread), although every pinned caller discards a10 ({calls} call(s))"
                    + (f"; returns {', '.join(str(v) for v in constants)}" if constants is not None else ""))
    elif calls and not used and not dispatched and not value_in_idf and (sources["leftover"] or sources["passthrough"]):
        void, basis, evidence = True, "callers-discard", (f"callers discard a10 (every pinned caller: {calls} call(s) in the pinned "
                                                         f"archives and the ROM); address never taken; a2 at every return is "
                                                         + ("a leftover the body reads first" if sources["leftover"] else "")
                                                         + (" and " if sources["leftover"] and sources["passthrough"] else "")
                                                         + ("the incoming a2 passed through" if sources["passthrough"] else ""))
    else:
        void, basis = False, "compared"
        evidence = ("compared: " + (f"{used} of {calls} callers read a10" if used else f"ESP-IDF declares {idf[0]}" if value_in_idf else
                                    "its address is taken (slot or pointer dispatch)" if dispatched else
                                    "no caller is visible" if not calls else "default"))
    facts_used = dict(basis=basis, calls=calls, callers_reading_a10=used, address_taken=bool(dispatched),
                      declared=[f"{who.strip()}: {ret}" for who, ret in declared])
    facts_used["a2_sources"] = dict(deliberate=[f"{pc - body['offset']:#x}" for pc in sources["deliberate"]],
                                    leftover=[f"{pc - body['offset']:#x}" for pc in sources["leftover"]],
                                    passthrough=sources["passthrough"])
    if constants is not None:
        facts_used["returns_constants"] = constants        # a2 is set by movi before every return
    notes = call_notes().get(name, {})
    if notes.get("readers"):
        facts_used["readers"] = notes["readers"]           # why each call that counts as a read does
    if notes.get("passed"):
        # a10 reached the caller's next call unread: what that callee's own code does with a2
        facts_used["callee_facts"] = notes["passed"]
        if basis == "callers-discard":
            evidence += f"; in {len(notes['passed'])} place(s) a10 reaches the next call, whose callee does not read a2 (ret_evidence.callee_facts)"
    code = catalog.instructions(body)
    if any(one.name in insn.RETURNS and index and code[index - 1].name and 2 in insn.roles(code[index - 1].name, code[index - 1].ops)[1]
           for index, one in enumerate(code)):
        evidence += "; note: the body writes a2 immediately before a return"
    # Arguments (integrator rule): every bit of an argument register is in the domain unless every pinned
    # caller extends it and the body's address is never taken.  A narrow declared type is cited, never enough.
    declared_narrow = {}
    for index, text in enumerate(_split(params)):
        found = re.match(r"\s*(?:const\s+)?(bool|_Bool|u?int8_t|u?int16_t|(?:un)?signed char|char|(?:unsigned )?short)\b(?!\s*\*)", text)
        if found and proto:
            declared_narrow[index] = f"{found.group(1)} ({proto[2]})"
    narrowed = narrow_arguments(name, needed, declared_narrow)
    ret = "void" if void else (proto[0] if proto and proto[0] != "void" else "uint32_t")
    extra = dict(proto_mismatch=mismatch) if mismatch else {}
    if name in ARG_RANGES:
        extra["arg_ranges"] = {str(position): list(row) for position, row in ARG_RANGES[name].items()}
    return dict(member=body["member"], ret=ret, params=params, arity=_count(params), needed=needed, proto_source=source, **extra,
                ret_basis=evidence, ret_evidence=facts_used, args_complete=complete,
                arg_domains={str(index): [row["kind"], row["bits"]] for index, row in narrowed.items()},
                arg_basis={str(index): row["basis"] for index, row in narrowed.items()},
                arg_evidence={str(index): row["sites"] for index, row in narrowed.items()},
                evidence_catalog=catalog_digest())


def catalog_digest():
    """What the caller scan was made over: the pinned archive list and the body catalog.  A fixture
    whose stored digest differs is not loaded (families/phy_auto.py) until recheck() has looked again."""
    import hashlib
    return hashlib.sha256(catalog.PINS.read_bytes() + catalog.CATALOG.read_bytes()).hexdigest()


RECHECKED = ("member", "ret", "params", "needed", "proto_source", "ret_basis", "ret_evidence", "arg_domains", "arg_basis", "arg_evidence")


def recheck(directory=None):
    """Look again at every stored fixture whose evidence was gathered over another catalog (a new or
    changed pinned archive).  Where the declaration and the result evidence are what they were, the
    fixture is stamped with the current catalog; where they are not (say a new caller reads a10 of a
    body compared as void), it is REOPENED: not loaded until phy_prepare prepares it again.
    Returns (kept, reopened {function: reason})."""
    now, kept, reopened = catalog_digest(), [], {}
    for path in sorted(Path(directory or OUT).glob("*.json")):
        row = json.loads(path.read_text())
        spec = row.get("spec")
        if not spec or spec.get("evidence_catalog") == now or row.get("status") == "reopened":
            continue
        try:
            fresh = derive(row["function"])
            changed = [f"{key}: was {spec.get(key)!r}, now {fresh.get(key)!r}" for key in RECHECKED if spec.get(key) != fresh.get(key)]
        except (ValueError, KeyError) as error:
            changed = [f"{type(error).__name__}: {error}"]
        if changed:
            row.update(status="reopened", reason="the evidence changed with the catalog; " + "; ".join(changed)[:1200])
            reopened[row["function"]] = row["reason"]
        else:
            spec["evidence_catalog"] = now
            kept.append(row["function"])
        path.write_text(json.dumps(row, separators=(",", ":")).replace('},{"', '},\n{"') + "\n")
    return kept, reopened


MEMORY_OPS = {"l8ui", "l16ui", "l16si", "l32i", "l32i.n", "s8i", "s16i", "s32i", "s32i.n", "l32ai", "s32ri", "s32c1i"}


def _call_names(body):
    """{pc: callee name} of a pinned body's calls by name: call8 to a relocated function, and callx8 through a
    register loaded by l32r from a literal relocated against a function (followed in straight-line code only)."""
    obj = catalog.members(body["archive"])[body["member"]]
    section = obj.section(body["section"])
    relocs = obj.relocs(section)
    pool = {r.offset: r.symbol.name for r in relocs if r.type == objfile.R_XTENSA_32 and r.symbol.type == objfile.STT_FUNC}
    direct = {r.offset: r.symbol.name for r in relocs if r.type == objfile.R_XTENSA_SLOT0_OP and r.symbol.type == objfile.STT_FUNC}
    out, held = {}, {}
    for one in catalog.instructions(body):
        if one.name is None:
            held = {}
            continue
        if one.name in ("call8", "call4", "call12", "call0") and one.pc in direct:
            out[one.pc] = direct[one.pc]
        elif one.name in ("callx8", "callx4", "callx12", "callx0") and one.ops[0] in held:
            out[one.pc] = held[one.ops[0]]
        _, writes = insn.roles(one.name, one.ops)
        for register in writes:
            held.pop(register, None)
        if one.name == "l32r" and one.ops[1] in pool:
            held[one.ops[0]] = pool[one.ops[1]]
        if one.name in insn.CALLS:
            held = {}
    return out


def _pointer_flow(code, entry, indirect, size, call_name, callee_pointers):
    """Which incoming arguments the code uses as a memory base: a forward dataflow of the argument each register
    (and each word of the body's own frame) may hold, possibly moved by an offset or an index.  Positions 0..5 are
    a2..a7 at entry, 6 + k the k-th incoming stack word (a 32-bit load at a1 + N + 4k for `entry a1, N`).  An
    argument is a pointer if a value derived from it is the base register of a load or store, or reaches a call
    in a10 + i where the callee uses its argument i so (`callee_pointers`).  Returns {position: widest access
    through it} (4 for one passed on)."""
    by_pc = {one.pc: one for one in code}
    loop_back = {one.ops[-1]: one.pc + one.size for one in code if one.name in insn.LOOPS}
    # a jump table's targets: the indirect targets no branch, jump or fall-through reaches (all of them if none is left)
    direct = {one.ops[-1] for one in code if one.name and (one.name in insn.BRANCHES or one.name in insn.LOOPS or one.name == "j")}
    direct |= {one.pc + one.size for one in code if one.name and one.name not in insn.RETURNS and one.name not in ("j", "jx")}
    table_targets = [target for target in indirect if target not in direct] or list(indirect)
    empty, other = frozenset(), frozenset([-1])             # -1: a value that is no argument (a constant, a load, ...)
    start = ({2 + i: frozenset([i]) for i in range(6)}, {})
    state, work, used, exact, rounds = {entry: start}, [entry], set(), {}, 0

    def use(tags, width):
        """A memory access through a register: every argument it may hold is a pointer; the width counts only where
        the register holds an argument on every path (no other value merged in)."""
        for position in tags - other:
            used.add(position)
            if -1 not in tags:
                exact[position] = max(exact.get(position, 0), width)
    while work and rounds < 20000:
        rounds += 1
        pc = work.pop()
        one = by_pc.get(pc)
        if one is None or one.name is None:
            continue
        regs, slots = dict(state[pc][0]), dict(state[pc][1])
        name, ops = one.name, one.ops
        tag = lambda r: regs.get(r, empty)
        reads, writes = insn.roles(name, ops)
        if name in MEMORY_OPS:
            base = ops[1]
            if base != 1:
                use(tag(base), equiv.WIDTHS.get(name, 4))
            elif size is not None:
                offset = ops[2]
                if name in insn.STORES:
                    if name in ("s32i", "s32i.n"):
                        slots[offset] = tag(ops[0])
                    else:
                        for k in range(offset - offset % 4, offset + 4, 4):
                            slots[k] = other
                elif name in ("l32i", "l32i.n"):
                    regs[ops[0]] = (frozenset([6 + (offset - size) // 4]) if offset >= size and (offset - size) % 4 == 0
                                    else slots.get(offset, other))
                    writes = set()
            if name not in insn.STORES and writes:
                regs[ops[0]] = other
        elif name in insn.CALLS:
            callee = call_name(one.pc)
            if callee and name in ("call8", "callx8"):
                for position in callee_pointers(callee):
                    if position < 6:
                        use(tag(10 + position), 4)
            first = {"call0": 0, "callx0": 0, "call4": 4, "callx4": 4, "call8": 8, "callx8": 8}.get(name, 12)
            for register in range(first, 16):
                regs[register] = other
            if name in ("call8", "callx8") and callee and size is not None:
                for position in callee_pointers(callee):      # outgoing stack words of the call: a1 + 4k
                    if position >= 6:
                        use(slots.get(4 * (position - 6), empty), 4)
        elif writes:
            dest = ops[0]
            if name in ("mov.n", "mov") or (name == "or" and ops[1] == ops[2]):
                regs[dest] = tag(ops[1])
            elif name in ("add", "add.n"):
                both = tag(ops[1]) | tag(ops[2])
                regs[dest] = both - other if both - other else both      # a pointer plus an index is that pointer
            elif name in ("addi", "addi.n", "addmi", "sub"):
                regs[dest] = tag(ops[1])
            elif name in ("addx2", "addx4", "addx8", "subx2", "subx4", "subx8"):
                regs[dest] = tag(ops[2])
            elif name in insn.KEEP_DEST:
                regs[dest] = tag(dest) | tag(ops[1])
            else:
                for register in writes:
                    regs[register] = other
        if name in insn.RETURNS:
            continue
        fall = one.pc + one.size
        if name == "j":
            successors = [ops[-1]]
        elif name == "jx":
            successors = list(table_targets)
        elif name in insn.BRANCHES or name in insn.LOOPS:
            successors = [fall, ops[-1]]
        else:
            successors = [fall]
        if fall in loop_back and name != "j":
            successors.append(loop_back[fall])
        for nxt in successors:
            if nxt not in by_pc:
                continue
            if nxt not in state:
                state[nxt] = (regs, slots)
                work.append(nxt)
                continue
            old_regs, old_slots = state[nxt]
            new_regs = {r: old_regs.get(r, empty) | regs.get(r, empty) for r in set(old_regs) | set(regs)}
            new_slots = {k: old_slots.get(k, empty) | slots.get(k, empty) for k in set(old_slots) | set(slots)}
            if new_regs != old_regs or new_slots != old_slots:
                state[nxt] = (new_regs, new_slots)
                work.append(nxt)
    return {position: exact.get(position, 4) for position in used}


def pointer_args(name, depth=2):
    """The positions of pointer_widths."""
    return frozenset(pointer_widths(name, depth))


@functools.lru_cache(maxsize=None)
def pointer_widths(name, depth=2):
    """Argument positions (0..5 registers, 6 and up stack words) that the body of `name` uses as a memory base,
    itself or by passing them on to a callee that does (pinned libphy bodies, `depth` levels down).  Empty where
    the body is not a pinned libphy body.  The basis of the pointer draws of search()."""
    try:
        body = catalog.find(name, ARCHIVE)
    except (KeyError, ValueError, OSError):
        return frozenset()
    code = catalog.instructions(body)
    first = next((one for one in code if one.pc == body["offset"]), None)
    size = first.ops[1] if first is not None and first.name == "entry" else None
    names = _call_names(body)
    callee_pointers = (lambda callee: pointer_widths(callee, depth - 1) if callee != name else {}) if depth else (lambda callee: {})
    return _pointer_flow(code, body["offset"], catalog.branch_targets(body), size, names.get, callee_pointers)


@functools.lru_cache(maxsize=None)
def s3_stack_words(name):
    """How many incoming stack words the S3 body of `name` reads, from its own code alone: the constant-offset frame
    accesses above its frame (equiv.frame).  0 where it reads none or does not start with entry (issue 3)."""
    try:
        body = catalog.find(name, ARCHIVE)
    except (KeyError, ValueError, OSError):
        return 0
    facts = equiv.frame(catalog.instructions(body), body["offset"], catalog.branch_targets(body))
    size, words = facts["size"], 0
    if size is None:
        return 0
    for _, (offsets, width) in list(facts["loads"].items()) + list(facts["stores"].items()):
        if offsets != equiv.ANY:
            for offset in offsets:
                if offset + width > size:
                    words = max(words, (offset + width - size + 3) // 4)
    return words


@functools.lru_cache(maxsize=None)
def stack_word_floor(name):
    """At least how many incoming stack words the body of `name` reads: the constant-offset frame accesses above
    its own frame (equiv.frame), whether or not the frame address escapes; and no fewer than the C3 declaration
    names past six.  (rom.stack_words is None where the address escapes, and the cases then had no stack words.)
    A lower bound: what search() draws.  None if the body does not start with entry."""
    try:
        body = catalog.find(name, ARCHIVE)
    except (KeyError, ValueError, OSError):
        return None
    facts = equiv.frame(catalog.instructions(body), body["offset"], catalog.branch_targets(body))
    size = facts["size"]
    if size is None:
        return None
    words = 0
    for _, (offsets, width) in list(facts["loads"].items()) + list(facts["stores"].items()):
        if offsets != equiv.ANY:
            for offset in offsets:
                if offset + width > size:
                    words = max(words, (offset + width - size + 3) // 4)
    c3 = c3_declaration(name)
    return max(words, _count(c3[1]) - 6 if c3 else 0)


def _stores_through(code, entry, position, indirect=None):
    """{(offset, width)} of the stores the code makes through its argument `position` (a2 + position) plus a constant:
    a forward dataflow of the constant offsets each register may hold from that pointer (mov, addi, addmi follow it;
    any other write, and any call, ends it).  Stores through an index added to it are not listed."""
    by_pc = {one.pc: one for one in code}
    loop_back = {one.ops[-1]: one.pc + one.size for one in code if one.name in insn.LOOPS}
    state, work, out, rounds = {entry: {2 + position: frozenset([0])}}, [entry], set(), 0
    while work and rounds < 20000:
        rounds += 1
        pc = work.pop()
        one = by_pc.get(pc)
        if one is None or one.name is None:
            continue
        regs = dict(state[pc])
        name, ops = one.name, one.ops
        _, writes = insn.roles(name, ops)
        if name in ("s8i", "s16i", "s32i", "s32i.n") and ops[1] in regs:
            out.update((offset + ops[2], equiv.WIDTHS[name]) for offset in regs[ops[1]])
        if name in insn.CALLS:
            regs = {r: v for r, v in regs.items() if r < {"call4": 4, "callx4": 4, "call8": 8, "callx8": 8}.get(name, 0)}
        elif writes:
            dest = ops[0]
            if name in ("mov.n", "mov") or (name == "or" and ops[1] == ops[2]):
                moved = regs.get(ops[1])
            elif name in ("addi", "addi.n", "addmi") and ops[1] in regs:
                moved = frozenset(offset + ops[2] for offset in regs[ops[1]])
                if len(moved) > 16 or max(moved) > 256 or min(moved) < 0:
                    moved = None                     # a pointer walked through a loop: its offsets are not constants
            else:
                moved = None
            for register in writes:
                regs.pop(register, None)
            if moved:
                regs[dest] = moved
        if name in insn.RETURNS:
            continue
        fall = one.pc + one.size
        successors = ([ops[-1]] if name == "j" else list(indirect or ()) if name == "jx" else
                      [fall, ops[-1]] if name in insn.BRANCHES or name in insn.LOOPS else [fall])
        if fall in loop_back and name != "j":
            successors.append(loop_back[fall])
        for nxt in successors:
            if nxt not in by_pc:
                continue
            have = state.get(nxt)
            # kept only where every path agrees: a pointer moved through a loop (or differently on two paths) is dropped,
            # so a model never writes past an object the callee walks for a count it is given
            merged = regs if have is None else {r: have[r] for r in set(have) & set(regs) if have[r] == regs[r]}
            if have is None or merged != have:
                state[nxt] = merged
                work.append(nxt)
    return out


@functools.lru_cache(maxsize=None)
def out_stores(callee, position):
    """{(offset, width)} a callee may store through its argument `position`, from its own code: every definition
    (the pinned bodies, the ROM function; for a g_phyFuns slot its ROM function and the libphy override).  The OUT
    models of an out-parameter write exactly these, so a model never writes where the callee cannot."""
    if callee.startswith("phyfun_slot_0x"):
        offset = int(callee.rsplit("_", 1)[1], 16)
        names = [n for o, n, _ in rom.phyfuns() if o == offset] + ([rom.overrides()[offset]] if offset in rom.overrides() else [])
    else:
        names = [callee]
    out = set()
    for one_name in names:
        for _, code, entry, indirect in _definitions(one_name):
            out |= _stores_through(code, entry, position, indirect)
    return frozenset(out)


# Argument ranges (round 12, coordinator decision 2026-12-05): beyond them the retail body reads data whose value is
# the frame layout of one compilation, so no translation can match it.  Class (b): beyond domain, with the argument.
ARG_RANGES = {
    "set_rx_gain_table": {1: (0, 8, (
        "Beyond domain, class (b): reads unrelated frame data, layout-dependent. The body copies a 9-entry table to its "
        "frame and stores phy_param[241] = table[(uint8_t)(9 - gain_arg) - 1] (and passes that index on to "
        "set_rx_gain_param); for gain_arg 9..255 the index leaves the table and reads other locals (the other copied "
        "tables, the gain buffers, spill words). Callers: bb_init passes 0 (movi a11, 0); rx_blocking_set passes its "
        "own argument's low byte (extui a11, a2, 0, 8), and nothing in the pinned archives or ESP-IDF calls it; "
        "librftest run_rftest_case passes a byte parsed from an RF test command (l8ui a11, a3, 0), unbounded. So not "
        "every caller keeps 0..8, and the limit is a domain decision, not a caller fact."))},
}


_ZERO_TESTS = frozenset("beqz bnez beqz.n bnez.n".split())
_HARMLESS = frozenset("j nop nop.n memw isync extw".split())


def _accesses_through(code, entry, position, indirect, names, depth):
    """(frozenset of (offset, width), None): the accesses the code makes through its argument `position` (a2 + position;
    6 + k is the k-th incoming stack word, which the code loads from a1 + its frame size + 4k) at constant offsets from
    it; or (None, why) where the pointer is used any other way: stored as data, indexed, used in arithmetic other than
    adding a constant, compared other than with zero, walked through a loop, handed to a call whose callee's own
    accesses are not known (`depth` levels down), or code that cannot be followed.  Fail closed: anything not
    understood gives no extent.  `names`: {pc of a call: callee name}."""
    by_pc = {one.pc: one for one in code}
    loop_back = {one.ops[-1]: one.pc + one.size for one in code if one.name in insn.LOOPS}
    first = by_pc.get(entry)
    size = first.ops[1] if first is not None and first.name == "entry" else None
    if position >= 6 and size is None:
        return None, "it does not start with entry, so its incoming stack words are not located"
    start = {2 + position: frozenset([0])} if position < 6 else {}
    # the state: {register: offsets}, and {("slot", N): offsets} for a word of the code's own frame (a1 + N, N below
    # the frame size) that holds the pointer: GCC parks arguments there and reloads them
    state, work, out, rounds = {entry: start}, [entry], set(), 0
    while work and rounds < 40000:
        rounds += 1
        pc = work.pop()
        one = by_pc.get(pc)
        if one is None or one.name is None:
            return None, f"code at {pc:#x} is not decoded"
        regs = dict(state[pc])
        name, ops = one.name, one.ops
        reads, writes = insn.roles(name, ops)
        held = reads & {r for r in regs if isinstance(r, int)}
        moved = None
        if name in equiv.WIDTHS:                                 # l8ui .. s32i.n: base ops[1], offset ops[2]
            own = ops[1] == 1 and size is not None and ops[2] < size
            if ops[1] in regs:
                out.update((offset + ops[2], equiv.WIDTHS[name]) for offset in regs[ops[1]])
            if name in insn.STORES:
                width = equiv.WIDTHS[name]
                for k in range(ops[2] - ops[2] % 4, ops[2] + width, 4):      # whatever the store covers no longer holds it
                    regs.pop(("slot", k), None)
                if ops[0] in regs:
                    if not (own and name in ("s32i", "s32i.n") and ops[2] % 4 == 0):
                        return None, f"the pointer is stored as data at +{pc - entry:#x}"
                    regs[("slot", ops[2])] = regs[ops[0]]
            elif name in ("l32i", "l32i.n") and own and ("slot", ops[2]) in regs:
                moved = regs[("slot", ops[2])]
            if position >= 6 and name in ("l32i", "l32i.n") and ops[1] == 1 and ops[2] == size + 4 * (position - 6):
                moved = frozenset([0])
        elif name in insn.CALLS:
            if name.startswith("callx") and ops[0] in regs:
                return None, f"an indirect call through the pointer at +{pc - entry:#x}"
            base = {"call4": 4, "callx4": 4, "call8": 8, "callx8": 8, "call12": 12, "callx12": 12}.get(name, 0)
            for register in sorted(r for r in regs if isinstance(r, int) and base + 2 <= r < base + 8):
                callee = names.get(pc)
                if not (callee and base == 8 and depth > 0):
                    return None, f"the pointer is passed on at +{pc - entry:#x} to a callee not analysed"
                found, why = access_extent(callee, register - base - 2, depth - 1)
                if found is None:
                    return None, f"the pointer is passed on at +{pc - entry:#x} to {callee} ({why})"
                out.update((offset + at, width) for offset in regs[register] for at, width in found)
            # a parked pointer in the outgoing argument words (a1 + 4k) is a stack argument of the call: followed no further
            words = (stack_word_floor(names[pc]) if names.get(pc) else None)
            words = 8 if words is None else words
            parked = sorted(k for k in regs if not isinstance(k, int) and k[1] < 4 * words)
            if parked:
                return None, f"the pointer is a stack argument (a1 + {parked[0][1]}) of the call at +{pc - entry:#x}"
            regs = {r: v for r, v in regs.items() if not isinstance(r, int) or r < base}
            writes = set()
        elif name in _ZERO_TESTS or name in insn.LOOPS or name in insn.RETURNS or name in _HARMLESS:
            pass
        elif name in ("mov", "mov.n") or (name == "or" and ops[1] == ops[2]):
            moved = regs.get(ops[1])
        elif name in ("addi", "addi.n", "addmi") and ops[1] in regs:
            moved = frozenset(offset + ops[2] for offset in regs[ops[1]])
        elif held:
            return None, f"`{one.text}` at +{pc - entry:#x} uses the pointer"
        for register in writes:
            regs.pop(register, None)
        if moved and writes:
            regs[ops[0]] = moved
        if any(len(v) > 16 or max(v) > 4096 or min(v) < -4096 for v in regs.values()):
            return None, f"the pointer walks through a loop near +{pc - entry:#x}"
        if name in insn.RETURNS:
            continue
        fall = one.pc + one.size
        if name == "jx":
            if indirect is None:
                return None, f"a jump table at +{pc - entry:#x} without its targets"
            successors = list(indirect)
        else:
            successors = [ops[-1]] if name == "j" else [fall, ops[-1]] if name in insn.BRANCHES or name in insn.LOOPS else [fall]
        if fall in loop_back and name != "j":
            successors.append(loop_back[fall])
        for nxt in successors:
            if nxt not in by_pc:
                return None, f"control leaves the decoded code at {nxt:#x}"
            have = state.get(nxt)
            merged = regs if have is None else {r: have.get(r, frozenset()) | regs.get(r, frozenset()) for r in set(have) | set(regs)}
            if have is None or merged != have:
                state[nxt] = merged
                work.append(nxt)
    if work:
        return None, "the dataflow did not settle"
    return frozenset(out), None


def _rom_call_names(code):
    """{pc: ROM function} of the direct calls of decoded ROM code."""
    _, by_address = rom.symbols()
    return {one.pc: by_address[one.ops[-1]] for one in code if one.name in ("call0", "call4", "call8", "call12") and one.ops[-1] in by_address}


@functools.lru_cache(maxsize=None)
def access_extent(callee, position, depth=2):
    """(frozenset of (offset, width), None): what `callee` may load or store through its argument `position`, over every
    definition (each pinned body, the ROM function; for a g_phyFuns slot its ROM function and the libphy override); or
    (None, why) where any definition uses the pointer otherwise (_accesses_through).
    Issue 1 (s3-oracle-fix): an argument pointing into the caller's frame is compared over the bytes behind it that the
    callee can reach, never over the neighbouring slots of the caller's frame (spills, other locals, the save area)."""
    if callee.startswith("phyfun_slot_0x"):
        offset = int(callee.rsplit("_", 1)[1], 16)
        names = [n for o, n, _ in rom.phyfuns() if o == offset] + ([rom.overrides()[offset]] if offset in rom.overrides() else [])
    else:
        names = [callee]
    out = set()
    for one_name in names:
        found = _definitions(one_name)
        if not found:
            return None, f"{one_name} has no code in the pinned archives or the ROM"
        for where, code, entry, indirect in found:
            if where == "ROM":
                calls = _rom_call_names(code)
            else:
                calls = _call_names(catalog.find(one_name, where))
            got, why = _accesses_through(code, entry, position, indirect, calls, depth)
            if got is None:
                return None, f"{one_name} [{where}]: {why}"
            out |= got
    return frozenset(out), None


def pointer_kind(callee, position, written, notes=None):
    """The kind of a callee argument that points into the body's frame, where the body wrote `written` bytes behind it
    before the call (the sizing probe).  Issue 1 (s3-oracle-fix): bounded to what the callee can reach (access_extent):
    p<min(written, extent)>, or sp (the pointer alone) where that is nothing.  Where the extent is not known the written
    count stands: strict (it never compares less than the callee may read) but it can reach neighbouring frame slots,
    and `notes` says so for the packet."""
    found, why = access_extent(callee, position)
    extent = extent_bytes(found) if found is not None else None
    if extent is None:
        count = written
        if notes is not None and count:
            notes[f"{callee} {position}"] = (f"compared as the {count} byte(s) the body wrote behind it: the callee's extent is "
                                             f"not known ({why or 'an access below the pointer'}); this can include "
                                             f"neighbouring frame slots")
    else:
        count = min(written, extent)
        if notes is not None:
            notes[f"{callee} {position}"] = (f"compared as {count} byte(s): the callee reaches {extent} byte(s) behind it "
                                             f"({', '.join(f'{w} at +{a}' for a, w in sorted(found))})" if extent else
                                             "compared as the pointer alone: the callee does not access memory through it")
    return f"p{count}" if count else "sp"


def extent_bytes(accesses):
    """The count of bytes behind the pointer that the accesses reach (0 if none, None if one is below the pointer)."""
    if not accesses:
        return 0
    if min(at for at, _ in accesses) < 0:
        return None
    return max(at + width for at, width in accesses)


def make_spec(name, fields, cases, survivors=None):
    from .families import phy_auto
    phy_auto.fill()
    return targets.Target(name, "phy_auto", phy_auto, dict(
        member=fields["member"], ret=fields["ret"], params=fields["params"], cases=lambda: cases,
        callees=fields.get("callees", {}), contract=phy_auto.CONTRACT, survivors=survivors or {},
        arg_domains=fields.get("arg_domains", {}), arg_ranges=fields.get("arg_ranges", {}),
        domain_limits=phy_auto.argument_limits(fields)))


def pointer_region(position):
    """The scratch region an inferred pointer argument points into: its own 0x100 bytes per position, so that two
    pointers swapped or one used for another differ."""
    return 0x400 + 0x100 * (position % 12)


POINTEE = (lambda rng: bytes(256), lambda rng: bytes([1]) * 256, lambda rng: bytes(rng.choice((0, 1)) for _ in range(256)),
           lambda rng: bytes(rng.choice((0, 1, 2, 3)) for _ in range(256)), lambda rng: bytes(rng.randrange(16) for _ in range(256)),
           lambda rng: bytes(rng.getrandbits(8) for _ in range(256)), lambda rng: bytes([0xFF]) * 256)


def draw(rng, arity, seen_callees, seen_mmio, tables, domains=None, pointers=None, stack_words=0, arg_pointers=(), values=VALUES,
         fresh=False):
    """One random case.  `arg_pointers`: argument positions the body uses as a memory base (pointer_args): drawn
    as a pointer into the position's own scratch region 85% of the time, with the bytes there drawn too (zeros,
    ones, small values or random bytes) half of the time; a register or stack word that is not one is a pointer
    20% of the time (registers, as before) or never (stack words).  `values`: the scalar draw pool.  `fresh`: the
    draw of s3-phy-cases (search() since 2026-12-05); without it, the draw as it was."""
    memory = {}

    def one(position):
        if position in arg_pointers:
            if rng.random() < 0.85:
                region = pointer_region(position)
                if rng.random() < 0.5:
                    memory[region] = rng.choice(POINTEE)(rng)
                # never misaligned for the widest access through it: the low bits vary where only bytes are loaded
                width = arg_pointers.get(position, 4) if isinstance(arg_pointers, dict) else 4
                return ("ptr", region + rng.choice({1: (0, 0, 1, 2, 3, 5, 7), 2: (0, 0, 2, 6)}.get(width, (0, 0, 4, 12))))
            return rng.choice(values)
        if position < 6 and rng.random() < 0.2:
            return ("ptr", rng.choice((0x40, 0x80, 0x101, 0x200)))
        return rng.choice(values)
    if not fresh:                                     # the draw of every fixture prepared before (rng stream unchanged)
        case = dict(args=tuple(("ptr", rng.choice((0x40, 0x80, 0x101, 0x200))) if rng.random() < 0.2 else rng.choice(VALUES)
                               for _ in range(min(arity, 6))), seed=rng.randrange(1, 1 << 16))
        if stack_words:                               # the argument words the body itself takes on the stack (round 8)
            case["stack"] = tuple(rng.choice(VALUES) for _ in range(stack_words))
    else:
        case = dict(args=tuple(one(i) for i in range(min(arity, 6))), seed=rng.randrange(1, 1 << 16))
        if stack_words:
            case["stack"] = tuple(one(6 + i) for i in range(stack_words))
        if memory:
            case["memory"] = memory
    if tables and rng.random() < 0.3:
        symbol, size = rng.choice(tables)
        case["memory"] = {**case.get("memory", {}), symbol: bytes([rng.choice((0, 0xFF))]) * size}
    fill = rng.choice((None, None, 0, 0xFFFFFFFF, rng.getrandbits(32)))
    if fill is not None:
        case["mmio"] = fill
    reads = {}
    for address in sorted(seen_mmio):
        kind = rng.random()
        if kind < 0.3:
            reads[address] = [rng.choice((0, 0xFFFFFFFF, rng.getrandbits(32), 1 << rng.randrange(32))) for _ in range(rng.randrange(1, 5))]
        elif kind < 0.4:
            reads[address] = ("BITS", rng.randrange(4), 1 << rng.randrange(32))
        elif kind < 0.5:
            reads[address] = ("TICK", rng.getrandbits(32), rng.choice((1, 7, 400, 1001)))
    if reads:
        case["reads"] = reads
    returns, calls = {}, {}
    for callee in sorted(seen_callees):
        mask = domains[callee][1].mask if domains and callee in domains else 0xFFFFFFFF      # only results the callee can return
        if rng.random() < 0.5:
            returns[callee] = [rng.choice(RESULTS + (rng.getrandbits(32),)) & mask for _ in range(rng.randrange(1, 4))]
        elif fresh and mask != 0xFFFFFFFF and mask < 0x100 and rng.random() < 0.5:
            returns[callee] = [rng.randrange(mask + 1) & mask for _ in range(rng.randrange(1, 4))]   # every small result
        elif fresh and rng.random() < 0.3:
            returns[callee] = [rng.choice(values) & mask for _ in range(rng.randrange(1, 4))]        # branch immediates too
        elif mask != 0xFFFFFFFF:
            returns[callee] = [rng.getrandbits(32) & mask]
        for position in (pointers or {}).get(callee, ()):                                 # a callee that fills an out-parameter
            stores = sorted(out_stores(callee, position)) if fresh else []
            if stores and rng.random() < 0.6:
                # s3-phy-cases: every word the callee's own code stores through the pointer, not only the first
                for offset, width in stores:
                    calls.setdefault(callee, []).append(("OUT", position, width, offset, [rng.choice(values + (rng.getrandbits(32),))
                                                                                          for _ in range(2)]))
            elif rng.random() < 0.4:
                calls.setdefault(callee, []).append(("OUT", position, 4, 0, [rng.choice(RESULTS + (rng.getrandbits(32),)) for _ in range(2)]))
    if returns:
        case["returns"] = returns
    if calls:
        case["calls"] = calls
    return case


# Wide inputs.  One case per path plus the killers of two single-bit mutations per instruction leaves
# values narrow: a path whose only case passes 16 cannot tell `(uint8_t)x` from `x`, and a register
# read as 0xFFFFFFFF cannot tell `|= 0xb` from `|= 0xa`.  (Found by the wrong-C mutants of the libphy
# smoke sources, 2026-12-04: evidence/pilot-libphy-02/smoke-mutant-holes.json lists the 17.)  So every
# path case is kept again in five flavours, each replacing every scalar input (argument, register
# read, callee result, data table) wherever the retail body still takes the same path:
#   ones, zeros            what AND masks and OR masks differ on
#   alternate, reverse     inputs that disagree with each other (a conditional move, a merged field)
#   pattern                a distinct asymmetric word per input (swapped or shifted values)
#   high                   the low byte as it was, every higher bit set
#   byte-zero, half-zero   0xFFFFFF00 and 0xFFFF0000 (`x != 0` for `(uint8_t)x != 0` or `(uint16_t)x != 0`)
# An input whose whole replacement would change the path keeps its low byte, or its low half, instead.
PATTERN = (0xA5C369F1, 0x96E1B4D3, 0xC3A55A87, 0x87D2E11F, 0xB4963C5B, 0xD2F0A569, 0xE1784B2D, 0x9C3D5EA7)
WIDE = {"ones": lambda n, was: 0xFFFFFFFF, "zeros": lambda n, was: 0, "alternate": lambda n, was: 0 if n % 2 else 0xFFFFFFFF,
        "reverse": lambda n, was: 0xFFFFFFFF if n % 2 else 0, "pattern": lambda n, was: PATTERN[n % len(PATTERN)],
        "high": lambda n, was: 0xFFFFFF00 | (was or 0) & 0xFF, "byte-zero": lambda n, was: 0xFFFFFF00,
        "half-zero": lambda n, was: 0xFFFF0000}
WIDE_PATHS = 24                 # path cases widened per body
WIDE_RUNS = 4000                # retail runs spent on widening per body (the largest bodies stop early)
TABLE_CASES = 256               # further cases kept because they load read-only table bytes no kept case loads
MEMORY_BYTES = 192              # arena bytes of one case that the memory search varies, lowest addresses first
RESULT_SLOTS = 12               # calls of one callee whose results are separate inputs of a case
CALLEE_CHANGED_CASES = 48       # kept-value cases kept per body (bytes loaded before a call and never again, changed by the callee)
FIELD_CASES = 96                # cases kept per body in which a callee changes a field the body loads again after the call
FIELD_VALUES = 6                # other values of such a field tried in each case that reloads it
FIELD_STEPS = 20_000_000        # retail instructions spent per body on those trials
SEARCH_STEPS = 10_000_000       # retail instructions spent per body on killing mutants beyond the pool search of instruction mutants


def _slots(case, called, mmio, tables, outs=None):
    """The scalar inputs of a case: (key, name, position or size).  `outs` {callee: [positions]} are the
    stack-pointer arguments a callee may fill (an out-parameter: the word an OUT model stores there)."""
    out = [("args", None, i) for i in range(len(case.get("args", ())))]
    out += [("stack", None, i) for i in range(len(case.get("stack", ())))]
    out += [("reads", address, None) for address in sorted(mmio)]
    for callee in sorted(set(called)):
        # one position past the listed results: the last listed value repeats, so a later call can be made to differ
        out += [("returns", callee, i) for i in range(len(case.get("returns", {}).get(callee, ())) + 1)]
        out += [("calls", callee, position) for position in (outs or {}).get(callee, ())]
    out += [("memory", symbol, size) for symbol, size in tables]
    return out


def _with(case, slot, value):
    key, name, position = slot
    new = dict(case)
    if key in ("args", "stack"):
        args = list(case[key])
        args[position] = value
        new[key] = tuple(args)
    elif key == "reads":
        new["reads"] = {**case.get("reads", {}), name: [value]}
    elif key == "memory":
        new["memory"] = {**case.get("memory", {}), name: (value.to_bytes(4, "little") * (position // 4 + 1))[:position]}
    elif key == "calls":
        others = [model for model in case.get("calls", {}).get(name, ()) if tuple(model[:2]) != ("OUT", position)]
        # the first call gets the word, later calls its complement: samples that differ (a mean that does not divide)
        new["calls"] = {**case.get("calls", {}), name: others + [("OUT", position, 4, 0, [value, value ^ 0xFFFFFFFF])]}
    else:
        table = dict(case.get(key, {}))
        values = list(table.get(name, ()))
        if position < len(values):
            values[position] = value
        else:
            values += [values[-1] if values else value] * (position - len(values))      # the calls before it keep what they returned
            values.append(value)
        table[name] = values
        new[key] = table
    return new


def _current(case, slot):
    """The integer the slot holds now (None: a pointer, a model, a table, or nothing)."""
    key, name, position = slot
    try:
        if key == "returns":
            values = case["returns"][name]
            value = values[min(position, len(values) - 1)]            # past the list the last value repeats
        else:
            value = (case[key][position] if key in ("args", "stack") else None if key in ("memory", "calls") else case[key][name][0])
    except (KeyError, IndexError, TypeError):
        return None
    return value if isinstance(value, int) else None


def _path(retail, case, index):
    """The branch outcomes of the retail body on this case at this index (None: it faults)."""
    for visited in retail.edges.values():
        visited.clear()
    try:
        seen = observe(retail, case, index)
    except ValueError:
        return None
    if "fault" in seen:
        return None
    return tuple(sorted((pc, tuple(sorted(edges))) for pc, edges in retail.edges.items() if edges))


def widen(retail, base, index, flavour, mmio, tables, domains, budget, outs=None, fit=lambda case: case):
    """`base` with every scalar input widened that leaves the retail path alone (None: nothing changed).
    `budget` is a one-element list of the retail runs left for this body."""
    want = _path(retail, base, index)
    if want is None:
        return None
    case = base
    for number, slot in enumerate(_slots(base, [call[0] for call in retail.calls], mmio, tables, outs)):
        if budget[0] <= 0:
            break
        was = _current(case, slot)
        value = flavour(number, was)
        options = [value] if was is None else [value, value & 0xFFFFFF00 | was & 0xFF, value & 0xFFFF0000 | was & 0xFFFF]
        for value in options:
            if slot[0] == "returns" and domains and slot[1] in domains:
                value &= domains[slot[1]][1].mask
            trial = fit(_with(case, slot, value))
            if trial == case:
                continue
            budget[0] -= 1
            if _path(retail, trial, index) == want:
                case = trial
                break
    return None if case == base else case


class Reach:
    """The memory a callee can change while the body is inside it, as one run of the body shows it: what the POKE
    trials of the memory search may touch (integrator rule, round 7).
      globals and caller-provided memory   every arena byte the body loads after a call.  The function tables and
                                           the variables that point to them are the fixture's wiring, never varied.
      a slot of the body's own frame       only if its address escaped: the body passed it to that call or to an
                                           earlier one in an argument declared a stack pointer (sp or pN), or stored
                                           it into the arena with an instruction that stores a frame address
                                           (equiv.frame).  The slot is the load that starts at the escaped address,
                                           and for pN the N bytes behind it.  The trial reaches it through that
                                           pointer (a POKE "arg" or "at" key), so it lands on the same object in a
                                           candidate, whose frame is laid out differently.
    A frame slot whose address never escapes is not reachable: it gets no trial, whatever the body reloads from it.
    `seen` lists the frame bytes loaded after a call, reachable or not (tests)."""

    def __init__(self, machine, wiring=(), indirect=()):
        from .machine import KIND
        self.machine, self.wiring, self.active = machine, set(wiring), False
        facts = equiv.frame(machine.image.body(), machine.entry, indirect)
        self.size = facts["size"] if facts["fixed"] else None
        self.storing = {pc for pc, how in facts["escapes"] if how == "stored"}
        self.pointers = {}                # callee -> [(argument position, bytes known behind the pointer)]
        for callee, kinds in machine.spec.callees.items():
            for position, kind in enumerate(KIND.findall(kinds)):
                if kind == "sp" or kind[0] == "p":
                    self.pointers.setdefault(callee, []).append((position, 0 if kind == "sp" else int(kind[1:])))
        self.stale, self.stale_after, self.entered = {}, None, False     # observe_stale: the bytes the body keeps across that callee
        self.clear()
        machine.xt.hook_mem(layout.ARENA, layout.ARENA + layout.ARENA_BYTES - 1, read=self.arena_load, write=self.arena_store)
        machine.xt.hook_mem(layout.STACK_LO, layout.STACK_HI - 1, read=self.stack_load, write=self.stack_store)
        machine.xt.hook_code(machine.entry, self.at_entry)

    def clear(self):
        self.loads, self.reloads = {}, {}         # arena byte -> first value loaded; -> (last callee, value) if loaded after a call
        self.last = {}                            # arena byte -> how many calls the body had made when it loaded the byte last
        self.extents = {}                         # arena byte -> (address, size) of the load that read it last
        self.wrote = {}                           # arena byte -> how many calls the body had made when it stored to the byte last
        self.frame, self.stored, self.seen = {}, {}, set()   # frame byte -> (last callee, POKE key, value); arena word -> frame address stored there
        self.frame_extents = {}                   # such a frame byte -> (address, size) of the load that read it last

    def bounds(self):
        top = layout.SP0 if self.machine.mode == "clean" else layout.SPD
        return top - self.size, top

    def at_entry(self, xt, pc):
        """(a stale run) The kept bytes start as the memory holds them when the body is entered."""
        if self.active and self.stale_after is not None and not self.entered:
            self.entered = True
            for address in self.stale:
                self.stale[address] = xt.load(address, 1, hooked=False)

    def keeping(self):
        """(a stale run) Has the callee been called, so that the body now works with the bytes it kept?"""
        return any(call[0] == self.stale_after for call in self.machine.calls)

    def follow(self, xt, address, size, value=None):
        """(a stale run, before the callee is called) The kept bytes follow the body: what it loads, what it stores."""
        if self.stale and self.stale_after is not None and not self.keeping():
            for offset in range(size):
                if address + offset in self.stale:
                    self.stale[address + offset] = (xt.load(address + offset, 1, hooked=False) if value is None
                                                    else value >> 8 * offset & 0xFF)

    def arena_load(self, xt, address, size):
        if self.active:
            calls = self.machine.calls
            for offset in range(size):
                value = xt.load(address + offset, 1, hooked=False)
                if address + offset not in self.loads:
                    self.loads[address + offset] = value
                self.last[address + offset] = len(calls)
                self.extents[address + offset] = (address, size)
                if calls:                         # loaded after a call: the callee may have changed it
                    self.reloads[address + offset] = (calls[-1][0], value)
            return self.kept_value(xt, address, size)
        return None

    def kept_value(self, xt, address, size):
        """In a stale run (observe_stale), what a load by the body gets: the kept bytes in place of the memory's,
        once the callee has been called.  None: the memory, as in every other run."""
        if self.stale and any(address + offset in self.stale for offset in range(size)):
            if self.keeping():
                return int.from_bytes(bytes(self.stale[address + offset] if address + offset in self.stale
                                            else xt.load(address + offset, 1, hooked=False) for offset in range(size)), "little")
            self.follow(xt, address, size)
        return None

    def stack_store(self, xt, address, size, value):
        if self.active:
            self.follow(xt, address, size, value)

    def arena_store(self, xt, address, size, value):
        if self.active:
            for offset in range(size):
                self.wrote[address + offset] = len(self.machine.calls)
            self.follow(xt, address, size, value)
        if self.active and self.size is not None:
            for word in [word for word in self.stored if word < address + size and address < word + 4]:
                del self.stored[word]             # overwritten
            low, high = self.bounds()
            if size == 4 and xt.pc in self.storing and low <= value < high:
                self.stored[address] = value      # the body stored the address of one of its frame slots here

    def escaped(self, address, size):
        """How a callee can name the frame bytes [address, address + size): a function offset -> POKE key, or None."""
        for callee, made in self.machine.arguments.items():
            for ordinal, args in enumerate(made):
                for position, extent in self.pointers.get(callee, ()):
                    pointer = args[position]
                    if address == pointer or (pointer <= address and address + size <= pointer + extent):
                        return lambda offset: ("arg", callee, ordinal, position, address + offset - pointer)
        for word, pointer in self.stored.items():
            if address == pointer:
                return lambda offset: ("at", word - layout.ARENA, offset)
        return None

    def stack_load(self, xt, address, size):
        if self.active and self.size is not None and self.machine.calls:
            low, high = self.bounds()
            if low <= address and address + size <= high:
                self.seen.update(range(address, address + size))
                key = self.escaped(address, size)
                if key is not None:
                    for offset in range(size):
                        self.frame[address + offset] = (self.machine.calls[-1][0], key(offset), xt.load(address + offset, 1, hooked=False))
                        self.frame_extents[address + offset] = (address, size)
        return self.kept_value(xt, address, size) if self.active else None

    def observe(self, case, index):
        """One run of the body on `case` with the hooks on; its observation."""
        self.clear()
        self.active = True
        check, self.machine.layout_check = self.machine.layout_check, False      # the hooks record one run only
        try:
            return observe(self.machine, case, index)
        finally:
            self.active = False
            self.machine.layout_check = check

    def observe_stale(self, case, index, callee, addresses):
        """The run of a candidate that read the bytes at `addresses` (arena or frame) before `callee` was first called
        and kept them: once `callee` has been called, every load of those bytes by the body gets the kept value,
        whatever a callee put there.  The kept value is what the memory holds when the callee is first called, as far
        as the body shows it: what the memory held when the body was entered, then what the body last loaded from or
        stored to each byte before that call.  Everything else is the retail body on `case`: its stores, its calls
        and what the callees see in memory are those of the run, so the observation differs from the retail run's
        exactly where keeping the value changes what the body does."""
        self.stale, self.stale_after, self.entered = {address: 0 for address in addresses}, callee, False
        try:
            return self.observe(case, index)
        finally:
            self.stale, self.stale_after = {}, None

    def trials(self, start, most):
        """`start` with one bit changed in one byte the last observed run loaded: an arena byte before the body runs;
        an arena byte, or a reachable frame byte, by the callee the body was in last before it loaded the byte."""
        def poked(callee, key, value, bit):
            return dict(start, calls={**start.get("calls", {}), callee: list(start.get("calls", {}).get(callee, ()))
                                      + [("POKE", key, bytes([value ^ 1 << bit]))]})
        loaded = [(address, value) for address, value in sorted(self.loads.items()) if address not in self.wiring]
        reloaded = [(address, row) for address, row in sorted(self.reloads.items()) if address not in self.wiring]
        out = [dict(start, memory={**start.get("memory", {}), address - layout.ARENA: bytes([value ^ 1 << bit])})
               for address, value in loaded[:most] for bit in range(8)]
        # a byte the body loads after a call, changed by that callee while the body is inside it (a POKE model):
        # retail reloads shared state after a call, and so must a candidate
        out += [poked(callee, address - layout.ARENA, value, bit) for address, (callee, value) in reloaded[:most] for bit in range(8)]
        out += [poked(callee, key, value, bit) for _, (callee, key, value) in sorted(self.frame.items())[:most] for bit in range(8)]
        return out


DIFFERS = {"ret": "the result", "stores": "a peripheral store", "loads": "a peripheral load", "unaligned": "an unaligned access",
           "window": "the register window"}


def differences(fresh, stale):
    """Where the observation of a stale run differs from the retail run's of the same case, in words ([]: nowhere)."""
    if "fault" in stale:
        return ["a fault"]
    where = [DIFFERS.get(key, key) for key in sorted(set(fresh) | set(stale))
             if key not in ("calls", "arena") and fresh.get(key) != stale.get(key)]
    if tuple(call[:-1] for call in fresh["calls"]) != tuple(call[:-1] for call in stale["calls"]):
        where.append("the calls")
    if fresh["arena"] != stale["arena"] or tuple(call[-1] for call in fresh["calls"]) != tuple(call[-1] for call in stale["calls"]):
        where.append("memory")
    return where


def poke_models(change):
    """The POKE models that store `change`: {arena address: byte}, one model per run of consecutive addresses, and
    {POKE key of a frame byte: byte}, one model each."""
    arena, models, run = sorted((key, value) for key, value in change.items() if isinstance(key, int)), [], []
    for address, value in arena:
        if run and address == run[-1][0] + 1:
            run.append((address, value))
        else:
            run = [(address, value)]
            models.append(run)
    models = [("POKE", run[0][0] - layout.ARENA, bytes(value for _, value in run)) for run in models]
    return models + [("POKE", key, bytes([value])) for key, value in change.items() if not isinstance(key, int)]


def with_models(case, callee, models, memory=None):
    """`case` with further models for `callee` (they run on each of its calls) and further memory entries."""
    out = dict(case, calls={**case.get("calls", {}), callee: list(case.get("calls", {}).get(callee, ())) + list(models)})
    if memory:
        out["memory"] = {**case.get("memory", {}), **memory}
    return out


def arena_pointer(value):
    """Is this 32-bit value the address of fixture memory (the arena)?"""
    return layout.ARENA <= value < layout.ARENA + layout.ARENA_BYTES


def pointee(machine, donor, base, pointer):
    """The object a pointer field points to, taken from the case that built it (round 10: a callee-changed pointer
    never points at whatever the base case happens to hold there).  `donor` is a case in which the field holds
    `pointer`.  Returns the memory entries of `donor` that cover the address, or None if the donor builds nothing
    there, or if the base case has other bytes in the same place."""
    def spans(case):
        return [(machine.resolve(key), machine.blob(value), key, value) for key, value in (case.get("memory") or {}).items()]
    found = {key: value for start, blob, key, value in spans(donor) if start <= pointer < start + len(blob)}
    if not found:
        return None
    for start, blob, key, value in spans(donor):
        if key in found:
            for other, mine, _, _ in spans(base):
                low, high = max(start, other), min(start + len(blob), other + len(mine))
                if low < high and blob[low - start:high - start] != mine[low - other:high - other]:
                    return None                   # the base case has another object there
    return found


def field_name(built, address):
    """An arena address as a fixture names it: "coex_schm_env+0x4" (a data symbol of the build or of the retail
    member), or "arena+0x100" outside every such symbol."""
    if not layout.ARENA <= address < layout.ARENA + layout.ARENA_BYTES:
        return f"{address:#x}"
    starts = {symbol: start for symbol, start in built.data.items()}
    after = sorted(set(starts.values()))              # a fixture symbol runs to the next one (the build has the addresses only)
    sizes = {symbol: min([other for other in after if other > start] + [start + 0x1000]) - start for symbol, start in starts.items()}
    for symbol, (start, size, *_) in built.retail.symbols.items():
        if layout.ARENA <= start < layout.ARENA + layout.ARENA_BYTES and size and not symbol.startswith(("bss_", "data_", "dram")):
            starts[symbol], sizes[symbol] = start, size
    inside = sorted((address - start, symbol) for symbol, start in starts.items() if start <= address < start + sizes[symbol])
    if inside:
        return f"{inside[0][1]}+{inside[0][0]:#x}"
    sections = sorted((address - start, symbol) for symbol, (start, size, *_) in built.retail.symbols.items()
                      if not size and start <= address < start + 0x40 and layout.ARENA <= start)
    return f"{sections[0][1]}+{sections[0][0]:#x}" if sections else f"arena+{address - layout.ARENA:#x}"


def branch_values(name):
    """The immediates the body compares with (beqi/bnei/blti/bgei/bltui/bgeui), each with its neighbours, and the
    bit a bbci/bbsi tests with its neighbours: values a draw should hold, so that `x == 16` meets 15, 16 and 17."""
    try:
        body = catalog.find(name, ARCHIVE)
    except (KeyError, ValueError, OSError):
        return ()
    out = set()
    for one in catalog.instructions(body):
        if one.name in ("beqi", "bnei", "blti", "bgei", "bltui", "bgeui"):
            out.update((one.ops[1] + delta) & 0xFFFFFFFF for delta in (-1, 0, 1))
        elif one.name in ("bbci", "bbsi"):
            bit = 1 << one.ops[1]
            out.update(((bit - 1) & 0xFFFFFFFF, bit, (bit + 1) & 0xFFFFFFFF, (bit << 1) - 1 & 0xFFFFFFFF))
        elif one.name in ("movi", "movi.n") and -64 <= one.ops[1] < 0x1000:
            out.update((one.ops[1] + delta) & 0xFFFFFFFF for delta in (-1, 0, 1))      # constants a register is compared with
        elif one.name in ("addi", "addi.n") and one.ops[1] != 1 and one.ops[2] < 0:
            out.update((-one.ops[2] + delta) & 0xFFFFFFFF for delta in (-1, 0, 1))     # `x - 21 < 3`: x near 21
    return tuple(sorted(out - set(VALUES)))


def prior_cases(name, directory=None):
    """The cases of the stored fixture of `name`, decoded as phy_auto decodes them: a new search starts from them
    (every one the retail body still runs inside the fixture's domain is kept), so that preparing a body again
    never drops a case."""
    from .families import decode_case
    path = Path(directory or OUT) / f"{name}.json"
    row = json.loads(path.read_text()) if path.is_file() else None
    out = []
    for stored in (row or {}).get("cases", ()):
        case = decode_case(stored)
        case["args"] = tuple(tuple(a) if isinstance(a, list) else a for a in case.get("args", ()))
        if "stack" in case:
            case["stack"] = tuple(tuple(a) if isinstance(a, list) else a for a in case["stack"])
        for address, model in list(case.get("reads", {}).items()):
            if isinstance(model, list) and model and isinstance(model[0], str):
                case["reads"][address] = tuple(model)
        for callee, entries in case.get("calls", {}).items():
            case["calls"][callee] = [tuple(entry) for entry in entries]
        out.append((len(out), case))
    return out


COMPLETION_STEPS = 5_000_000   # retail instructions spent per body on cases for branch outcomes no case takes
MEMORY_LIMIT = 1024             # past MEMORY_BYTES, further loaded bytes the memory search varies while budget is left


class Resize(Exception):
    """search() found frame addresses passed to callees that the sizing probe did not see: {(callee, position): counts}."""

    def __init__(self, sizing):
        super().__init__(f"{len(sizing)} more stack-pointer argument(s)")
        self.sizing = sizing


def search(name, fields, pool_size, steps=None, memory_search=False, prior=(), sizing_seed=None):
    """(kept cases, survivors {offset: [entries]}, unclassified survivors, statistics).  `steps` replaces
    SEARCH_STEPS; `memory_search` adds arena bytes to what the directed search varies (round 6: the bodies
    held by instruction mutants are prepared with it; fixtures prepared earlier are not searched again)."""
    if name in EXTRA_CALLEES:
        fields["callees"] = {**EXTRA_CALLEES[name], **fields.get("callees", {})}
    spec = make_spec(name, fields, [])
    engine = engines.get("xtemu")
    rng = random.Random(zlib.crc32(name.encode()))
    arg_domains = {int(position): tuple(domain) for position, domain in fields.get("arg_domains", {}).items()}
    arg_ranges = {int(position): tuple(row) for position, row in fields.get("arg_ranges", {}).items()}

    hinted = POINTER_ARGS.get(name, ())
    arg_pointers = {**{position: 4 for position in hinted}, **pointer_widths(name)}    # positions used as a memory base
    values = VALUES + branch_values(name)

    def fit(case):
        """The case with every narrowed argument inside its documented domain (cases do not vary the other bits),
        and every POINTER_ARGS position an arena pointer (its own 0x100-byte region)."""
        if hinted:
            args, stack = list(case.get("args", ())), list(case.get("stack", ()))
            for position in hinted:
                where = args if position < 6 else stack
                index = position if position < 6 else position - 6
                if index < len(where) and not isinstance(where[index], tuple):
                    where[index] = ("ptr", 0x400 + 0x100 * position)
            case = dict(case, args=tuple(args), **({"stack": tuple(stack)} if "stack" in case else {}))
        if arg_ranges:                      # round 12: a ranged argument is drawn inside its range
            args = list(case.get("args", ()))
            for position, (low, high, _) in arg_ranges.items():
                if position < len(args) and isinstance(args[position], int) and not low <= args[position] <= high:
                    args[position] = low + args[position] % (high - low + 1)
            case = dict(case, args=tuple(args))
        if not arg_domains:
            return case
        args = list(case.get("args", ()))
        for position, (kind, bits) in arg_domains.items():
            if position < len(args):
                value = args[position] if isinstance(args[position], int) else args[position][1]
                value &= (1 << bits) - 1
                if kind == "s" and value >> (bits - 1):
                    value |= 0xFFFFFFFF & ~((1 << bits) - 1)
                args[position] = value
        return dict(case, args=tuple(args))

    with tempfile.TemporaryDirectory() as work:
        built = builder.build(Path(work), spec)
        retail = Machine(built, "retail", engine, spec, track=True)
        retail.bound = BOUND
        known = catalog.global_symbols()
        tables = [("phy_param", 0x400)] if "phy_param" in built.data else []
        tables += [(symbol, known[symbol][1]) for symbol in sorted(built.data)
                   if symbol in known and known[symbol][0] == "data" and 0 < known[symbol][1] <= 0x800 and symbol != "phy_param"]
        seen_callees, seen_mmio = set(), set()
        domains = spec.return_domains
        own_stack = rom.stack_words(name, ARCHIVE, True) or 0      # argument words the body reads above its own frame
        # where the frame address escapes stack_words is None: the constant-offset reads and the C3 declaration still
        # show a lower bound, and the cases then carry those words
        own_stack = max(own_stack, stack_word_floor(name) or 0, max([position - 5 for position in arg_pointers] + [0]))
        # Sizing probe: a callee argument that points into the body's stack frame is compared as the
        # bytes the body has written behind it before the call (pN), or as an opaque stack pointer
        # (sp) when it has written none, which is an out-parameter.
        retail.sizing, plausible = {}, set()
        for _ in range(SIZING_DRAWS.get(name, SIZING_DEFAULT)):
            try:
                observe(retail, fit(draw(rng, fields["arity"], seen_callees, seen_mmio, tables, domains, None, own_stack, arg_pointers, values, True)), 0)
            except ValueError:
                pass
            # s3-phy-cases: a frame address lies in the body's frame; a computed value that only falls in the stack
            # range (wr_rx_gain_mem's packed gain word for slot 0x2c) is not one
            plausible.update((callee, position) for (callee, position) in retail.sizing
                             if any(position < len(args) and layout.SP0 - 0x1000 <= args[position] < layout.STACK_HI
                                    for args in retail.arguments.get(callee, ())))
            seen_callees.update(call[0] for call in retail.calls)
            seen_mmio.update(address & ~3 for _, address, _, _ in retail.loads + retail.stores)
        retail.sizing = {key: counts for key, counts in retail.sizing.items() if key in plausible}
        pointers, extents = {}, {}
        for key, counts in (sizing_seed or {}).items():
            retail.sizing.setdefault(key, []).extend(counts)
        # the stack words a callee loads where its frame address escapes (rom.with_loaded_stack_words): compared in
        # this fixture only (s3-phy-cases)
        stacked = {callee: rom.with_loaded_stack_words(spec.callees[callee], callee, ARCHIVE) for callee in sorted(seen_callees)
                   if callee in spec.callees and rom.with_loaded_stack_words(spec.callees[callee], callee, ARCHIVE) != spec.callees[callee]}
        if stacked:
            fields["callees"] = {**fields.get("callees", {}), **stacked}
            spec = make_spec(name, fields, [])
        if retail.sizing or stacked:
            from .machine import KIND
            overrides = {}
            for (callee, position), counts in sorted(retail.sizing.items()):
                tokens = overrides.setdefault(callee, KIND.findall(spec.callees.get(callee, "")))
                if position < len(tokens):
                    tokens[position] = pointer_kind(callee, position, min(counts), extents)
                    pointers.setdefault(callee, []).append(position)
            fields["callees"] = {**fields.get("callees", {}), **{callee: "".join(tokens) for callee, tokens in overrides.items()}}
            spec = make_spec(name, fields, [])
            retail = Machine(built, "retail", engine, spec, track=True)
            retail.bound = BOUND
        retail.sizing = None
        retail.layout_check = True          # issue 2 (s3-oracle-fix): a layout-dependent case faults, and no search keeps it
        retail.watch_rodata()
        # the function tables and the variables that point to them are the fixture's own wiring, not inputs
        wiring = set()
        for table in built.tables:
            wiring.update(range(table["table"], table["table"] + 4 * table["slots"]))
            if table.get("pointer") is not None:
                wiring.update(range(table["pointer"], table["pointer"] + 4))
        # The memory search (directed search: a mutant in a computation on a loaded field often needs one bit of that
        # field changed) varies the bytes a run loads, within what a callee can reach.  Hooks of the search, not of the Machine.
        reach = Reach(retail, wiring, [retail.entry + target - spec.body["offset"] for target in catalog.branch_targets(spec.body)])
        table_bytes, table_cases = set(), 0
        pool, kept, at_index, paths, on_path, faults = [], [], [], set(), {}, 0
        kept_seen = []                  # per kept case: its retail observation (a mutant run stops where it departs from it)
        kept_loads = []                 # per kept case: (read-only bytes its retail run loads, a callee got read-only data)
        loads_now = lambda: (frozenset(retail.rodata_reads), retail.rodata_all)
        missed, lint_dropped = {}, 0

        def frame_arguments(case):
            """{(callee, position): bytes written behind it} for the stack-range arguments of kind i that point into the
            body's own frame (within 0x1000 below the caller's stack pointer) on this case."""
            retail.sizing = {}
            try:
                observe(retail, case, len(kept))
            except ValueError:
                pass
            sized, retail.sizing = retail.sizing, None
            near = lambda value: layout.SP0 - 0x1000 <= value < layout.STACK_HI
            return {(callee, position): counts for (callee, position), counts in sized.items()
                    if any(position < len(args) and near(args[position]) for args in retail.arguments.get(callee, ()))}

        for _ in range(pool_size):
            case = fit(draw(rng, fields["arity"], seen_callees, seen_mmio, tables, domains, pointers, own_stack, arg_pointers, values, True))
            for visited in retail.edges.values():
                visited.clear()
            retail.visited = set()
            retail.rodata_reads.clear()
            try:
                seen = observe(retail, case, len(kept))
            except ValueError:
                seen = {"fault": "fixture"}
            seen_callees.update(call[0] for call in retail.calls)
            seen_mmio.update(address & ~3 for _, address, _, _ in retail.loads + retail.stores)
            if "fault" in seen:
                faults += 1
                continue
            if retail.lint:
                # s3-phy-cases: a call passes a stack-range value in an argument of kind i.  If it lies in the body's own
                # frame it is a frame address the sizing probe missed (search again, Resize); a computed value that only
                # happens to fall in the stack range is not one, and the case is left out (its comparison is not defined).
                retail.lint.clear()
                found = frame_arguments(case)
                for key, counts in found.items() if sizing_seed is None else ():
                    missed.setdefault(key, []).extend(counts)
                lint_dropped += not found
                continue
            number = len(pool)
            pool.append(case)
            path = tuple(sorted((pc, tuple(sorted(edges))) for pc, edges in retail.edges.items() if edges))
            for pc in retail.visited:
                on_path.setdefault(pc, []).append(number)
            fresh = retail.rodata_reads - table_bytes         # a table entry no kept case has loaded yet
            if path not in paths or (fresh and table_cases < TABLE_CASES):
                table_cases += path in paths
                paths.add(path)
                table_bytes |= retail.rodata_reads
                kept.append(number)
                at_index.append(digest(seen))
                kept_seen.append(seen)
                kept_loads.append(loads_now())
        retail.visited = None
        if not kept:
            raise ValueError(f"the retail body faulted on all {pool_size} drawn cases")
        if retail.undeclared:
            _, blocked = rom.slots()
            why = "; ".join(blocked[callee] for callee in sorted(retail.undeclared) if callee in blocked)
            raise ValueError(f"callees without derived argument kinds: {sorted(retail.undeclared)}" + (f" ({why})" if why else ""))
        if missed:
            # s3-phy-cases: pool cases reached a call passing a frame address the probe never saw: the search starts
            # over with what they show (same seed, same draws)
            raise Resize(missed)
        if retail.lint:
            raise ValueError("pointer arguments that need a declared kind: " + "; ".join(sorted(retail.lint))[:400])
        wide = 0
        literals = " ".join(text for _, text in packet.literal_table(spec.body)[0])
        own_tables = [(symbol, size) for symbol, size in tables if re.search(rf"&{re.escape(symbol)}\b", literals)]
        budget = [WIDE_RUNS]
        undeclared = 0          # cases dropped: with them a callee gets a stack pointer in an argument the sizing probe saw as a value
        for number in list(kept)[:WIDE_PATHS]:
            for flavour in WIDE:
                case = widen(retail, pool[number], len(kept), WIDE[flavour], seen_mmio, own_tables, domains, budget, pointers, fit)
                retail.lint.clear()
                if case is None or case in pool[len(pool) - wide:]:
                    continue
                retail.visited = set()
                seen = observe(retail, case, len(kept))
                visited, retail.visited = retail.visited, None
                if retail.lint:
                    retail.lint.clear()
                    undeclared += 1
                    continue
                for pc in visited:
                    on_path.setdefault(pc, []).append(len(pool))
                pool.append(case)
                kept.append(len(pool) - 1)
                at_index.append(digest(seen))
                kept_seen.append(seen)
                kept_loads.append(loads_now())
                wide += 1
        # The upper bits of an argument on whatever path they lead to.  `(uint8_t)mode == 2` for `mode == 2` differs only
        # for a mode that is not 2 but ends in 02, and that takes another path than the case with 2, so no widened
        # copy of that case can hold it.  (Found by a wrong-C mutant of the stop_tx_tone smoke source, round 6.)
        def admit(case):
            """Keep `case` if the retail body runs it inside the fixture's domain: no fault, no pointer or callee the
            fixture has no kind for, every callee result inside its domain."""
            if case in pool:
                return False
            retail.lint.clear()
            known = set(retail.undeclared)
            retail.visited = set()
            try:
                seen = observe(retail, case, len(kept))
            except ValueError:
                seen = {"fault": "fixture"}
            visited, retail.visited = retail.visited, None
            outside = any(result not in spec.return_domains[callee][1] for callee, result in retail.results
                          if callee in spec.return_domains)
            if "fault" in seen or retail.lint or retail.undeclared - known or outside:
                retail.lint.clear()
                retail.undeclared.intersection_update(known)
                return False
            for pc in visited:
                on_path.setdefault(pc, []).append(len(pool))
            pool.append(case)
            kept.append(len(pool) - 1)
            at_index.append(digest(seen))
            kept_seen.append(seen)
            kept_loads.append(loads_now())
            return True

        # The cases of the fixture prepared before: a new search only adds (s3-phy-cases, 2026-12-05)
        carried, carried_dropped = 0, 0
        for number, case in prior:
            # a stored case without the stack words the body reads saw the stack fill of its index there (index & 255 in
            # every byte, machine.run): those words are written into the case, so it is the same input at any index
            if len(case.get("stack", ())) < own_stack:
                case = dict(case, stack=tuple(case.get("stack", ())) + ((number & 255) * 0x01010101,) * (own_stack - len(case.get("stack", ()))))
            if case in pool and pool.index(case) in kept:
                carried += 1
            elif case in pool:                          # drawn again but not kept: kept now
                retail.lint.clear()
                seen = observe(retail, case, len(kept))
                kept.append(pool.index(case))
                at_index.append(digest(seen))
                kept_seen.append(seen)
                kept_loads.append(loads_now())
                carried += 1
            elif admit(case):
                carried += 1
            else:
                carried_dropped += 1
        free = 0
        path_cases = list(kept)[:len(paths) + table_cases][:WIDE_PATHS]          # the path cases themselves, not their wide copies
        for number in path_cases:
            base = pool[number]
            for position, value in enumerate(base.get("args", ())):
                if not isinstance(value, int):
                    continue
                for high in (0xFFFFFF00, 0xFFFF0000):
                    args = list(base["args"])
                    args[position] = value & ~high & 0xFFFFFFFF | high
                    case = fit(dict(base, args=tuple(args)))
                    if case != base and admit(case):
                        free += 1
        # Small argument domains enumerated (s3-phy-cases): an argument narrowed to 4 bits or fewer takes every value on
        # the first four path cases; one narrowed to 8 bits every value on the first path case that leads to a path
        # no kept case takes.
        enumerated = 0
        for position, (kind, bits) in sorted(arg_domains.items()):
            if kind != "z" or bits > 8:
                continue
            for number in path_cases[:4 if bits <= 4 else 1]:
                base = pool[number]
                if position >= len(base.get("args", ())) or not isinstance(base["args"][position], int):
                    continue
                for value in range(1 << bits):
                    args = list(base["args"])
                    args[position] = value
                    case = fit(dict(base, args=tuple(args)))
                    if case == base or case in pool:
                        continue
                    if bits > 4:
                        path = _path(retail, case, len(kept))
                        if path is None or path in paths:
                            continue
                        paths.add(path)
                    enumerated += admit(case)
        # Every call's result different.  A listed result repeats for the calls past the list, so a body that reads a
        # register ten times had its later values all equal, and two of them could be swapped unseen.  (Found by a
        # wrong-C mutant of the pbus_print smoke source, round 7.)  Each path case is kept again, on whatever path that
        # leads to, with a distinct word for each of the first RESULT_SLOTS calls of every callee that is called more
        # often than its results are listed, and once more with those words complemented.
        distinct = 0
        for number in path_cases:
            base = pool[number]
            try:
                observe(retail, base, len(kept))
            except ValueError:
                continue
            made = collections.Counter(call[0] for call in retail.calls)
            many = {callee: count for callee, count in made.items() if 0 < len(base.get("returns", {}).get(callee, ())) < count}
            # Round 10: each list also in falling order, and counting up from 0 and down from the mask.  A body that
            # stops at the first zero result never makes the second call of (0, 1) and makes it for (1, 0); and the
            # patterns are all odd, so a one-bit result domain got 1 for every call.
            for flip, order in ((flip, order) for flip in (0, 0xFFFFFFFF) for order in ("pattern", "falling", "count")) if many else ():
                returns = dict(base.get("returns", {}))
                for callee, count in sorted(many.items()):
                    mask = domains[callee][1].mask if domains and callee in domains else 0xFFFFFFFF
                    slots = range(min(count, RESULT_SLOTS))
                    if order == "count":
                        returns[callee] = [(i ^ flip) & mask for i in slots]
                    else:
                        values = [((PATTERN[i % len(PATTERN)] + 0x01010101 * (i // len(PATTERN))) ^ flip) & mask for i in slots]
                        returns[callee] = values if order == "pattern" else values[::-1]
                if admit(dict(base, returns=returns)):
                    distinct += 1
        # A field the body loads again after a call, changed by that callee while the body is inside it (a POKE model).
        # `flags = *p; f(); *p = flags | bit` for `f(); *p |= bit` differs only then, and no single-bit retail mutant
        # stands for it.  (Found by a wrong-C mutant of the pwdet_code_cal smoke source, round 7.)  What a callee can
        # reach is Reach's rule: the arena, and a frame slot whose address the body gave away.
        # Round 10, the standard of augment.py's sweep of libcoexist:
        #   * a field is one load, its address and width: two 16-bit fields of one word are two fields;
        #   * the callee puts in a whole other value: one the field holds in another kept case, then every byte
        #     complemented, then the lowest bit flipped; never bytes of two values joined;
        #   * every kept case that reloads the field is a base, with up to FIELD_VALUES values each;
        #   * a trial is kept if a candidate that read the field before the call and kept the value would be seen in
        #     it (Reach.observe_stale; what the body stores afterwards counts, the changed bytes included);
        #   * a pointer into the arena is replaced only by a pointer another case holds in the field, with the object
        #     that case built behind it (pointee): never by a made-up address, never pointing at fill.
        # Where no trial shows a kept value, the first trial the fixture admits is kept, as before round 10, and the
        # field is listed as not seen.
        changed, field_rows, field_budget = 0, [], [FIELD_STEPS]

        def stale_shows(trial, callee, old):
            """Where a candidate that kept the bytes at the addresses `old` across `callee` would be seen in `trial`: a
            list of words, [] for nowhere, None if the retail run of the trial is outside the fixture's domain."""
            retail.lint.clear()
            before = set(retail.undeclared)
            try:
                fresh = reach.observe(trial, len(kept))
                field_budget[0] -= retail.steps
                outside = any(result not in spec.return_domains[callee_][1] for callee_, result in retail.results
                              if callee_ in spec.return_domains)
                if "fault" in fresh or retail.lint or retail.undeclared - before or outside:
                    return None
                stale = reach.observe_stale(trial, len(kept), callee, old)
                field_budget[0] -= retail.steps
                return differences(fresh, stale)
            except ValueError:
                return None
            finally:
                retail.lint.clear()
                retail.undeclared.intersection_update(before)

        facts, reloaded = [], {}                          # of each kept case: what it reloads; field -> [(case, its bytes)]
        for position, number in enumerate(list(kept)):
            if "fault" in reach.observe(pool[number], len(kept)):
                facts.append(None)
                continue
            held = dict(reach.loads)                      # every byte the case loads, with the value at its last load
            held.update({address: value for address, (_, value) in reach.reloads.items()})
            held.update({address: value for address, (_, _, value) in reach.frame.items()})
            facts.append(dict(number=number, held=held, first=dict(reach.loads), keys={address: key for address, (_, key, _) in reach.frame.items()}))
            mine = {}
            for address, (callee, _) in sorted(reach.reloads.items()):
                if address not in wiring:
                    mine.setdefault((callee, "arena", reach.extents[address]), []).append(address)
            for address, (callee, key, _) in sorted(reach.frame.items()):
                mine.setdefault((callee, key[:-1], reach.frame_extents[address]), []).append(address)
            for key, addresses in mine.items():
                reloaded.setdefault(key, []).append((position, tuple(addresses)))
        for (callee, kind, extent), rows in reloaded.items():
            if kind == "arena":
                where_named = field_name(built, extent[0])
            else:                                         # a frame slot, named by how the callee reaches it (its POKE key)
                first = rows[0][1][0]
                behind = facts[rows[0][0]]["keys"][first][-1] - (first - extent[0])
                where_named = f"frame slot, {' '.join(str(part) for part in kind)} +{behind:#x}"
            row = dict(callee=callee, field=where_named, width=extent[1], state=None)
            field_rows.append(row)
            if changed >= FIELD_CASES:
                row["state"] = "not tried: case limit"
                continue
            done, fallback, pointer = None, None, False
            for position, addresses in rows:
                fact = facts[position]
                base = {key: value for key, value in pool[fact["number"]].items() if key != "note"}
                now = tuple(fact["held"][address] for address in addresses)
                word = int.from_bytes(bytes(now), "little")
                is_pointer = kind == "arena" and len(now) == 4 and arena_pointer(word)
                pointer = pointer or is_pointer
                donors = {}                               # another whole value of the field -> the first kept case that holds it
                for other in facts:
                    for source in ((other or {}).get("first", {}), (other or {}).get("held", {})):
                        if all(address in source for address in addresses):
                            donors.setdefault(tuple(source[address] for address in addresses), other["number"])
                donors.pop(now, None)
                made = [] if is_pointer else [tuple(byte ^ 0xFF for byte in now), (now[0] ^ 1,) + now[1:]]
                taken = sorted(donors)
                values = (taken[:FIELD_VALUES - len(made)] + [value for value in made if value not in donors])[:FIELD_VALUES]
                for value in values:
                    if field_budget[0] <= 0:
                        break
                    memory = None
                    if kind == "arena" and len(value) == 4 and arena_pointer(int.from_bytes(bytes(value), "little")):
                        if value not in donors:
                            continue                      # a made-up value that happens to be an address: not used
                        memory = pointee(retail, pool[donors[value]], base, int.from_bytes(bytes(value), "little"))
                        if memory is None:
                            continue                      # no case builds an object there
                    change = dict(zip(addresses, value))
                    models = poke_models(change if kind == "arena" else {fact["keys"][address]: byte for address, byte in change.items()})
                    trial = with_models(base, callee, models, memory)
                    shows = stale_shows(trial, callee, addresses)
                    if shows is None:
                        continue
                    if shows and admit(trial):
                        done = dict(state=f"closed: case {len(kept) - 1} with {bytes(value).hex()} for {bytes(now).hex()}",
                                    a_stale_read_shows_in=shows, **(dict(pointee_from_case=kept.index(donors[value])) if memory else {}))
                        break
                    if not shows and fallback is None and value in made:
                        fallback = trial
                if done or field_budget[0] <= 0:
                    break
            if done:
                changed += 1
                row.update(done)
            elif fallback is not None and fallback in pool and pool.index(fallback) in kept:
                # s3-oracle-fix: that case is one the earlier fixture kept for this field, carried into this search
                changed += 1
                row["state"] = (f"not seen: case {kept.index(pool.index(fallback))} kept as before round 10, carried "
                                f"(no trial shows a kept value)")
            elif fallback is not None and admit(fallback):
                changed += 1
                row["state"] = f"not seen: case {len(kept) - 1} kept as before round 10 (no trial shows a kept value)"
            else:
                row["state"] = ("not tried: step limit" if field_budget[0] <= 0 else
                                "open: a pointer, and no other case builds an object for it" if pointer else
                                "open: no trial the fixture admits")
        # The mirror (round 8): a word the body loads before a call and never loads again, changed by that callee.  The
        # retail run is the same with or without the change (it never looks again); a source that reads the word after
        # the call instead of before it is not.  `diff = p[507] - p[154]; f(...); use(diff)` read as `f(...); diff = ...`
        # passed every case.  (Found by a wrong-C mutant of the ram_wifi_set_tx_gain smoke source.)  One case per callee
        # and set of such bytes, from the path cases, every byte changed while the body is inside the callee: each by
        # another pattern, taken from its address, because the path that reaches the calls often has the table all
        # zeros, and complementing two equal bytes leaves their difference what it was.
        scramble = lambda address: ((address * 0x9E3779B1) >> 24 & 0xFF) or 0xFF
        kept_values, byte_sets = 0, set()
        for number in path_cases:
            base = pool[number]
            if "fault" in reach.observe(base, len(kept)):
                continue
            first_call = {}
            for index, call in enumerate(retail.calls):
                first_call.setdefault(call[0], index)
            loaded, last = dict(reach.loads), dict(reach.last)
            for callee, index in sorted(first_call.items()):
                done = [(address, value) for address, value in sorted(loaded.items()) if address not in wiring and last[address] <= index]
                key = (callee, tuple(address for address, _ in done))
                if not done or key in byte_sets or kept_values >= CALLEE_CHANGED_CASES:
                    continue
                byte_sets.add(key)
                models = [("POKE", address - layout.ARENA, bytes([value ^ scramble(address)])) for address, value in done[:MEMORY_BYTES]]
                if admit(dict(base, calls={**base.get("calls", {}), callee: list(base.get("calls", {}).get(callee, ())) + models})):
                    kept_values += 1
        image, entry = retail.image, retail.entry
        body = image.body()
        literal = lambda address: int.from_bytes(image.text[address - image.text_base:address - image.text_base + 4], "little")
        indirect = [entry + target - spec.body["offset"] for target in catalog.branch_targets(spec.body)]
        # The gate's mutants (sweep.py), class by class.  One that no kept case kills is first offered to the
        # prover (equivalent in every domain, or only outside an argument's documented domain); then the pool
        # cases on its path are tried, then the kept cases on its path with one scalar input changed by one bit
        # (flipped, added or subtracted), which is how `i > 16` for `i > 15` meets its 16.  What is left is
        # unclassified: the fixture is not ready.  A body that already has unclassified instruction mutants is
        # not searched for the other classes.
        survivors, unclassified = {}, []
        counts = {kind: dict(tried=0, killed_by_kept=0, cases_added=0, equivalent=0, outside_domain=0, hand_written=0, unclassified=0)
                  for kind in sweep.KINDS}
        from .families import phy_hand
        hand_dropped = []                                # hand-written entries whose facts did not re-derive
        narrow = {position: (1 << bits) - 1 for position, (kind, bits) in sorted(arg_domains.items()) if kind == "z"}
        limits = [(f"arg{position}", {2 + position: mask}, None) for position, mask in narrow.items()]
        # round 12: a range limit proves over the smallest mask that holds it (a superset of the range: sound)
        limits += [(f"range{position}", {2 + position: (1 << high.bit_length()) - 1}, None)
                   for position, (low, high, _) in sorted(arg_ranges.items()) if low >= 0]
        if len(narrow) > 1:
            limits.append(("arguments", {2 + position: mask for position, mask in narrow.items()}, None))
        limits += [(key, None, calls) for key, calls in sorted(sweep.call_domains(spec, built, image).items())]
        budget = [steps or SEARCH_STEPS]
        undeclared_before = set(retail.undeclared)

        def kills(case, patch, byte=None):
            """The retail digest of `case` at the next index if the mutant differs from it there.  `byte`: the
            address of a data mutant, which changes nothing in a run that does not load it."""
            retail.mutation = None
            try:
                seen = observe(retail, case, len(kept))
                budget[0] -= retail.steps
                if "fault" in seen or (byte is not None and not retail.rodata_all and byte not in retail.rodata_reads):
                    return None
                if any(value not in spec.return_domains[callee][1] for callee, value in retail.results if callee in spec.return_domains):
                    return None                       # a callee result outside its domain: the gate would not count the case
                if retail.undeclared - undeclared_before:
                    retail.undeclared.intersection_update(undeclared_before)
                    return None                       # it reaches a callee the fixture has no kinds for
                retail.mutation, retail.expect = patch, seen
                other = digest(observe(retail, case, len(kept)))
                budget[0] -= retail.steps
                return digest(seen) if other != digest(seen) else None
            except ValueError:
                return None
            finally:
                retail.mutation = retail.expect = None

        def numbered(case):
            """The case with pointer-valued arguments as the numbers they resolve to: their bits can then be varied."""
            return fit(dict(case, args=tuple(retail.value(item) if isinstance(item, tuple) else item for item in case.get("args", ()))))

        def under(ones, calls):
            """How a class (b) argument names the domain limit it rests on."""
            if ones:
                return (f"With the possible ones of the argument register(s) at entry as the domain limit allows "
                        f"({', '.join(f'a{r} {m:#x}' for r, m in sorted(ones.items()))}): ")
            return (f"With the possible ones of a10 after the call(s) at "
                    f"{', '.join(f'{pc - entry:#x}' for pc in sorted(calls))} as the callee's result domain allows "
                    f"({', '.join(sorted({f'{mask:#x}' for mask in calls.values()}))}): ")

        outgoing = sweep.outgoing_bytes(spec, built, image)       # rule R5: the stack-argument words the callees can access

        def proof_of(mutation, entry_ones, call_ones=None):
            return equiv.prove_mutation(body, entry, mutation, literal, indirect, not spec.void, entry_ones, call_ones, outgoing)

        # Branch outcomes no pool case reached: a killer case may sit one bit away from one (a result compared
        # with a constant that no draw holds).  The kept cases on the branch are tried with one input changed.
        # (s3-phy-cases: before the mutant sweep, so that the cases made here count there too.)
        completed = 0
        reached_now = {pc: set() for pc in retail.sites}

        def outcomes_of(case, index, patch=False):
            for visited in retail.edges.values():
                visited.clear()
            try:
                seen = observe(retail, case, index)
            except ValueError:
                return None
            completion_budget[0] -= retail.steps
            outside = sorted({callee for callee, value in retail.results
                              if callee in spec.return_domains and value not in spec.return_domains[callee][1]})
            if patch and outside and "fault" not in seen and not retail.lint and not set(outside) & set(case.get("returns", {})):
                # s3-phy-cases: the change led to a callee the case has no result for, and the stub's default word lies
                # outside its domain: the case is tried again with that callee returning 0 (inside every mask domain)
                return outcomes_of(dict(case, returns={**case.get("returns", {}), **{callee: [0] for callee in outside}}), index)
            if "fault" in seen or retail.lint or outside:
                retail.lint.clear()
                return None
            return seen, {pc: {insn.outcome(retail.sites[pc], nxt) for nxt in edges} - {None} for pc, edges in retail.edges.items() if edges}, case

        # its own budget (s3-phy-cases): the mutant search above often spends all of SEARCH_STEPS
        completion_budget, first_completed = [COMPLETION_STEPS], len(kept)
        for i, n in enumerate(kept):
            got = outcomes_of(pool[n], i)
            for pc, seen_here in (got[1] if got else {}).items():
                reached_now[pc] |= seen_here
        for pc, site in sorted(retail.sites.items()):
            missing = [need for need in site["need"] if need not in reached_now[pc]]
            if not missing or completion_budget[0] <= 0:
                continue
            bases = [n for n in kept if n in set(on_path.get(pc, ()))][:6]
            for n in bases:
                retail.mutation = None
                observe(retail, pool[n], len(kept))
                start = numbered(pool[n])
                slots = [slot for slot in _slots(start, [call[0] for call in retail.calls], seen_mmio, ())
                         if _current(start, slot) is not None]
                trials = itertools.chain(
                    (fit(_with(start, slot, change(_current(start, slot), 1 << bit) & 0xFFFFFFFF))
                     for slot in slots for change in (int.__xor__, int.__add__, int.__sub__) for bit in range(32)),
                    # a value the body compares with (branch_values), put in whole: `x == 160` from 0 is not one bit away
                    (fit(_with(start, slot, value)) for slot in slots for value in values[len(VALUES):]),
                    # every low byte of an argument
                    (fit(_with(start, slot, _current(start, slot) & ~0xFF | low)) for slot in slots if slot[0] in ("args", "stack")
                     for low in range(256)),
                    # one bit of one byte the run loads (phy_param + 0x2a0 is past what MEMORY_BYTES reached)
                    (trial for _ in [reach.observe(start, len(kept))] for trial in reach.trials(start, MEMORY_LIMIT)) if memory_search else ())
                for trial in trials:
                    if completion_budget[0] <= 0 or not missing:
                        break
                    got = outcomes_of(trial, len(kept), True) if trial != start else None
                    if got and got[1].get(pc, set()) & set(missing):
                        trial = got[2]
                        pool.append(trial)
                        kept.append(len(pool) - 1)
                        at_index.append(digest(got[0]))
                        kept_seen.append(got[0])
                        kept_loads.append(loads_now())
                        for site_pc, seen_here in got[1].items():
                            reached_now[site_pc] |= seen_here
                        missing = [need for need in site["need"] if need not in reached_now[pc]]
                        completed += 1
                if not missing or completion_budget[0] <= 0:
                    break
        for mutation in sweep.mutations(spec, image):
            kind, count = mutation["kind"], counts[mutation["kind"]]
            if kind != "instruction" and counts["instruction"]["unclassified"]:
                break
            count["tried"] += 1
            patch = (mutation["pc"], bytes.fromhex(mutation["original"]), bytes.fromhex(mutation["replacement"]))
            byte = mutation["pc"] if kind == "data" else None
            retail.mutation = patch
            killed = False
            for i, n in enumerate(kept):
                if byte is None or kept_loads[i][1] or byte in kept_loads[i][0]:
                    retail.expect = kept_seen[i]
                    killed = digest(observe(retail, pool[n], i)) != at_index[i]
                    retail.expect = None
                    if killed:
                        break
            if killed:
                count["killed_by_kept"] += 1
                continue
            retail.mutation = None
            entries = survivors.setdefault(mutation["at"], [])
            argument = proof_of(mutation, None)
            if argument:
                entries.append(dict(mutant=mutation["key"], cls="equivalent", argument=argument))
                count["equivalent"] += 1
                continue
            for limit, ones, calls in limits:
                argument = proof_of(mutation, ones, calls)
                if argument:
                    entries.append(dict(mutant=mutation["key"], cls="outside-domain", limit=limit, argument=under(ones, calls) + argument))
                    count["outside_domain"] += 1
                    break
            if argument:
                continue
            if not entries:
                del survivors[mutation["at"]]
            on = on_path.get(mutation["use"], ())
            found = None
            if kind == "instruction" or budget[0] > 0:
                candidates = [n for n in on if n not in kept]
                most = 300
                if len(candidates) > most:
                    candidates = [candidates[i * len(candidates) // most] for i in range(most)]
                found = next(((pool[n], want) for n in candidates for want in [kills(pool[n], patch, byte)] if want), None)
            if not found and budget[0] > 0:
                reached = set(on)
                for n in [n for n in kept if n in reached][:6]:
                    retail.mutation = None
                    observe(retail, pool[n], len(kept))
                    start = numbered(pool[n])
                    slots = [slot for slot in _slots(start, [call[0] for call in retail.calls], seen_mmio, ())
                             if _current(start, slot) is not None]
                    for slot in slots:
                        was = _current(start, slot)
                        for change in (int.__xor__, int.__add__, int.__sub__):
                            for bit in range(32):
                                if budget[0] <= 0:
                                    break
                                trial = fit(_with(start, slot, change(was, 1 << bit) & 0xFFFFFFFF))
                                want = kills(trial, patch, byte) if trial != start else None
                                if want:
                                    found = (trial, want)
                                    break
                            if found or budget[0] <= 0:
                                break
                        if found or budget[0] <= 0:
                            break
                    # s3-phy-cases: every low byte of an argument, and every value the body compares with (`(3 * i) & 0xFF`
                    # meets 254 only for i = 170: no one-bit change of a drawn value gets there)
                    for slot in (slot for slot in slots if slot[0] in ("args", "stack")) if not found else ():
                        was = _current(start, slot)
                        for value in itertools.chain((was & ~0xFF | low for low in range(256)), values[len(VALUES):]):
                            if budget[0] <= 0:
                                break
                            trial = fit(_with(start, slot, value & 0xFFFFFFFF))
                            want = kills(trial, patch, byte) if trial != start else None
                            if want:
                                found = (trial, want)
                                break
                        if found or budget[0] <= 0:
                            break
                    if not found and memory_search and budget[0] > 0:
                        # one bit of one byte the retail run of this case loads (at most MEMORY_BYTES of each sort), by
                        # the fixture before the run or by a callee that can reach the byte (Reach)
                        retail.mutation = None
                        reach.observe(start, len(kept))
                        first = reach.trials(start, MEMORY_BYTES)
                        tried = {repr(trial) for trial in first}
                        further = (trial for trial in reach.trials(start, MEMORY_LIMIT) if repr(trial) not in tried)
                        for trial in itertools.chain(first, further):
                            if budget[0] <= 0:
                                break
                            want = kills(trial, patch, byte)
                            if want:
                                found = (trial, want)
                                break
                    if found or budget[0] <= 0:
                        break
            retail.lint.clear()
            if found:
                retail.visited = set()
                shown = observe(retail, found[0], len(kept))
                visited, retail.visited = retail.visited, None
                if retail.lint:
                    retail.lint.clear()
                    undeclared += 1
                    found = None
            if found:
                if found[0] not in pool:
                    pool.append(found[0])
                    for pc in visited:                    # a case the search made: later searches may start from it
                        on_path.setdefault(pc, []).append(len(pool) - 1)
                kept.append(pool.index(found[0]))
                at_index.append(found[1])
                kept_seen.append(shown)
                kept_loads.append(loads_now())            # of the retail run just made for the pointer check
                count["cases_added"] += 1
            else:
                # Nothing kills it and the prover has no argument.  A hand-written classification (families/phy_hand.py)
                # is consulted only here, and counts only while the facts it states re-derive on this body and fixture;
                # it goes to review as any survivor does.  Otherwise the mutant is unclassified and holds the fixture.
                hand, dropped = phy_hand.classification(name, mutation, body, entry, indirect, fields)
                hand_dropped.extend(dropped)
                if hand:
                    survivors.setdefault(mutation["at"], []).append(hand)
                    count["hand_written"] += 1
                else:
                    count["unclassified"] += 1
                    unclassified.append(f"{mutation['at']:#x} [{kind}] `{mutation['was']}` -> `{mutation['now']}` ({mutation['key']})")
    stats = dict(completion_steps_left=completion_budget[0], enumerated_cases=enumerated, pool=pool_size, valid=len(pool) - wide, carried=carried, carried_dropped=carried_dropped,
                 arg_pointers={str(k): v for k, v in sorted(arg_pointers.items())}, stack_words=own_stack, branch_values=len(values) - len(VALUES), faulted=faults, outcomes_completed=completed, upper_bit_cases=free, distinct_result_cases=distinct, callee_changed_cases=changed, callee_changed_fields=field_rows, field_steps_left=field_budget[0], kept_value_cases=kept_values, paths=len(paths), table_cases=table_cases, wide=wide,
                 dropped_undeclared_pointer=undeclared, lint_dropped=lint_dropped, kept=len(kept), mutations=sum(row["tried"] for row in counts.values()),
                 proven_survivors=sum(len(v) for v in survivors.values()) - sum(row["hand_written"] for row in counts.values()),
                 hand_written_survivors=sum(row["hand_written"] for row in counts.values()), hand_entries_dropped=hand_dropped,
                 unclassified=len(unclassified),
                 callees=sorted(seen_callees), mmio=[hex(a) for a in sorted(seen_mmio)], sweep=counts, pointer_extents=extents,
                 search_steps_left=budget[0])
    return [pool[n] for n in kept], survivors, unclassified, stats


def prepare(name, pool_size=1200, steps=None, memory_search=False, base_cases=None):
    """`base_cases`: a directory of earlier fixtures whose cases are carried too (each pinned to the stack fill of its
    own index there), before the stored fixture's own."""
    started = time.perf_counter()
    result = dict(function=name, archive=ARCHIVE)
    try:
        fields = derive(name)
        result["spec"] = fields
        fresh = dict(fields)
        prior = [*prior_cases(name, SEEDS), *(prior_cases(name, base_cases) if base_cases else []), *prior_cases(name)]
        try:
            cases, survivors, unclassified, stats = search(name, fields, pool_size, steps, memory_search, prior)
        except Resize as resize:
            fields.clear()
            fields.update(fresh)
            cases, survivors, unclassified, stats = search(name, fields, pool_size, steps, memory_search, prior, resize.sizing)
            stats["resized"] = sorted(f"{callee} {position}" for callee, position in resize.sizing)
        if memory_search:
            stats["memory_search"] = True
        result.update(stats=stats, cases=[case_search.encode(case) for case in cases],
                      survivors={hex(offset): entries for offset, entries in survivors.items()}, unclassified=unclassified)
        if unclassified:
            result.update(status="unclassified-survivors", reason="; ".join(unclassified)[:1500])
        else:
            spec = make_spec(name, fields, cases, survivors)
            targets.TARGETS[name] = spec
            code, receipt = verify.run(name, engine_names=["xtemu"])
            result.update(status="ready" if code == 0 else "preflight-failed", reason=None if code == 0 else str(receipt.get("diagnostic"))[:1500])
    except (ValueError, KeyError, OSError) as error:
        result.update(status="not-prepared", reason=f"{type(error).__name__}: {error}"[:1500])
    result["seconds"] = round(time.perf_counter() - started, 1)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(result, separators=(",", ":")).replace('},{"', '},\n{"') + "\n")
    return name, result["status"], result.get("reason"), result["seconds"]


def load(name):
    path = OUT / f"{name}.json"
    return json.loads(path.read_text()) if path.is_file() else None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("names", nargs="*")
    parser.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 1))
    parser.add_argument("--pool", type=int, default=1200)
    parser.add_argument("--recheck", action="store_true", help="only look again at fixtures prepared against another catalog")
    parser.add_argument("--held", action="store_true", help="only the bodies whose stored search left unclassified survivors")
    parser.add_argument("--steps", type=int, help="directed-search budget per body in retail instructions (default SEARCH_STEPS)")
    parser.add_argument("--memory-search", action="store_true", help="let the directed search vary arena bytes the case loads")
    parser.add_argument("--base-cases", help="a directory of earlier fixtures whose cases are carried as well")
    args = parser.parse_args()
    if args.recheck:
        kept, reopened = recheck()
        for name, reason in sorted(reopened.items()):
            print(f"{name:40s} REOPENED {reason[:200]}")
        print(dict(kept=len(kept), reopened=len(reopened)))
        return
    taken = {name for name, spec in targets.TARGETS.items() if spec.family != "phy_auto"}
    names = args.names or sorted((body["names"][0] for body in catalog.load()["bodies"]
                                  if body["archive"] == ARCHIVE and body["names"][0] not in taken),
                                 key=lambda n: (catalog.find(n, ARCHIVE)["size"], n))
    counts = {}
    with ProcessPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        if args.held:
            names = [name for name in names if (OUT / f"{name}.json").is_file()
                     and json.loads((OUT / f"{name}.json").read_text()).get("status") == "unclassified-survivors"]
        for name, status, reason, seconds in pool.map(functools.partial(prepare, pool_size=args.pool, steps=args.steps,
                                                                        memory_search=args.memory_search, base_cases=args.base_cases), names):
            counts[status] = counts.get(status, 0) + 1
            print(f"{name:40s} {status:24s} {seconds:6.1f}s {(reason or '')[:150]}", flush=True)
    print(dict(sorted(counts.items())))


if __name__ == "__main__":
    main()
