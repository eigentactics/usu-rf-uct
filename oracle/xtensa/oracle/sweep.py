# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""The retail mutations of the classified preflight sweep (the gate), in a fixed order.

Four classes (integrator decision, 2026-12-04, round 5).  A fixture is ready only if every mutant
is caught by a case or is a classified survivor (survivors.py):

  instruction  insn.mutations: at most two single-bit replacements per instruction.
  immediate    insn.neighbours: the nearest smaller and larger value an immediate operand encodes.
  literal      the words the body's l32r instructions load.  A plain constant gets every single-bit
               flip and its value +1 and -1; the address of data gets every single-bit flip.  The
               address of code (a call target) is left alone, like branch and call targets of the
               instruction class: a wild jump only proves that faults are seen.
  data         the read-only bytes those data addresses point at, every single-bit flip of each:
               the whole section or object for a table, the string itself for a string literal.
               Only storage the body reads through that address (loads_through): a table whose
               address the body merely stores or passes by value is another body's data.  A stored
               address counts as read (fail closed) unless no load of the body can read the stored
               word afterwards (reloaded): a spilled and reloaded table pointer is a read.  It is
               outside this body's class only because the reader's own fixture owns those reads:
               where the address goes to a callee that is not a body of the pinned catalog, or is
               stored, no pinned fixture owns them, and the receipt says so (data_scope).  Words
               of the storage that hold addresses (jump tables, pointer tables) are left alone.

Each mutation is dict(kind, pc, original, replacement, was, now, at, key, use):
  pc, original, replacement   the bytes to patch in the retail image (Machine.mutation)
  at, key                     what identifies the mutant in receipts, classifications and approvals:
                              the offset from the body's entry of the instruction (for a literal or
                              data byte: of the first l32r that loads it) and the replacement as text
  use                         the pc whose execution reaches the mutant (case search)
"""
import functools
import re
import types

from . import catalog, equiv, insn, objfile

KINDS = ("instruction", "immediate", "literal", "data")
M32 = 0xFFFFFFFF
POINTER_MATH = frozenset("add add.n addi addi.n addmi sub addx2 addx4 addx8 subx2 subx4 subx8".split())


def image_bytes(image, address, size):
    """`size` bytes of the linked image at `address` (relocated, unlike the member's section data)."""
    for section in image.obj.sections:
        if section.kind is not None and section.addr <= address and address + size <= section.addr + section.size and section.data:
            return bytes(section.data[address - section.addr:address - section.addr + size])
    raise ValueError(f"{address:#x}+{size} is not in a loaded section of the image")


WIDTHS = equiv.WIDTHS


def frame_facts(body):
    """(a1 is the entry stack pointer throughout, a1 is used only as the base of loads and stores).
    The first is False for a body that writes a1 after its entry (movsp, arithmetic on a1): a frame offset
    then names no fixed slot.  The second is False where the stack pointer is copied or computed with
    (addi rX, a1, k; mov.n rX, a1; ...): a load through another register may then read a frame slot."""
    fixed = private = True
    for index, one in enumerate(body):
        if one.name is None:
            return False, False
        reads, writes = insn.roles(one.name, one.ops)
        if 1 in writes and not (index == 0 and one.name == "entry"):
            fixed = False
        if one.name in insn.CALLS or one.name in insn.RETURNS or one.name == "entry":
            continue                                  # the window mechanism uses a1; it takes no copy of it
        if 1 in reads and not (one.name in WIDTHS and one.ops[1] == 1 and one.ops[0] != 1):
            private = False
    return fixed, fixed and private


def _place(one, known, fixed):
    """Where a load or store accesses memory: ("frame", offset), ("abs", address), or None (not known)."""
    base, offset = one.ops[1], one.ops[2]
    if base == 1:
        return ("frame", offset) if fixed else None
    interval = (known or {}).get(one.pc, [None] * 16)[base]
    if interval is not None and interval[0] == interval[1]:
        return ("abs", (interval[0] + offset) & M32)
    return None


def reloaded(body, store, known=None, indirect=()):
    """Can a load of the body read, afterwards, any byte the store at pc `store` writes?  The first such load's
    pc, or None.  `known` is equiv.ranges for the body: a base register that is one constant there names an
    absolute address.  Fail closed:
      * a frame slot (base a1, with a1 never changed after entry): any load from a1 that overlaps a byte of
        the slot and is reachable after the store; and, unless a1 is used only as a load and store base, any
        reachable load whose address is not known;
      * a global (a constant base): any reachable load from a constant address that overlaps it, and any
        reachable load whose address is not known (a pointer may hold the global's address);
      * a store whose address is not known: every reachable load, except loads from a frame no pointer can reach.
    Reachable means along any path of the control-flow graph from the store; a later overwrite does not end it.
    An instruction that is not decoded counts as such a load."""
    by_pc = {one.pc: one for one in body}
    loop_back = {one.ops[-1]: one.pc + one.size for one in body if one.name in insn.LOOPS}
    fixed, private = frame_facts(body)
    first = by_pc[store]
    target, size = _place(first, known, fixed), WIDTHS[first.name]
    seen, work = set(), list(equiv.successors(first, loop_back, indirect))
    while work:
        at = work.pop()
        if at in seen:
            continue
        seen.add(at)
        one = by_pc.get(at)
        if one is None or one.name is None:
            return at
        if one.name in equiv.LOADS:
            place = _place(one, known, fixed)
            if target is None or place is None:
                frame = place if target is None else target
                if not (frame is not None and frame[0] == "frame" and private):
                    return at                         # an address that is not known may be the same one
            elif target[0] == place[0] and target[1] < place[1] + WIDTHS[one.name] and place[1] < target[1] + size:
                return at
        work.extend(equiv.successors(one, loop_back, indirect))
    return None


def loads_through(spec, body, uses, indirect=(), passed=None, stored=None, known=None):
    """Does the body read memory through the address these l32r instructions load?  True if the register,
    or pointer arithmetic on it, is the base of a load, an argument a callee reads through (kind s, f or
    pN, or a memcpy/memmove operand), or the result of a function whose result is compared as a string.
    A store of the address is a read as well (fail closed), unless no load of the body can read the stored
    word afterwards (reloaded; `known` is equiv.ranges, which names the constant addresses).  An address that
    is only passed by value, or stored where the body cannot load it again, is not read by this body.
    `passed` and `stored`, if given, collect where that happens: {(pc of the call, argument position)} and
    {pc of the store}."""
    by_pc = {one.pc: one for one in body}
    loop_back = {one.ops[-1]: one.pc + one.size for one in body if one.name in insn.LOOPS}
    pointer_args = {0, 1} if spec.builtins else set()
    for kinds in spec.callees.values():
        tokens = re.findall(r"sp|p\d+|[isfx]", kinds)
        for position, token in enumerate(tokens):
            if token == "f":
                pointer_args |= set(range(position, 6))
            elif token == "s" or (token[0] == "p" and token != "sp"):
                pointer_args.add(position)
    state, work = {}, []
    for pc in uses:
        for nxt in equiv.successors(by_pc[pc], loop_back, indirect):
            state[nxt] = state.get(nxt, frozenset()) | {by_pc[pc].ops[0]}
            work.append(nxt)
    while work:
        at = work.pop()
        one, held = by_pc.get(at), state[at]
        if one is None or one.name is None:
            if held:
                return True                           # not followed: assume it reads
            continue
        name, ops = one.name, one.ops
        if at in uses:
            after = held | {ops[0]}
        elif name in equiv.LOADS:
            if ops[1] in held:
                return True
            after = held - {ops[0]}
        elif name in insn.CALLS:
            if name not in equiv.CALL8:
                if held:
                    return True                       # a call this file does not model: assume it reads
                after = frozenset()
            else:
                if any(10 + position in held for position in pointer_args):
                    return True
                for position in range(6):
                    if 10 + position in held and passed is not None:
                        passed.add((at, position))    # handed to a callee by value: that callee's reads, not this body's
                after = frozenset(register for register in held if register < 8)
        elif name in insn.RETURNS:
            if 2 in held and spec.ret_kind == "s":
                return True
            continue
        else:
            reads, writes = insn.roles(name, ops)
            if name in equiv.STORES and ops[0] in held:
                if reloaded(body, at, known, indirect) is not None:
                    return True                       # the body can load the stored address again: assume it reads through it
                if stored is not None:
                    stored.add(at)
            moved = name == "mov.n" or (name == "or" and len(ops) == 3 and ops[1] == ops[2]) or name in POINTER_MATH or name in equiv.CMOVES
            carried = moved and any(register in held for register in reads)
            after = (held - set(writes)) | (set(writes) if carried else set())
        for nxt in equiv.successors(one, loop_back, indirect):
            merged = state.get(nxt, frozenset()) | after
            if nxt not in state or merged != state[nxt]:
                state[nxt] = merged
                work.append(nxt)
    return False


def literals(spec, image):
    """The literals of the body's l32r instructions: [dict(address, value, uses, kind, ...)], kind
    "constant", "data" or "code"; a data literal into read-only storage also has label, base, lo,
    hi and bytes (the extent it points into)."""
    body = spec.body
    obj = catalog.members(body["archive"])[body["member"]]
    section = obj.section(body["section"])
    pool = {r.offset: r for r in obj.relocs(section) if r.type == objfile.R_XTENSA_32}
    lo, hi = body["offset"], body["offset"] + body["size"]
    called = {r.symbol.name for r in obj.relocs(section) if r.type == objfile.R_XTENSA_ASM_EXPAND and lo <= r.offset < hi}
    shift = image.entry - body["offset"]              # the image address of the section's first byte
    by_index = {s.index: s for s in obj.sections}
    out = {}
    for one in image.body():
        if one.name != "l32r":
            continue
        address = one.ops[1]
        if address in out:
            out[address]["uses"].append(one.pc)
            continue
        value = int.from_bytes(image.text[address - image.text_base:address - image.text_base + 4], "little")
        row = out[address] = dict(address=address, value=value, uses=[one.pc], kind="constant")
        reloc = pool.get(address - shift)
        if reloc is None:
            continue
        word = int.from_bytes(section.data[address - shift:address - shift + 4], "little")
        symbol, addend = reloc.symbol, (word + reloc.addend) & M32
        if symbol.type == objfile.STT_SECTION:
            target = obj.section(symbol.name)
            if target.executable:
                row["kind"] = "code"
                continue
            row["kind"] = "data"
            if target.size:
                row["object"] = ((value - addend) & M32, target.size)      # the section is the object (rule R9)
            if target.kind == "rodata" and addend < target.size:
                if ".str" in symbol.name:
                    first, last = addend, target.data.index(b"\0", addend) + 1
                else:
                    first, last = 0, target.size
                row.update(label=catalog.section_alias(body["member"], symbol.name) or symbol.name, base=value - addend,
                           lo=first, hi=last, section=target)
        else:
            if symbol.name in called or symbol.type == objfile.STT_FUNC or catalog.global_symbols().get(symbol.name, ("",))[0] == "func":
                row["kind"] = "code"
                continue
            row["kind"] = "data"
            target = by_index.get(symbol.shndx) if symbol.defined else None
            extent = symbol.size if symbol.defined else (lambda found: found[1] if found and found[0] == "data" else 0)(
                catalog.global_symbols().get(symbol.name))
            if extent:
                row["object"] = ((value - addend) & M32, extent)           # the symbol's own object (rule R9)
            if target is not None and target.kind == "rodata" and symbol.size:
                first, last = symbol.value, symbol.value + symbol.size
                row.update(label=symbol.name, base=value - addend - symbol.value, lo=first, hi=last, section=target)
    indirect = [image.entry + target - body["offset"] for target in catalog.branch_targets(body)]
    code = image.body()
    word = lambda address: int.from_bytes(image.text[address - image.text_base:address - image.text_base + 4], "little")
    known = equiv._ranges(code, image.entry, word, indirect) if any("section" in row for row in out.values()) else None
    for row in out.values():
        if "section" in row:
            target = row.pop("section")
            # words of the storage that hold addresses (a jump table, a table of pointers) are left alone, like code addresses
            row["addresses"] = {r.offset + i for r in obj.relocs(target) if r.type == objfile.R_XTENSA_32 for i in range(4)}
            row["bytes"] = image_bytes(image, row["base"] + row["lo"], row["hi"] - row["lo"])
            row["passed"], row["stored"] = set(), set()
            row["loads"] = loads_through(spec, code, row["uses"], indirect, row["passed"], row["stored"], known)
    return [out[address] for address in sorted(out)]


def data_scope(spec, built, image):
    """Read-only storage whose address the body takes without reading it, for the receipt.  Such storage is
    outside this body's data class because whoever reads it has those reads in its own fixture; where that
    reader is not a body of the pinned catalog (a ROM function, or not known), the receipt says so."""
    targets = call_targets(spec, built, image)
    entry, out = image.entry, []
    for row in literals(spec, image):
        if "bytes" not in row or row["loads"]:
            continue
        for pc, position in sorted(row["passed"]):
            callee = targets.get(pc)
            owner = _owner(callee)
            out.append(dict(storage=row["label"], bytes=len(row["bytes"]), use=f"passed by value in a{10 + position} at {pc - entry:#x}",
                            callee=callee or "not resolved", callee_in_catalog=bool(owner),
                            note=(f"the reads belong to the fixture of {owner}" if owner else
                                  "no pinned fixture owns the reads of this storage: the callee is "
                                  + ("a ROM function or outside the pinned archives" if callee else "not resolved at the call"))))
        for pc in sorted(row["stored"]):
            out.append(dict(storage=row["label"], bytes=len(row["bytes"]), use=f"address stored to memory at {pc - entry:#x}",
                            callee=None, callee_in_catalog=False,
                            note="no load of this body can read the stored word afterwards (sweep.reloaded), so whichever "
                                 "body loads that pointer reads the storage; this fixture does not show which"))
        if not row["passed"] and not row["stored"]:
            out.append(dict(storage=row["label"], bytes=len(row["bytes"]), use="address taken, then neither read, passed nor stored",
                            callee=None, callee_in_catalog=False, note="not read by anything this body does"))
    return out


def _owner(callee):
    """The catalog body ("archive:function") that a resolved callee is, or None (a ROM function, a slot whose
    function is in the ROM only, a callback of the fixture)."""
    if not callee:
        return None
    names = [callee]
    if "_slot_0x" in callee:
        from . import rom
        offset = int(callee.rsplit("_", 1)[1], 16)
        names = [rom.overrides()[offset]] if callee.startswith("phyfun_slot") and offset in rom.overrides() else []
    for name in names:
        for archive in catalog.PINNED_ARCHIVES:
            try:
                catalog.find(name, archive)
                return f"{archive}:{name}"
            except (KeyError, ValueError, OSError):
                continue
    return None


def call_targets(spec, built, image):
    """{pc of a call8/callx8: the callee's name} where the callee is known at the call: its address comes
    from a literal, or from a slot of a function table."""
    names = {address: name for name, address in built.stubs.items()}
    tables = {built.data[symbol]: row["prefix"] for symbol, row in spec.tables.items() if symbol in built.data}
    body = image.body()
    joins = {one.ops[-1] for one in body if one.name and (one.name in insn.BRANCHES or one.name in insn.LOOPS or one.name == "j")}
    held, out = {}, {}
    for one in body:
        if one.name is None or one.pc in joins:
            held = {}
        if one.name is None:
            continue
        if one.name in insn.CALLS:
            tag = held.get(one.ops[0]) if one.name == "callx8" else None
            if tag and tag[0] == "fn":
                out[one.pc] = tag[1]
            held = {register: tag for register, tag in held.items() if register < 8} if one.name in equiv.CALL8 else {}
            continue
        _, writes = insn.roles(one.name, one.ops)
        new = None
        if one.name == "l32r":
            value = int.from_bytes(image.text[one.ops[1] - image.text_base:one.ops[1] - image.text_base + 4], "little")
            new = ("fn", names[value]) if value in names else ("var", tables[value]) if value in tables else None
        elif one.name in ("l32i", "l32i.n"):
            base = held.get(one.ops[1])
            if base and base[0] == "var" and one.ops[2] == 0:
                new = ("table", base[1])
            elif base and base[0] == "table":
                new = ("fn", f"{base[1]}_{one.ops[2]:#x}")
        elif one.name == "mov.n":
            new = held.get(one.ops[1])
        for register in writes:
            held.pop(register, None)
        if new and writes:
            held[next(iter(writes))] = new
    return out


def outgoing_bytes(spec, built, image):
    """The size of the body's outgoing-argument area (rule R5): 4 bytes per argument word past the sixth that
    any callee of the body can access, taken from each callee's own code (rom.stack_words).  None where that
    is not known for some call: the callee is not resolved where the call is made, is variadic (kind f), or
    its code does not show it.  memcpy, memmove and memset take three register arguments."""
    from . import rom
    from .machine import KIND
    targets = call_targets(spec, built, image)
    words = 0
    for one in image.body():
        if one.name in insn.CALLS:
            callee = targets.get(one.pc)
            if callee is None:
                return None
            if callee in spec.builtins:
                continue
            if "f" in KIND.findall(spec.callees.get(callee, "")):
                return None
            found = rom.stack_words(callee, spec.archive)
            if found is None:
                return None
            words = max(words, found)
    return 4 * words


def mutations(spec, image, classes=KINDS):
    """Every mutation of the gate for this body, in order of class, then address."""
    entry, body = image.entry, image.body()
    out = []
    first = insn.mutations(body)
    if "instruction" in classes:
        out += [dict(row, kind="instruction", at=row["pc"] - entry, key=row["replacement"], use=row["pc"]) for row in first]
    if "immediate" in classes:
        have = {(row["pc"], row["replacement"]) for row in first}
        out += [dict(row, kind="immediate", at=row["pc"] - entry, key=row["replacement"], use=row["pc"])
                for row in insn.neighbours(body) if (row["pc"], row["replacement"]) not in have]
    found = literals(spec, image) if {"literal", "data"} & set(classes) else []
    context = prover_context(spec, image, found if {"literal", "data"} & set(classes) else literals(spec, image))
    out = [dict(row, context=context) for row in out]
    text = {one.pc: one.text for one in body}
    if "literal" in classes:
        for row in found:
            if row["kind"] == "code":
                continue
            value, use = row["value"], row["uses"][0]
            values = [value ^ 1 << bit for bit in range(32)]
            if row["kind"] == "constant":
                values += [other for other in ((value + 1) & M32, (value - 1) & M32) if other not in values]
            what = "constant" if row["kind"] == "constant" else "data address"
            for new in values:
                raw = new.to_bytes(4, "little")
                out.append(dict(kind="literal", pc=row["address"], original=value.to_bytes(4, "little").hex(), replacement=raw.hex(),
                                was=f"{text[use].split(',')[0]}, {what} {value:#010x}", now=f"{new:#010x}", rank=3,
                                at=use - entry, key=raw.hex(), use=use, uses=list(row["uses"]), value=value, new=new, context=context))
    if "data" in classes:
        seen = set()
        for row in found:
            if "bytes" not in row or not row["loads"]:
                continue
            use = row["uses"][0]
            for index, byte in enumerate(row["bytes"]):
                address = row["base"] + row["lo"] + index
                if address in seen or row["lo"] + index in row["addresses"]:
                    continue
                seen.add(address)
                for bit in range(8):
                    new = byte ^ 1 << bit
                    out.append(dict(kind="data", pc=address, original=f"{byte:02x}", replacement=f"{new:02x}",
                                    was=f"{row['label']}+{row['lo'] + index:#x}: {byte:#04x}", now=f"{new:#04x}", rank=4,
                                    at=use - entry, key=f"{row['label']}+{row['lo'] + index:#x}:{new:02x}", use=use,
                                    context=context))
    return out


def call_domains(spec, built, image):
    """{limit key: {pc of a call: mask}} for the calls of the body whose callee is known where the call
    is made (call_targets) and has a documented result domain: the possible ones of a10 after such a call."""
    out = {}
    for pc, callee in call_targets(spec, built, image).items():
        if callee in spec.return_domains:
            key, allowed = spec.return_domains[callee]
            mask = 0
            for value in allowed:
                mask |= value & M32
            out.setdefault(key, {})[pc] = mask
    return out


# ---- What rules R6 to R9 of equiv.py need to know about the body's calls and read-only data (round 11) ----------
# None of this changes which mutants are generated: it is handed to the prover with each mutant (row["context"]).
def stand_in_build(spec, image):
    """The parts of build.build's Build that call_targets reads (stubs, data), made again from the pinned member and
    the specification the same way build.build makes them (build.classify, build._allocate), for callers that have
    only the retail image (mutations)."""
    from . import build as builder
    obj = catalog.members(spec.archive)[spec.member]
    kinds = builder.classify(obj, spec)
    functions = sorted(name for name, kind in kinds.items() if kind == "func")
    stubs = {name: builder.STUBS + builder.STUB_STEP * i for i, name in enumerate(functions)}
    data, _ = builder._allocate(spec, kinds, {s.name for s in obj.defined()})
    return types.SimpleNamespace(stubs=stubs, data=data)


def _code_reads(code, entry, targets):
    """How many argument registers (a2 first) a function's own code can read before writing them, or None where
    that is not shown: the analysis is incomplete in the strict sense of insn.args_read (an undecoded instruction,
    control that leaves the decoded code, an indirect jump without recorded targets, a window rotation), or the
    code makes a call other than call8/callx8 (call0 and call4 pass the function's own a2..a7 on)."""
    if any(one.name is None for one in code) or any(one.name in insn.CALLS and one.name not in equiv.CALL8 for one in code):
        return None
    registers, complete = insn.args_read(code, entry, targets, strict=True)
    if not complete:
        return None
    return max(registers) - 1 if registers else 0


def _rom_code_reads(name):
    from . import rom
    by_name, _ = rom.symbols()
    if name not in by_name or not 0x40000000 <= by_name[name][0] < 0x40060000:
        return None
    address, size = by_name[name]
    try:
        _, section = rom._bytes_at(address, 1)
    except KeyError:
        return None
    return _code_reads(insn.follow(section.data, section.addr, address, address + (size or 0x400)), address, None)


STB_GLOBAL = 1


def linked_body(name, archive):
    """The pinned body the firmware link runs for the symbol `name` called from `archive`, or None where that is
    not shown: the one definition of that name in all pinned archives, in `archive` itself, as a global (strong)
    symbol.  A weak definition (ESP-IDF overrides some: phy_set_pwdet_power in esp_phy/src/phy_override.c), a
    definition only in another archive, or more than one definition gives None; a ROM function of the same name is
    never taken for it."""
    try:
        found = list(catalog._index()[1].get(name, ()))
    except (ValueError, OSError):
        return None
    if len(found) != 1 or found[0]["archive"] != archive:
        return None                                     # none, several, or only in another archive
    body = found[0]
    obj = catalog.members(archive)[body["member"]]
    symbols = [symbol for symbol in obj.symbols if symbol.name == name and symbol.defined]
    if len(symbols) != 1 or symbols[0].bind != STB_GLOBAL:
        return None
    return body


@functools.lru_cache(maxsize=None)
def callee_reads(name, archive):
    """How many argument registers the callee `name` can read (rule R6, dead callee arguments), from the code that
    runs when it is called: the pinned body the link uses (linked_body: strong, unique, in the caller's archive);
    for a g_phyFuns slot the larger of its ROM function (the table's reset contents) and its libphy override
    (itself a linked_body), and only where nothing else can put a function in the slot (rom.slot_writers, as for
    its result domain).  memcpy, memmove and memset read three.  None (every argument register may be read): a
    printf-style callee, a slot of any other function table, a weak, ambiguous or foreign definition, a name with
    no pinned body (no ROM function is taken by name), or code that does not show it."""
    from . import rom
    if name in rom.PRINTF:
        return None
    if name in ("memcpy", "memmove", "memset"):
        return 3
    if "_slot_0x" in name:
        if not name.startswith("phyfun_slot_0x"):
            return None                                # another function table: what is installed there is not known
        offset = int(name.rsplit("_", 1)[1], 16)
        rom_name = {o: n for o, n, _ in rom.phyfuns()}.get(offset)
        if rom_name is None:
            return None
        writers = rom.slot_writers()
        if writers["unknown"] or any(row["function"] != rom.OVERRIDER[1] or row["value"] != rom.overrides().get(offset)
                                     for row in writers["writes"] if row["offset"] in (offset, None)):
            return None
        counts = [_rom_code_reads(rom_name)]
        if offset in rom.overrides():
            body = linked_body(rom.overrides()[offset], rom.OVERRIDER[0])
            if body is None:
                return None
            counts.append(_code_reads(catalog.instructions(body), body["offset"], catalog.branch_targets(body)))
        return None if None in counts else max(counts)
    body = linked_body(name, archive)
    if body is None:
        return None
    return _code_reads(catalog.instructions(body), body["offset"], catalog.branch_targets(body))


def resolved_calls(spec, image):
    """{pc of a call8/callx8: the callee's name} where it is known at the call: the reasoning of call_targets (a
    literal that is a stub's address; a slot of a function table, through the variable that points to the table),
    made as a forward dataflow over the body's control flow, where a register keeps what it holds only if it holds
    the same on every path (call_targets forgets everything at a branch target); and a direct call8 to a stub or
    to another function of the image."""
    stand_in = stand_in_build(spec, image)
    names = {address: name for name, address in stand_in.stubs.items()}
    tables = {stand_in.data[symbol]: row["prefix"] for symbol, row in spec.tables.items() if symbol in stand_in.data}
    by_address = dict(names)
    by_address.update({value: name for name, (value, _, kind) in image.symbols.items() if kind == objfile.STT_FUNC})
    body = image.body()
    by_pc = {one.pc: one for one in body}
    loop_back = {one.ops[-1]: one.pc + one.size for one in body if one.name in insn.LOOPS}
    indirect = [image.entry + target - spec.body["offset"] for target in catalog.branch_targets(spec.body)]
    word = lambda address: int.from_bytes(image.text[address - image.text_base:address - image.text_base + 4], "little")
    state, work, out = {image.entry: {}}, [image.entry], {}
    while work:
        pc = work.pop()
        one = by_pc.get(pc)
        if one is None or one.name is None:
            continue
        held = dict(state[pc])
        if one.name in insn.CALLS:
            tag = held.get(one.ops[0]) if one.name == "callx8" else ("fn", by_address[one.ops[0]]) if one.name == "call8" and one.ops[0] in by_address else None
            if tag and tag[0] == "fn":
                out[one.pc] = tag[1]
            held = {register: tag for register, tag in held.items() if register < 8} if one.name in equiv.CALL8 else {}
        else:
            _, writes = insn.roles(one.name, one.ops)
            new = None
            if one.name == "l32r":
                value = word(one.ops[1])
                new = ("fn", names[value]) if value in names else ("var", tables[value]) if value in tables else None
            elif one.name in ("l32i", "l32i.n"):
                base = held.get(one.ops[1])
                if base and base[0] == "var" and one.ops[2] == 0:
                    new = ("table", base[1])
                elif base and base[0] == "table":
                    new = ("fn", f"{base[1]}_{one.ops[2]:#x}")
            elif one.name == "mov.n" or (one.name == "or" and one.ops[1] == one.ops[2]):
                new = held.get(one.ops[1])
            for register in writes:
                held.pop(register, None)
            if new and writes:
                held[next(iter(writes))] = new
        for nxt in equiv.successors(one, loop_back, indirect):
            if nxt not in by_pc:
                continue
            merged = held if nxt not in state else {r: t for r, t in state[nxt].items() if held.get(r) == t}
            if nxt not in state or merged != state[nxt]:
                state[nxt] = merged
                work.append(nxt)
    return out


def prover_context(spec, image, found):
    """prover_context_of, or (where anything about the fixture cannot be read) a context under which rules R6 to R8
    give no argument and R9 resolves no call: fail closed."""
    try:
        return prover_context_of(spec, image, found)
    except Exception:                                  # noqa: BLE001 - any failure here only withholds the new rules
        return dict(reads={}, callees={}, rodata={}, limits=[None], opaque=[], objects={})


def prover_context_of(spec, image, found):
    """The facts rules R6 to R9 take with each mutant: {"reads": {pc of a call8/callx8: argument registers its
    callee can read, or None}, "callees": {pc: name} (resolved_calls), "rodata": {address: byte} of the pinned
    read-only bytes the body's literals point into (words that hold addresses left out), "opaque": [the literal
    words of the body that hold addresses (relocated): R6 and R7 treat what they load as any value], "objects": {literal
    address: (start, size) of the object its relocation names: a section, or a symbol of known size} (rule R9),
    "limits": [(entry_ones,
    call_ones)] the domain limits the preparers try (phy_prepare, augment): arguments of kind z, all of them
    together, and each documented callee result domain}.  The limits let equiv.prove_mutation keep the rules of
    round 11 away from a mutant that R1 to R5 classify under some limit, so that no classification changes."""
    callees = resolved_calls(spec, image)
    reads = {}
    for one in image.body():
        if one.name in equiv.CALL8:
            reads[one.pc] = callee_reads(callees[one.pc], spec.archive) if one.pc in callees else None
    rodata = {}
    for row in found:
        if "bytes" not in row:
            continue
        for index, byte in enumerate(row["bytes"]):
            if row["lo"] + index not in row["addresses"]:
                rodata[row["base"] + row["lo"] + index] = byte
    narrow = {2 + position: (1 << bits) - 1 for position, (kind, bits) in sorted(getattr(spec, "arg_domains", {}).items())
              if kind == "z"}
    limits = [({register: mask}, None) for register, mask in narrow.items()]
    if len(narrow) > 1:
        limits.append((dict(narrow), None))
    limits += [(None, calls) for _, calls in sorted(call_domains(spec, stand_in_build(spec, image), image).items())]
    opaque = sorted(row["address"] for row in found if row["kind"] != "constant")
    objects = {row["address"]: row["object"] for row in found if "object" in row}
    return dict(reads=reads, callees=callees, rodata=rodata, limits=limits, opaque=opaque, objects=objects)
