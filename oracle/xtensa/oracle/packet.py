#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Render the blind packet for one body: what the C-generation worker receives.

A packet holds the body's identity, the recovered declaration, the declarations and literals the
body needs, the retail disassembly with relocations, and the ABI notes for windowed Xtensa.  It is
built from the pinned archive and the declaration fields of the target only: this module never
loads a fixture's cases, the expected observations, the smoke source or the mutants.

Usage: packet.py [NAME]        (no name: list function, member, section, offset, family; held fixtures included)
"""
if __package__ in (None, ""):
    import sys
    from pathlib import Path
    _here = Path(__file__).resolve().parent
    sys.path[:] = [p for p in sys.path if Path(p or ".").resolve() != _here]
    sys.path.insert(0, str(_here.parent))
    __package__ = "oracle"

import argparse
import re
import subprocess
import tempfile
from pathlib import Path

from . import catalog, insn, layout, objfile

ABI = """\
ABI notes (Xtensa LX7 windowed ABI, as GCC 15.2 `xtensa-esp32s3-elf-gcc -mlongcalls` compiles C):
- The function starts with `entry a1, FRAME` and returns with `retw.n`.  Its arguments arrive in
  a2..a7 (the caller's a10..a15), further ones on the caller's stack; it returns in a2 (a3 holds the
  high word of a 64-bit result).  Sub-word arguments and results are extended to 32 bits.
- Calls are `l32r a8, <literal>; callx8 a8` (the literal holds the callee's address) or `callx8`
  through another register for a function pointer or table slot.  Outgoing arguments are in
  a10..a15 and the result comes back in a10.  a8..a15 do not survive a call; a0..a7 do.
- `l32r aN, <literal>` loads a 32-bit constant or address from the literal pool ahead of the code.
  The Literals section below resolves each one.
- Nothing may be kept below the stack pointer: window overflow and interrupts write there.
- Write plain C.  No inline assembly, no `naked` functions, no calls into the original body, and
  no storage of your own that keeps state between calls: every static the retail code uses is
  declared below as an extern, under the name given.
- Your file is compiled exactly as: xtensa-esp32s3-elf-gcc {cflags} -c
  -ffreestanding means library calls are real calls: memcpy, memset, strlen and the like are never
  inlined, so each one is an extra call the grader sees.  Write loads and stores as plain
  dereferences (through a correctly typed pointer, or a volatile one for registers), not memcpy.""".format(cflags=" ".join(layout.CFLAGS))
HEADER = """\
Reimplement one named function for ESP32-S3 (Xtensa LX7, little endian, ILP32, windowed ABI).
Output one standalone, readable C translation unit that defines exactly this external function.
Use ISO C and standard headers as needed.  The firmware supplies the external storage and
functions declared below.  Reproduce the retail body's return value, its memory effects, the
order and arguments of its calls, and the order, width and values of its register accesses."""


def literal_table(body):
    """[(pool offset, text)] for the literals the body's l32r instructions load, and the externals
    it names: {"functions": [...], "data": [...], "sections": {alias: section}}."""
    obj = catalog.members(body["archive"])[body["member"]]
    section = obj.section(body["section"])
    lo, hi = body["offset"], body["offset"] + body["size"]
    pool = {r.offset: r for r in obj.relocs(section) if r.type == objfile.R_XTENSA_32}
    called = {r.symbol.name for r in obj.relocs(section) if r.type == objfile.R_XTENSA_ASM_EXPAND and lo <= r.offset < hi}
    siblings = {(b["section"], b["offset"]): b["names"][0] for b in catalog.load()["bodies"]
                if b["archive"] == body["archive"] and b["member"] == body["member"]}
    rows, names = {}, dict(functions=set(), data=set(), sections={})
    for instruction in catalog.instructions(body):
        if instruction.name != "l32r":
            continue
        at = instruction.ops[1]
        word = int.from_bytes(section.data[at:at + 4], "little")
        reloc = pool.get(at)
        if reloc is None:
            rows[at] = f"{word:#010x}"
            continue
        symbol, addend = reloc.symbol, word + reloc.addend
        if symbol.type == objfile.STT_SECTION:
            target = obj.section(symbol.name)
            if target.executable:
                name = siblings.get((symbol.name, addend))
                if name is None:
                    rows[at] = f"address {symbol.name}+{addend:#x} (code)"
                    continue
                names["functions"].add(catalog.c_name(name))
                rows[at] = f"&{catalog.c_name(name)}   (static function, {symbol.name}+{addend:#x})"
            elif ".str" in symbol.name and target.kind == "rodata":
                end = target.data.index(b"\0", addend)
                rows[at] = "string " + _c_string(target.data[addend:end])
            else:
                alias = catalog.section_alias(body["member"], symbol.name)
                names["sections"][alias] = f"{symbol.name} ({target.kind}, {target.size} bytes)"
                rows[at] = f"&{alias}" + (f" + {addend:#x}" if addend else "") + f"   (static storage, section {symbol.name})"
        else:
            kind = "functions" if symbol.name in called or symbol.type == objfile.STT_FUNC else "data"
            if kind == "data" and catalog.global_symbols().get(symbol.name, ("",))[0] == "func":
                kind = "functions"
            names[kind].add(symbol.name)
            rows[at] = f"&{symbol.name}" + (f" + {addend:#x}" if addend else "")
    return sorted(rows.items()), names


def _c_string(data):
    out = "".join(chr(b) if 32 <= b < 127 and b not in (34, 92) else {10: "\\n", 9: "\\t", 34: '\\"', 92: "\\\\"}.get(b, f"\\x{b:02x}") for b in data)
    return f'"{out}"'


def disassembly(body):
    """objdump -dr of the body and of the literals it loads, cut by address (never by label), and
    checked against the catalog's instruction count."""
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / body["member"]
        path.write_bytes(catalog.member_bytes(body["archive"], body["member"]))
        dump = subprocess.run([str(layout.tool("objdump")), "-dr", "-j", body["section"], str(path)],
                              capture_output=True, text=True, check=True).stdout
    lo, hi = body["offset"], body["offset"] + body["size"]
    code = catalog.instructions(body)
    literals = {i.ops[1] for i in code if i.name == "l32r"}
    out, keep, count = [], False, 0
    for line in dump.splitlines():
        head = re.match(r"^\s*([0-9a-f]+):\s+([0-9a-f]+)\s*(\S*)", line)
        reloc = re.match(r"^\s+([0-9a-f]+): R_XTENSA", line)
        if head:
            address = int(head[1], 16)
            keep = lo <= address < hi or address in literals
            if keep and lo <= address < hi and head[3] and head[3] != ".byte":
                count += 1
        elif not reloc:
            keep = False
        if keep:
            out.append(line.rstrip())
    if count != len(code):
        raise ValueError(f"{body['names'][0]}: packet lists {count} instructions, the catalog has {len(code)}")
    return "\n".join(out)


def a2_at_returns(body):
    """{offset-absolute pc of a return: the writes of a2 that can reach it}: a frozenset of the pcs of the
    instructions that write a2 last on some path to that return, with "entry" where a path writes none
    (reaching definitions over the control-flow graph of the pinned code)."""
    code = catalog.instructions(body)
    base, by_pc = body["offset"], {one.pc: one for one in code}
    indirect = catalog.branch_targets(body)
    loop_back = {one.ops[-1]: one.pc + one.size for one in code if one.name in insn.LOOPS}
    writes_a2 = {one.pc for one in code if one.name and one.name not in insn.CALLS and 2 in insn.roles(one.name, one.ops)[1]}
    state, work, returns = {base: frozenset(("entry",))}, [base], {}
    while work:
        pc = work.pop()
        one = by_pc.get(pc)
        if one is None or one.name is None:
            continue
        after = frozenset((pc,)) if pc in writes_a2 else state[pc]
        fall = one.pc + one.size
        if one.name in insn.RETURNS:
            returns[pc] = returns.get(pc, frozenset()) | after
            continue
        successors = ([one.ops[-1]] if one.name == "j" else list(indirect) if one.name == "jx" else
                      [fall, one.ops[-1]] if one.name in insn.BRANCHES or one.name in insn.LOOPS else [fall])
        if fall in loop_back and one.name != "j":
            successors.append(loop_back[fall])
        for nxt in successors:
            merged = after if nxt not in state else state[nxt] | after
            if nxt not in state or merged != state[nxt]:
                state[nxt] = merged
                work.append(nxt)
    return returns


def result_sources(body):
    """How a2 reaches the body's returns (result policy, coordinator ruling after review 03, fail closed).  Each write
    of a2 that can reach a return is
      deliberate  some path from it to a return reads a2 nowhere before the return: the value was computed for the
                  return (a `movi a2, K`, or a computed `or a2, a4, a2` before `retw`)
      leftover    every path from it to a return reads a2 first: a working value the body used, still in a2
    and "entry" (no write on some path) is a pass-through of the incoming a2.  A path through an instruction the
    decoder does not know, or through `jx`, counts as deliberate.  Returns dict(deliberate=[pc], leftover=[pc],
    passthrough=bool)."""
    code = catalog.instructions(body)
    by_pc = {one.pc: one for one in code}
    indirect = catalog.branch_targets(body)
    loop_back = {one.ops[-1]: one.pc + one.size for one in code if one.name in insn.LOOPS}

    def successors(one):
        fall = one.pc + one.size
        out = ([one.ops[-1]] if one.name == "j" else list(indirect) if one.name == "jx" else
               [fall, one.ops[-1]] if one.name in insn.BRANCHES or one.name in insn.LOOPS else [fall])
        if fall in loop_back and one.name != "j":
            out.append(loop_back[fall])
        return out

    def reaches_return_unread(start):
        seen, work = set(), list(start)
        while work:
            pc = work.pop()
            if pc in seen:
                continue
            seen.add(pc)
            one = by_pc.get(pc)
            if one is None or one.name is None:
                return True                                   # unknown code: fail closed
            if one.name in insn.RETURNS:
                return True
            reads, writes = insn.roles(one.name, one.ops)
            if 2 in reads:
                continue                                      # this path reads the value first
            if 2 in writes and one.name not in insn.CALLS:
                continue                                      # overwritten: that write is judged on its own
            work.extend(successors(one))
        return False

    deliberate, leftover, passthrough = set(), set(), False
    for definitions in a2_at_returns(body).values():
        for definition in definitions:
            if definition == "entry":
                passthrough = True
                continue
            one = by_pc[definition]
            (deliberate if reaches_return_unread(successors(one)) else leftover).add(definition)
    return dict(deliberate=sorted(deliberate), leftover=sorted(leftover - deliberate), passthrough=passthrough)


def constant_returns(body):
    """The constants the body returns, if a2 is deliberately set before every return: on every path to every
    return the last write of a2 is `movi a2, K` or `movi.n a2, K`.  Sorted [K, ...]; None where any path reaches a
    return with another write of a2, or with none.  (2a, round 8: an explicit constant in a2 on every return path
    is positive evidence of an int return, whatever the callers do with a10.)"""
    by_pc = {one.pc: one for one in catalog.instructions(body)}
    returns = a2_at_returns(body)
    constants = set()
    for definitions in returns.values():
        for definition in definitions:
            one = by_pc.get(definition) if definition != "entry" else None
            if one is None or one.name not in ("movi", "movi.n") or one.ops[0] != 2:
                return None
            constants.add(one.ops[1])
    return sorted(constants) if returns else None


def result_register(body):
    """What a2 holds at the body's returns where that is not a value the body computes: [(description, return
    offsets, on every path to those returns)].  ABI recovery from the pinned code only: the last write of a2
    that can reach each return (reaching definitions over the control-flow graph), described where it is
      nothing at all       a2 still holds what the caller passed (the first argument, if the body takes one)
      an l32r              the literal, by its text in the Literals section (plus a constant added by addi/addmi)
      a table slot         the function pointer loaded from g_phyFuns+offset (or the table pointer itself)
    A copy (mov.n) of such a register counts as that value.  Anything else is a computed value and is not listed."""
    code = catalog.instructions(body)
    base, by_pc = body["offset"], {}
    literals = {offset: text.split("   (")[0] for offset, text in literal_table(body)[0]}
    indirect = catalog.branch_targets(body)
    joins = {one.ops[-1] for one in code if one.name and (one.name in insn.BRANCHES or one.name in insn.LOOPS or one.name == "j")}
    joins |= {one.pc + one.size for one in code if one.name in insn.LOOPS} | set(indirect)
    loop_back = {one.ops[-1]: one.pc + one.size for one in code if one.name in insn.LOOPS}
    held, described = {}, {}                          # register -> what it holds; pc of a write of a2 -> description or None
    for one in code:
        by_pc[one.pc] = one
        if one.pc in joins or one.name is None:
            held = {}
        if one.name is None:
            continue
        if one.name in insn.CALLS:
            held = {r: t for r, t in held.items() if r < 8} if one.name in ("call8", "callx8") else {}
            continue
        _, writes = insn.roles(one.name, one.ops)
        new = None
        if one.name == "l32r":
            new = ("literal", literals.get(one.ops[1], f"the word at {one.ops[1]:#x}"))
        elif one.name in ("l32i", "l32i.n"):
            source = held.get(one.ops[1])
            if source and source[0] == "literal" and source[1] in ("&g_phyFuns", "&rom_phyFuns") and one.ops[2] == 0:
                new = ("table", source[1][1:])
            elif source and source[0] == "table":
                new = ("slot", source[1], one.ops[2])
        elif one.name == "mov.n" or (one.name == "or" and len(one.ops) == 3 and one.ops[1] == one.ops[2]):
            new = held.get(one.ops[1])
        elif one.name in ("addi", "addi.n", "addmi") and held.get(one.ops[1], ("",))[0] == "literal":
            new = ("literal", f"{held[one.ops[1]][1]} + {one.ops[2]:#x}" if one.ops[2] >= 0 else f"{held[one.ops[1]][1]} - {-one.ops[2]:#x}")
        for register in writes:
            held.pop(register, None)
        if len(writes) == 1 and new:
            held[next(iter(writes))] = new
        if 2 in writes:
            described[one.pc] = new
    returns = a2_at_returns(body)
    args, _ = catalog.args_read(body)

    def text(definition):
        if definition == "entry":
            return ("the first argument, unchanged (the body never writes a2 on this path)" if 2 in args else
                    "what the caller had in a10, the first argument register (the body neither reads nor writes a2 on this path)")
        what = described[definition]
        if what is None:
            return None
        where = f" (loaded at +{definition - base:#x})"
        if what[0] == "literal":
            return f"the literal {what[1]}" + where.replace("loaded", "set")
        if what[0] == "table":
            return f"the table pointer loaded from {what[1]}" + where
        return f"the slot function pointer loaded from {what[1]}+{what[2]:#x}" + where
    out = {}
    for pc, definitions in sorted(returns.items()):
        for definition in definitions:
            description = text(definition)
            if description:
                row = out.setdefault(description, [[], True])
                row[0].append(pc - base)
                row[1] = row[1] and len(definitions) == 1
    return [(description, offsets, always) for description, (offsets, always) in out.items()]


def result_lines(spec):
    """The packet's statement of what a2 holds at return, for a body whose result is compared although a2 is not
    (or not always) a value it computes; [] for a void body and for one that always computes its result."""
    if spec.void:
        return []
    evidence = getattr(spec, "result_evidence", None) or {}
    readers = (f"; {evidence['callers_reading_a10']} of {evidence['calls']} pinned callers read it" if evidence.get("calls") else
               "; no pinned caller is visible" if "calls" in evidence else "")
    constants = constant_returns(spec.body)
    if constants is not None:
        # a deliberate result: the callers' use of a10 does not decide this one
        values = ", ".join(str(value) for value in constants)
        return [f"a2 at return: returns {values} (set by movi before every return, on every path). The result is compared."]
    lines = []
    for description, offsets, always in result_register(spec.body):
        at = ", ".join(f"+{offset:#x}" for offset in offsets)
        lines.append(f"a2 at return: {description}" + ("" if always else ", on some paths") + f" [return at {at}]{readers}. "
                     "The result is compared: return exactly this.")
    return lines


def render(spec, fixture_status=None):
    """The packet text.  `fixture_status` (ready.py passes it) adds the fixture's validation line;
    render() itself never loads the fixture."""
    body = spec.body
    name = catalog.c_name(spec.name)
    literals, names = literal_table(body)
    args, complete = catalog.args_read(body)
    lines = [HEADER, "",
             f"Target: {catalog.TARGET}",
             f"Archive: {body['archive']}  SHA-256: {catalog.PINNED_ARCHIVES[body['archive']][1]}",
             f"Member: {body['member']}  Section: {body['section']}  Offset: {body['offset']:#x}  Size: {body['size']} bytes",
             f"Prototype: {spec.ret} {name}({spec.params});"]
    if fixture_status:
        lines.append("Fixture: " + fixture_status)
    if name != spec.name:
        lines.append(f"The retail symbol is `{spec.name}`; define it under the C name `{name}`.")
    if len(body["names"]) > 1:
        lines.append(f"Aliases at the same address: {', '.join(body['names'][1:])}")
    lines.append("Argument registers the body reads before writing: " + (", ".join(f"a{r}" for r in args) or "none")
                 + ("" if complete else " (indirect jump: analysis incomplete)"))
    lines += result_lines(spec)
    if spec.contract:
        lines += ["", "Supported input domain: " + spec.contract]
    reached = set(names["functions"]) | ({name for name in spec.return_domains if "_slot_" in name}
                                         if any(symbol in spec.tables for symbol in names["data"]) else set())
    lines += [f"Domain limit ({key}): {text}" for key, text in spec.limits_for(reached).items()]
    lines += ["", "Declarations:"]
    if spec.declarations.strip():
        lines.append(spec.declarations.strip())
    declared = spec.declarations
    for function in sorted(names["functions"]):
        if not re.search(rf"\b{re.escape(function)}\b", declared):
            lines.append(f"/* external function, prototype not recovered: {function} */")
    for symbol in sorted(names["data"]):
        if not re.search(rf"\b{re.escape(symbol)}\b", declared):
            lines.append(f"/* external storage, type not recovered: {symbol} */")
    for alias, where in sorted(names["sections"].items()):
        if not re.search(rf"\b{re.escape(alias)}\b", declared):
            lines.append(f"extern uint8_t {alias}[];   /* retail static storage: {where} */")
    lines += ["", ABI, "", "Literals (pool offset: value):"]
    lines += [f"  {offset:#06x}: {text}" for offset, text in literals] or ["  none"]
    lines += ["", "Retail disassembly with relocations:", disassembly(body)]
    return "\n".join(lines) + "\n"


def main():
    from .targets import HELD, TARGETS
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("name", choices=sorted(TARGETS) + sorted(HELD), nargs="?", metavar="NAME")
    args = parser.parse_args()
    if args.name is None:          # held fixtures are listed with the family "<family>,held"
        for name, spec in list(TARGETS.items()) + list(HELD.items()):
            print(name, spec.member, spec.section, hex(spec.offset), spec.family + (",held" if spec.held else ""), sep="\t")
        return
    # the packet is the same for a held fixture: it never shows the fixture (blind)
    print(render(TARGETS.get(args.name) or HELD[args.name]), end="")


if __name__ == "__main__":
    main()
