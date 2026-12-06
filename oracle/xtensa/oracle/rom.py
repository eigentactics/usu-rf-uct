# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""The pinned ESP32-S3 mask ROM ELF as a source of callee facts: the functions libphy reaches by
name (esp32s3.rom*.ld) and through the g_phyFuns table, and which argument registers each reads.

The ROM's .data_phyrom section holds rom_phyFuns (a pointer) followed by g_phyFuns_instance: the
table's reset contents, one ROM function per 4-byte slot.  libphy overrides some slots at run time
with RAM functions of the same prototype, so the ROM function gives a slot's arity, not its body.
"""
import functools
import hashlib
import os
from pathlib import Path

from . import catalog, insn, objfile

ROM_ELF = "esp32s3_rev0_rom.elf"
PHYFUNS = "g_phyFuns_instance"


@functools.lru_cache(maxsize=None)
def elf():
    path = Path(os.environ.get("ESP_ROM_ELF_DIR") or os.path.expanduser(catalog.ROM_ELF_DIR)) / ROM_ELF
    blob = path.read_bytes()
    if hashlib.sha256(blob).hexdigest() != catalog.PINNED_ROM[ROM_ELF]:
        raise ValueError(f"{path} is not the pinned ROM ELF")
    return objfile.Obj(blob)


@functools.lru_cache(maxsize=None)
def symbols():
    """{name: (address, size)} and {address: name} of the ROM's functions and objects."""
    by_name, by_address = {}, {}
    for symbol in elf().symbols:
        if symbol.defined and symbol.name and symbol.type in (objfile.STT_FUNC, objfile.STT_OBJECT, objfile.STT_NOTYPE):
            by_name.setdefault(symbol.name, (symbol.value, symbol.size))
            by_address.setdefault(symbol.value, symbol.name)
    return by_name, by_address


def _bytes_at(address, size):
    for section in elf().sections:
        if section.addr and section.addr <= address and address + size <= section.addr + section.size and section.data:
            return section.data[address - section.addr:address - section.addr + size], section
    raise KeyError(f"no ROM bytes at {address:#x}")


@functools.lru_cache(maxsize=None)
def phyfuns():
    """[(slot offset, ROM function name, address)] for g_phyFuns_instance."""
    by_name, by_address = symbols()
    base = by_name[PHYFUNS][0]
    _, section = _bytes_at(base, 4)
    out = []
    for offset in range(0, section.addr + section.size - base, 4):
        word = int.from_bytes(section.data[base - section.addr + offset:base - section.addr + offset + 4], "little")
        if word in by_address and 0x40000000 <= word < 0x40060000:
            out.append((offset, by_address[word], word))
    return out


@functools.lru_cache(maxsize=None)
def args_read(name):
    """(argument registers the ROM function reads before writing, analysis complete), by following
    its control flow from the entry; None if the ROM has no such function."""
    by_name, _ = symbols()
    if name not in by_name:
        return None
    address, size = by_name[name]
    if not 0x40000000 <= address < 0x40060000:
        return None
    data, section = _bytes_at(address, 1)
    body = insn.follow(section.data, section.addr, address, address + (size or 0x400))
    return insn.args_read(body, address)


OVERRIDER = ("libphy.a", "phy_get_romfunc_addr")
NOTES = {}          # slot stub -> note for the packets of its callers (filled by slots())
POINTER_SLOTS = (0x1cc,)        # slots whose first argument gets a pointer kind from pointer_reads (integrator decision)


def pointer_reads(name, position=0):
    """How a ROM function uses argument `position`, if only as the base of loads at constant
    offsets: (bytes read, [(offset, width)]); None if it is written, copied, stored, compared or
    passed on (then nothing is claimed)."""
    by_name, _ = symbols()
    if name not in by_name:
        return None
    address, size = by_name[name]
    try:
        _, section = _bytes_at(address, 1)
    except KeyError:
        return None
    register, spans = 2 + position, set()
    widths = {"l8ui": 1, "l16ui": 2, "l16si": 2, "l32i": 4, "l32i.n": 4}
    for one in insn.follow(section.data, section.addr, address, address + size):
        if one.name is None:
            return None
        reads, writes = insn.roles(one.name, one.ops)
        if register in writes or (register in reads and not (one.name in widths and one.ops[1] == register and one.ops[0] != register)):
            return None
        if register in reads:
            spans.add((one.ops[2], widths[one.name]))
    return (max(offset + width for offset, width in spans), sorted(spans)) if spans else None


@functools.lru_cache(maxsize=None)
def overrides():
    """{slot offset: libphy function} that libphy installs over the ROM table at run time: the
    `l32r a8, &function; s32i a8, a10, offset` pairs of phy_get_romfunc_addr."""
    body = catalog.find(OVERRIDER[1], OVERRIDER[0])
    obj = catalog.members(OVERRIDER[0])[body["member"]]
    section = obj.section(body["section"])
    pool = {r.offset: r.symbol.name for r in obj.relocs(section) if r.type == objfile.R_XTENSA_32}
    out, held = {}, {}
    for one in catalog.instructions(body):
        if one.name == "l32r":
            held = {one.ops[0]: pool.get(one.ops[1])}
        elif one.name in ("s32i", "s32i.n") and held.get(one.ops[0]) and one.ops[1] == 10:
            out[one.ops[2]] = held[one.ops[0]]
    return out


@functools.lru_cache(maxsize=None)
def slots(prefix="phyfun_slot"):
    """({slot stub name: 'i' per argument register}, {slot stub name: why it has no kind}).
    A slot's kind is its ROM function's arity.  Where a libphy override of the slot reads other
    argument registers than the ROM function, the ROM prototype still stands (integrator decision)
    and NOTES carries the remark the callers' packets must show."""
    kinds, blocked = {}, {}
    over = overrides()
    for offset, name, _ in phyfuns():
        stub = f"{prefix}_{offset:#x}"
        found = args_read(name)
        if not found or not found[1]:
            blocked[stub] = f"the ROM function {name} could not be analysed"
            continue
        arity = max(found[0]) - 1 if found[0] else 0
        if offset in over:
            try:
                mine = catalog.args_read(catalog.find(over[offset], OVERRIDER[0]))
            except KeyError:
                mine = None
            theirs = (max(mine[0]) - 1 if mine[0] else 0) if mine and mine[1] else None
            if theirs != arity:
                # integrator decision (2026-12-04): the ROM prototype stands; the packet of every caller says so
                NOTES[stub] = (f"slot {offset:#x} ({name}): override ignores args; retail passes {arity}" if theirs == 0 else
                               f"slot {offset:#x} ({name}): the override {over[offset]} reads {theirs} argument register(s); retail passes {arity}")
        kinds[stub] = "i" * arity
        if offset in POINTER_SLOTS and arity:
            found = pointer_reads(name)
            if found:
                count, spans = found
                kinds[stub] = f"p{count}" + "i" * (arity - 1)
                NOTES[stub] = (f"slot {offset:#x} ({name}): argument 0 points to {count} bytes the callee reads: its ROM body loads "
                               + ", ".join(f"{width} byte(s) at +{at}" for at, width in spans)
                               + " through a2 and uses a2 for nothing else; the pinned callers pass a buffer they filled (rf_init, "
                                 "rom_pbus_xpd_tx_on, set_adc_rand: a stack buffer) or an entry of phy_param (txcal_debuge_mode)")
    return kinds, blocked


def slot_kinds(prefix="phyfun_slot"):
    return slots(prefix)[0]


class Mask:
    """A result domain: the values whose set bits all lie within `mask`."""

    def __init__(self, mask):
        self.mask = mask

    def __contains__(self, value):
        return not value & ~self.mask & 0xFFFFFFFF

    def __iter__(self):
        return iter((self.mask,))

    def __repr__(self):
        return f"Mask({self.mask:#x})"


def _mask_of(body, entry, literal, indirect=()):
    from . import equiv
    if equiv.unmodelled_call(body):               # call4, call12, call0: the dataflow does not model them
        return 0xFFFFFFFF
    ones = equiv.possible_ones(body, entry, literal, indirect)
    returns = [one.pc for one in body if one.name in insn.RETURNS]
    if not returns or any(pc not in ones for pc in returns) or any(one.name == "jx" for one in body if not indirect):
        return 0xFFFFFFFF
    out = 0
    for pc in returns:
        out |= ones[pc][2]
    return out


@functools.lru_cache(maxsize=None)
def result_mask(name, archive="libphy.a"):
    """The possible ones of a2 at every return of a callee's own body (0xffffffff: unknown): the
    pinned archive body if there is one, else the ROM function; a g_phyFuns slot takes the union of
    its ROM function and its libphy override."""
    if "_slot_0x" in name:
        offset = int(name.rsplit("_", 1)[1], 16)
        rom_name = {o: n for o, n, _ in phyfuns()}.get(offset)
        out = result_mask(rom_name, None) if rom_name else 0xFFFFFFFF
        if offset in overrides():
            out |= result_mask(overrides()[offset], archive)
        # The union is the slot's domain only if nothing else can put a function there: any other writer of the
        # table, or a use of the table the scan cannot follow, makes the slot's result unknown (slot_writers).
        writers = slot_writers()
        if writers["unknown"] or any(row["function"] != OVERRIDER[1] or row["value"] != overrides().get(offset)
                                     for row in writers["writes"] if row["offset"] in (offset, None)):
            return 0xFFFFFFFF
        return out
    try:
        body = catalog.find(name, archive) if archive else None
    except KeyError:
        body = None
    if body is not None:
        obj = catalog.members(body["archive"])[body["member"]]
        section = obj.section(body["section"])
        relocated = {r.offset for r in obj.relocs(section) if r.type == objfile.R_XTENSA_32}
        literal = lambda at: 0xFFFFFFFF if at in relocated else int.from_bytes(section.data[at:at + 4], "little")
        return _mask_of(catalog.instructions(body), body["offset"], literal, catalog.branch_targets(body))
    by_name, _ = symbols()
    if name not in by_name or not 0x40000000 <= by_name[name][0] < 0x40060000:
        return 0xFFFFFFFF
    address, size = by_name[name]
    _, section = _bytes_at(address, 1)
    body = insn.follow(section.data, section.addr, address, address + (size or 0x400))
    literal = lambda at: int.from_bytes(_bytes_at(at, 4)[0], "little")
    try:
        return _mask_of(body, address, literal)
    except KeyError:
        return 0xFFFFFFFF


@functools.lru_cache(maxsize=None)
def stack_words(name, archive="libphy.a", own_locals=False):
    """How many argument words past the six in registers a callee's own code can access (equiv.incoming_stack_words):
    the pinned body if there is one (the caller's archive first), else the ROM function; a g_phyFuns slot takes
    the larger of its ROM function and its libphy override, and is unknown under the same conditions as its
    result (slot_writers).  None: not known.  Rule R5 takes the caller's outgoing-argument area from this."""
    if "_slot_0x" in name:
        if not name.startswith("phyfun_slot"):
            return None                              # another table: its functions are not in the pinned code
        offset = int(name.rsplit("_", 1)[1], 16)
        rom_name = {o: n for o, n, _ in phyfuns()}.get(offset)
        parts = [stack_words(rom_name, None, own_locals) if rom_name else None]
        if offset in overrides():
            parts.append(stack_words(overrides()[offset], "libphy.a", own_locals))
        writers = slot_writers()
        if writers["unknown"] or any(row["function"] != OVERRIDER[1] or row["value"] != overrides().get(offset)
                                     for row in writers["writes"] if row["offset"] in (offset, None)):
            return None
        return None if None in parts else max(parts)
    from . import equiv
    for where in ([archive] + [other for other in catalog.PINNED_ARCHIVES if other != archive]) if archive else ():
        try:
            body = catalog.find(name, where)
        except (KeyError, ValueError, OSError):
            continue
        return equiv.incoming_stack_words(catalog.instructions(body), body["offset"], catalog.branch_targets(body), own_locals,
                                          _literal_words(body))
    by_name, _ = symbols()
    if name not in by_name or not 0x40000000 <= by_name[name][0] < 0x40060000:
        return None
    address, size = by_name[name]
    _, section = _bytes_at(address, 1)
    body = insn.follow(section.data, section.addr, address, address + (size or 0x400))
    return equiv.incoming_stack_words(body, address, (), own_locals, _rom_literal)


def _literal_words(body):
    """The literal words of a pinned body for the interval dataflow (round 9): None for a relocated word, whose
    value the code does not fix, or one outside the section."""
    obj = catalog.members(body["archive"])[body["member"]]
    section = obj.section(body["section"])
    relocated = {r.offset for r in obj.relocs(section)}              # any relocation: the linker may change the word

    def literal(at):
        word = section.data[at:at + 4]
        return None if at in relocated or at < 0 or len(word) != 4 else int.from_bytes(word, "little")
    return literal


def _rom_literal(at):
    """A ROM literal word, None where the ROM image does not hold it."""
    try:
        word = _bytes_at(at, 4)[0]
    except (KeyError, ValueError, IndexError):
        return None
    return int.from_bytes(word, "little") if len(word) == 4 else None


TABLE_NAMES = ("g_phyFuns", "rom_phyFuns")       # variables that hold the pointer to the table
GETTER = "phy_get_romfuncs"                        # the ROM function that returns the table


@functools.lru_cache(maxsize=None)
def _arity(name):
    """How many argument registers a callee reads, from its own code (a pinned body, else the ROM function);
    None if that is not known."""
    for archive in catalog.PINNED_ARCHIVES:
        try:
            body = catalog.find(name, archive)
        except (KeyError, ValueError, OSError):
            continue
        reads, complete = catalog.args_read(body)
        return (max(reads) - 1 if reads else 0) if complete else None
    found = args_read(name)
    if not found or not found[1]:
        return None
    return max(found[0]) - 1 if found[0] else 0


def _table_uses(code, literal_name, call_name, getters, indirect=()):
    """How one function uses the g_phyFuns table, by a forward dataflow of which registers and which of its own
    stack slots may hold the address of a table variable ("var") or the table pointer ("table"), joined by
    union: (stores into the table [(offset or None, name of the function stored or None)], other uses the scan
    cannot follow [text], whether the function may return the table pointer)."""
    from . import equiv
    by_pc = {one.pc: one for one in code}
    if not code:
        return [], [], False
    loop_back = {one.ops[-1]: one.pc + one.size for one in code if one.name in insn.LOOPS}
    over = overrides()
    slot_names = {offset: name for offset, name, _ in phyfuns()}
    start = code[0].pc
    nothing = frozenset()
    # state: (tags of a0..a15, what function address each register holds, {stack offset: tags})
    state, work = {start: (tuple(nothing for _ in range(16)), tuple(None for _ in range(16)), frozenset())}, [start]
    writes, unknown, returns = {}, {}, False

    while work:
        pc = work.pop()
        one = by_pc.get(pc)
        tags, names, frame = state[pc]
        if one is None or one.name is None:
            if any(tags) or frame:
                unknown[pc] = f"an instruction that is not decoded at {pc:#x} while the table is held"
            continue
        tags, names, frame = list(tags), list(names), dict(frame)
        name, ops = one.name, one.ops
        reads, written = insn.roles(name, ops)
        if name in insn.RETURNS:
            returns = returns or "table" in tags[2]
            continue
        if name in insn.CALLS:
            if name not in equiv.CALL8:
                if any(tags) or frame:
                    unknown[pc] = f"{name} at {pc:#x} while the table is held"
                tags, names = [nothing] * 16, [None] * 16
            else:
                callee = names[ops[0]] if name == "callx8" else call_name(one)
                if isinstance(callee, tuple):          # a slot of the table: its ROM function, and its override if any
                    arities = [_arity(n) for n in (slot_names.get(callee[1]), over.get(callee[1])) if n]
                    arity = None if not arities or None in arities else max(arities)
                    shown = f"slot {callee[1]:#x}"
                else:
                    arity, shown = (_arity(callee) if callee else None), callee or "an unresolved callee"
                for register in range(10, 16):
                    if tags[register] and (arity is None or register - 10 < arity):
                        unknown[pc] = (f"the table (or the variable that points to it) is passed to {shown} in "
                                       f"a{register} at {pc:#x}")
                for register in range(8, 16):
                    tags[register], names[register] = nothing, None
                if callee in getters:
                    tags[10] = frozenset(("table",))
        elif name in ("s32i", "s32i.n", "s16i", "s8i"):
            value, base, offset = ops[0], ops[1], ops[2]
            if "table" in tags[base]:
                writes[pc] = (None if "moved" in tags[base] else offset, names[value] if isinstance(names[value], str) else None)
            if base == 1 and name in ("s32i", "s32i.n"):
                frame[offset] = tags[value]            # a spill to the function's own frame: followed
            elif "table" in tags[value] and not ("var" in tags[base] and offset == 0):
                unknown[pc] = f"the table pointer is stored to memory at {pc:#x}"
            elif "var" in tags[value]:
                unknown[pc] = f"the address of the variable that points to the table is stored to memory at {pc:#x}"
            if "var" in tags[base] and not (offset == 0 and "table" in tags[value]):
                unknown[pc] = f"the variable that points to the table is written with something else at {pc:#x}"
        else:
            new, held = nothing, None
            if name == "l32r":
                symbol = literal_name(one)
                if symbol in TABLE_NAMES:
                    new = frozenset(("var",))
                elif symbol == PHYFUNS:
                    new = frozenset(("table",))
                else:
                    held = symbol
            elif name in ("l32i", "l32i.n"):
                if ops[1] == 1:
                    new = frame.get(ops[2], nothing)
                elif "var" in tags[ops[1]] and ops[2] == 0:
                    new = frozenset(("table",))
                elif "var" in tags[ops[1]]:
                    unknown[pc] = f"a load beside the table variable at {pc:#x}"
                elif "table" in tags[ops[1]] and "moved" not in tags[ops[1]]:
                    held = ("slot", ops[2])
            elif name == "mov.n" or (name == "or" and ops[1] == ops[2]):
                new, held = tags[ops[1]], names[ops[1]]
            elif any(tags[register] for register in reads):
                if name in ("add", "add.n", "addi", "addi.n", "addmi", "sub", "addx2", "addx4", "addx8"):
                    new = frozenset().union(*(tags[register] for register in reads))
                    if "table" in new:
                        new = frozenset(("table", "moved"))      # a pointer into the table: the offset is not known
                    elif "var" in new:
                        unknown[pc] = f"`{one.text}` at {pc:#x} computes with the address of the table variable"
                elif name not in equiv.LOADS and name not in insn.BRANCHES:
                    unknown[pc] = f"`{one.text}` at {pc:#x} computes with the table pointer"
            for register in written:
                tags[register], names[register] = new, held
        after = (tuple(tags), tuple(names), frozenset((offset, value) for offset, value in frame.items() if value))
        for nxt in equiv.successors(one, loop_back, indirect):
            if nxt not in by_pc:
                continue
            if nxt not in state:
                state[nxt] = after
                work.append(nxt)
                continue
            old_tags, old_names, old_frame = state[nxt]
            slots_now = dict(old_frame)
            for offset, value in after[2]:
                slots_now[offset] = slots_now.get(offset, nothing) | value
            merged = (tuple(x | y for x, y in zip(old_tags, after[0])),
                      tuple(x if x == y else None for x, y in zip(old_names, after[1])),
                      frozenset(slots_now.items()))
            if merged != state[nxt]:
                state[nxt] = merged
                work.append(nxt)
    return sorted(writes.values(), key=str), [unknown[pc] for pc in sorted(unknown)], returns


@functools.lru_cache(maxsize=None)
def slot_writers():
    """Everything in the pinned archives and the ROM that can change the g_phyFuns table:
    dict(writes=[dict(where, function, offset, value)], unknown=[text], scanned=(archive bodies, ROM functions),
    getters=[functions that return the table]).  `offset` None is a store through a moved pointer.  `unknown`
    lists uses the scan cannot follow (the table passed to a callee or stored to memory, a jump table, a call
    that is not call8): any entry there means no slot's writers are known."""
    by_name, by_address = symbols()
    getters, rows, unknown = {GETTER}, [], []
    counts = [0, 0]
    for _ in range(3):                                # until the set of functions returning the table is stable
        rows, unknown, found = [], [], set(getters)
        counts = [0, 0]
        for archive in catalog.PINNED_ARCHIVES:
            try:
                table = catalog.members(archive)
            except (OSError, ValueError):
                unknown.append(f"{archive} could not be read")
                continue
            for body in catalog.load()["bodies"]:
                if body["archive"] != archive:
                    continue
                counts[0] += 1
                obj = table[body["member"]]
                section = obj.section(body["section"])
                relocs = obj.relocs(section)
                pool = {r.offset: r.symbol.name for r in relocs if r.type == objfile.R_XTENSA_32}
                direct = {r.offset: r.symbol.name for r in relocs if r.type == objfile.R_XTENSA_SLOT0_OP}
                code = catalog.instructions(body)
                if not any(name in TABLE_NAMES or name == PHYFUNS or name in getters for name in list(pool.values()) + list(direct.values())):
                    continue                           # the function names none of them: it has no way to the table
                targets = catalog.branch_targets(body)          # a jump table: every recorded target is a successor
                if any(one.name == "jx" for one in code) and not targets:
                    unknown.append(f"{archive}:{body['names'][0]} names the table and has an indirect jump with no recorded targets")
                    continue
                writes, other, returns = _table_uses(code, lambda one: pool.get(one.ops[1]), lambda one: direct.get(one.pc), getters,
                                                     targets)
                rows += [dict(where=archive, function=body["names"][0], offset=offset, value=value) for offset, value in writes]
                unknown += [f"{archive}:{body['names'][0]}: {text}" for text in other]
                if returns:
                    found.add(body["names"][0])
        for name, (address, size) in sorted(by_name.items()):
            if not 0x40000000 <= address < 0x40060000 or not size:
                continue
            try:
                _, section = _bytes_at(address, 1)
            except KeyError:
                continue
            counts[1] += 1
            code = insn.follow(section.data, section.addr, address, address + size)

            def literal_name(one):
                try:
                    return by_address.get(int.from_bytes(_bytes_at(one.ops[1], 4)[0], "little"))
                except KeyError:
                    return None
            if not any(one.name == "l32r" and (literal_name(one) in TABLE_NAMES or literal_name(one) == PHYFUNS) for one in code) \
                    and not any(one.name == "call8" and by_address.get(one.ops[0]) in getters for one in code) \
                    and not any(one.name == "l32r" and literal_name(one) in getters for one in code):
                continue
            if any(one.name == "jx" for one in code):
                unknown.append(f"ROM:{name} names the table and has an indirect jump")
                continue
            writes, other, returns = _table_uses(code, literal_name, lambda one: by_address.get(one.ops[0]), getters)
            rows += [dict(where="ROM", function=name, offset=offset, value=value) for offset, value in writes]
            unknown += [f"ROM:{name}: {text}" for text in other]
            if returns:
                found.add(name)
        if found == getters:
            break
        getters = found
    return dict(writes=rows, unknown=unknown, scanned=tuple(counts), getters=sorted(getters))


PRINTF = {"phy_printf": "f", "ets_printf": "f", "rtc_printf": "f", "esp_rom_printf": "f"}


@functools.lru_cache(maxsize=None)
def stack_words_loaded(name, archive="libphy.a"):
    """How many incoming stack words a pinned callee LOADS at a constant offset above its own frame (equiv.frame),
    whether or not its frame address escapes: a lower bound of what it reads, for the fixtures' comparison only
    (never for rule R5, which needs the whole area: stack_words).  0 where it is not a pinned body of `archive`
    or does not start with entry."""
    from . import equiv
    try:
        body = catalog.find(name, archive)
    except (KeyError, ValueError, OSError):
        return 0
    facts = equiv.frame(catalog.instructions(body), body["offset"], catalog.branch_targets(body))
    size, words = facts["size"], 0
    if size is None:
        return 0
    for offsets, width in facts["loads"].values():
        if offsets != equiv.ANY:
            for offset in offsets:
                if offset + width > size:
                    words = max(words, (offset + width - size + 3) // 4)
    return words


def with_loaded_stack_words(kinds, name, archive="libphy.a"):
    """The callee's kinds with one integer kind per stack word it LOADS at a constant offset, where its frame address
    escapes and with_stack_words therefore adds none (stack_words None): gen_rx_gain_table, wr_rx_gain_mem,
    set_rx_gain_cal_dc.  phy_prepare puts these in the fixture of a body that calls one (s3-phy-cases, 2026-12-05);
    the family's own kinds stay as they are, so no other fixture changes.  `kinds` unchanged where nothing applies."""
    if "_slot_0x" in name or stack_words(name, archive, True) is not None:
        return kinds
    words = stack_words_loaded(name, archive)
    if not words:
        return kinds
    from .machine import KIND
    tokens = KIND.findall(kinds)
    if len(tokens) > 6:
        return kinds
    return "".join(tokens + ["x"] * (6 - len(tokens)) + ["i"] * words)


def with_stack_words(kinds, name, archive="libphy.a"):
    """The callee's kinds with one integer kind per argument word it takes on the stack (round 8: the fixtures
    compare the outgoing stack words of a call where the callee's own code shows how many it reads; where it does
    not, nothing is added, and a body whose stack-argument stores no case can tell apart stays held).  The six
    register positions are padded with `x` (not compared) so that position 6 is the first stack word."""
    words = stack_words(name, archive, True)
    if not words:
        return kinds
    from .machine import KIND
    tokens = KIND.findall(kinds)
    return "".join(tokens + ["x"] * (6 - len(tokens)) + ["i"] * words)


# Callees that an ESP-IDF v6.1.1 application links from ESP-IDF's own C, not from the pinned archive: libphy.a's weak
# definitions that components/esp_phy/src/phy_override.c replaces, and phy_enter/exit_critical (esp_phy/src/phy_init.c),
# which no linked archive defines.  Their kinds follow those C declarations, never a pinned body: the body a weak
# definition or an unrelated archive holds is not the code real callers reach (s3-lane finding, 2026-12-06: before
# this, phy_exit_critical took librftest.a's 5-byte stub's kinds and its `level` argument was never compared).
IDF_OVERRIDES = {
    "phy_enter_critical": "",                  # uint32_t phy_enter_critical(void)
    "phy_exit_critical": "i",                  # void phy_exit_critical(uint32_t level)
    "phy_i2c_enter_critical": "",              # void phy_i2c_enter_critical(void)
    "phy_i2c_exit_critical": "",               # void phy_i2c_exit_critical(void)
    "phy_get_tsens_value": "",                 # int16_t phy_get_tsens_value(void)
    "phy_set_pwdet_power": "i",                # void phy_set_pwdet_power(bool en)
    "phy_set_tsens_power": "i",                # void phy_set_tsens_power(bool en)
    "esp_phy_efuse_get_chip_ver_pkg": "",      # uint32_t esp_phy_efuse_get_chip_ver_pkg(void)
    "esp_phy_efuse_get_mac": "p6",             # void esp_phy_efuse_get_mac(uint8_t *mac): the 6 bytes behind mac
}
# Other pinned archives whose definitions the application links for a callee its own archive does not define.
# librftest.a and libbttestmode.a are RF-test builds only: never a source of kinds.
LINKED_WITH = ("libbtbb.a",)


@functools.lru_cache(maxsize=None)
def callee_kinds(archive):
    """Integer argument kinds for everything a body of `archive` can reach, from the callee's own
    code: a pinned archive body, a ROM function, or the ROM function behind a g_phyFuns slot.
    printf-style callees get the format kind."""
    out = dict(slot_kinds())
    names = set()
    for obj in catalog.members(archive).values():
        names.update(obj.undefined())
    for body in catalog.load()["bodies"]:
        if body["archive"] == archive:
            names.update(body["names"])
    for name in sorted(names):
        if name in IDF_OVERRIDES:
            continue
        found = None
        for where in (archive, *LINKED_WITH):
            try:
                found = catalog.args_read(catalog.find(name, where))
                break
            except KeyError:
                continue
        else:
            found = args_read(name)              # the mask ROM, or None: no kinds, and the callee fails closed
        if found and found[1]:
            out[name] = "i" * (max(found[0]) - 1 if found[0] else 0)
    out = {name: with_stack_words(kinds, name, archive) for name, kinds in out.items()}
    out.update({name: kinds for name, kinds in IDF_OVERRIDES.items() if name in names})
    out.update(PRINTF)
    return out


@functools.lru_cache(maxsize=None)
def kinds_and_domains(archive="libphy.a"):
    """Family facts for phy_auto: callee kinds, blocked slots, result domains and their limit texts."""
    kinds = dict(callee_kinds(archive))
    _, blocked = slots()
    for stub in blocked:
        kinds.pop(stub, None)
    domains, limits = {}, {}
    for callee in kinds:
        mask = result_mask(callee, archive)
        if mask != 0xFFFFFFFF:
            domains[callee] = ("result:" + callee, Mask(mask))
            limits["result:" + callee] = (f"{callee} returns only values within {mask:#x}: the possible ones of a2 at every return of its "
                                          f"own pinned or ROM body (rom.result_mask).")
    return kinds, blocked, domains, limits
