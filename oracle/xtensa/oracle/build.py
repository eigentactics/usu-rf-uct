# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Link the pinned retail member and the candidate C against identical stub, slot, callback, arena
and retail-data addresses, and refuse to grade an image xtemu decodes differently from objdump.

What differs from the C3 build (oracle/rv32/verify.py build()):
  * Literals.  `l32r` reaches only backwards, so each image's literal pools are placed ahead of its
    code; the retail member carries its pools inside its text sections, GCC puts the candidate's in
    .literal.* sections.  -mlongcalls makes every external call `l32r a8, literal; callx8 a8`.
  * --no-relax keeps the retail bytes at their archive offsets (the linker would otherwise turn
    l32r/callx8 pairs into direct calls); build() checks the linked body against the pinned bytes.
  * Retail archives carry no local symbols.  Static functions and data are reached through section
    symbols, so build() gives each such body and data section a global symbol in a copy of the
    member (objcopy --add-symbol changes the symbol table only) and binds the candidate's references
    to the retail image's addresses.  The member's own .data/.bss are linked into the arena, so the
    retail body's writes to its own statics are compared like any other memory.
  * .xt.prop is kept in both images: it is how objdump tells literals and padding from
    instructions, and the decode gate needs objdump to be right about that.
"""
import hashlib
import re
import subprocess

from . import catalog, engines, insn, layout, objfile
from .layout import ARENA, ARENA_BYTES, CAND_CODE, CAND_DATA, CODE, CODE_BYTES, RODATA, STUBS, STUB_STEP, SLOTS, tool

ROM_CODE = (0x40000000, 0x40060000)
LINE = re.compile(r"^\s*([0-9a-f]+):\s+([0-9a-f]+)\s+(\S+)(?:\s+(.*))?$")
DISCARD = " /DISCARD/ : { *(.xt.lit*) *(.xt.insn*) *(.xtensa.info) *(.comment) *(.debug*) *(.eh_frame*) }"
PROP = " .xt.prop 0 : { KEEP (*(.xt.prop .xt.prop.* .gnu.linkonce.prop.*)) }"


class CandidateError(Exception):
    """The candidate failed to compile (outcome 20) or link (outcome 21)."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


class DecodeGate(ValueError):
    """An image has an instruction xtemu does not decode exactly as objdump prints it."""


def run(*argv, cwd=None):
    return subprocess.run([str(a) for a in argv], capture_output=True, text=True, cwd=cwd)


def checked(*argv, cwd=None):
    done = run(*argv, cwd=cwd)
    if done.returncode:
        raise ValueError(f"{argv[0]} failed: {done.stderr.strip()[-2000:]}")
    return done.stdout


class Image:
    """One linked image: where the target is, and what to load."""

    def __init__(self, path, role, symbol):
        self.path, self.role = path, role
        blob = path.read_bytes()
        self.sha256 = hashlib.sha256(blob).hexdigest()
        self.obj = objfile.Obj(blob)
        self.symbols = {s.name: (s.value, s.size, s.type) for s in self.obj.symbols if s.defined and s.name
                        and s.type != objfile.STT_SECTION}
        self.entry, self.size, _ = self.symbols[symbol]
        self.segments = self.obj.segments()
        text = next(s for s in self.obj.sections if s.name == ".text")
        self.text_base, self.text = text.addr, text.data
        self.code = []                      # [(lo, hi)] instruction ranges, from the linked .xt.prop
        for section in self.obj.sections:
            if section.name == ".xt.prop":
                for j in range(len(section.data) // 12):
                    lo = int.from_bytes(section.data[12 * j:12 * j + 4], "little")
                    size = int.from_bytes(section.data[12 * j + 4:12 * j + 8], "little")
                    flags = int.from_bytes(section.data[12 * j + 8:12 * j + 12], "little")
                    if flags & objfile.PROP_INSN and size:
                        self.code.append((lo, lo + size))
        self.code.sort()

    def instructions(self, lo=None, hi=None):
        """Instructions of the image (of [lo, hi) if given), by a sweep of its instruction ranges."""
        out = []
        for a, b in self.code:
            a, b = max(a, lo if lo is not None else a), min(b, hi if hi is not None else b)
            if a < b:
                out.extend(insn.sweep(self.text, self.text_base, a, b))
        return out

    def body(self):
        return self.instructions(self.entry, self.entry + self.size)


class Build:
    """Everything the Machine needs that is the same for both images."""

    def __init__(self):
        self.stubs = {}          # external function -> stub address
        self.hooks = {}          # address -> name, for every recorded callee: stubs, sibling bodies, slots
        self.data = {}           # data symbol -> address (arena for externals, retail image for the member's own)
        self.tables = []         # dict(symbol, pointer (address or None), table (address), slots, base (slot stub))
        self.extra = []          # functions only the candidate references (stubs past the retail list)
        self.retail = self.candidate = None
        self.member_data = []    # [(address, bytes)] initial image of the retail member's .data
        self.pinned = {}


def member_object(directory, spec):
    """retail.o: the pinned member, extracted with `ar p` and held to the pin."""
    archive = catalog.archive_path(spec.archive)
    expected = catalog.member_bytes(spec.archive, spec.member)        # archive_blob() checks the SHA-256 pin
    done = subprocess.run([str(tool("ar")), "p", str(archive), spec.member], capture_output=True)
    if done.returncode or done.stdout != expected:
        raise ValueError(f"`ar p {archive.name} {spec.member}` does not give the pinned member")
    path = directory / "retail.pinned.o"
    path.write_bytes(done.stdout)
    return path, objfile.Obj(done.stdout)


def classify(obj, spec):
    """{undefined symbol: "func" | "data"}.  A symbol is a function if the member calls it, or a
    pinned archive defines it as one, or the ROM linker script puts it in ROM code; the target
    specification settles anything else."""
    called = {r.symbol.name for section in obj.sections if section.executable for r in obj.relocs(section)
              if r.type == objfile.R_XTENSA_ASM_EXPAND and not r.symbol.defined}
    known, rom = catalog.global_symbols(), catalog.rom_symbols()
    out, unknown = {}, []
    for name in obj.undefined():
        if name in spec.symbols:
            out[name] = spec.symbols[name]
        elif name in called:
            out[name] = "func"
        elif name in known:
            out[name] = known[name][0]
        elif name in rom:
            out[name] = "func" if ROM_CODE[0] <= rom[name] < ROM_CODE[1] else "data"
        else:
            unknown.append(name)
    if unknown:
        raise ValueError(f"{spec.member}: undefined symbols of unknown kind {unknown}; classify them in the target's `symbols`")
    return out


def _allocate(spec, kinds, defined):
    """Arena addresses for external data symbols and function tables.  A family's table is laid
    out only for members that refer to its symbol."""
    known = catalog.global_symbols()
    wanted = {symbol: table for symbol, table in spec.tables.items() if symbol in kinds or symbol in defined}
    fixed = {name: ARENA + offset for name, offset in spec.data_at.items()}
    data, cursor, taken = dict(fixed), ARENA + layout.EXTERN_DATA, []
    sizes = {}
    for name in sorted(n for n, kind in kinds.items() if kind == "data") + sorted(spec.extra_data):
        sizes[name] = max(spec.data_sizes.get(name) or (known[name][1] if name in known and known[name][0] == "data" else 0) or 0x100, 16)
    for name, address in fixed.items():
        taken.append((address, address + sizes.get(name, 0x100)))
    tables = []
    for symbol, table in wanted.items():
        if "at" in table:
            taken.append((ARENA + table["at"], ARENA + table["at"] + 4 * table["slots"]))

    def take(size):
        nonlocal cursor
        while True:
            cursor = (cursor + 15) & ~15
            clash = next((hi for lo, hi in taken if cursor < hi and cursor + size > lo), None)
            if clash is None:
                break
            cursor = clash
        address, cursor = cursor, cursor + size
        if cursor > ARENA + layout.MEMBER_DATA:
            raise ValueError("external data does not fit below the member's own data in the arena")
        return address
    for name, size in sizes.items():
        if name not in data:
            data[name] = take(size)
    base = 0
    for symbol, table in wanted.items():
        address = ARENA + table["at"] if "at" in table else take(4 * table["slots"])
        tables.append(dict(symbol=symbol, kind=table.get("kind", "pointer"), table=address, slots=table["slots"],
                           base=SLOTS + STUB_STEP * base, prefix=table.get("prefix", layout_name(symbol))))
        base += table["slots"]
    if SLOTS + STUB_STEP * base > SLOTS + layout.SLOT_BYTES:
        raise ValueError("function tables need more slot stubs than the SLOTS region holds")
    return data, tables


def layout_name(symbol):
    return catalog.c_name(symbol) + "_slot"


def _script(text, private, symbols):
    lines = ["SECTIONS {", f" . = {text:#x};", " .text : { *(.literal .literal.* .*.literal) INPUT_SECTION_FLAGS (SHF_EXECINSTR) *(*) }"]
    lines += private
    lines += [PROP, DISCARD, "}"]
    lines += [f"\"{name}\" = {address:#x};" for name, address in sorted(symbols.items())]
    return "\n".join(lines) + "\n"


def build(directory, spec, candidate=None, cflags=None):
    """Build retail.elf (and candidate.elf from the C file `candidate`) in `directory`.
    Raises CandidateError(20|21) for a candidate that does not compile or link, ValueError for
    anything wrong with the fixture or toolchain, DecodeGate if an image fails the decode gate."""
    directory.mkdir(parents=True, exist_ok=True)
    out = Build()
    pinned_path, pinned = member_object(directory, spec)
    body = spec.body
    section = pinned.section(body["section"])
    out.pinned = dict(bytes=section.data[body["offset"]:body["offset"] + body["size"]], obj=pinned)
    kinds = classify(pinned, spec)
    out.kinds = kinds
    functions = sorted(name for name, kind in kinds.items() if kind == "func")
    out.stubs = {name: STUBS + STUB_STEP * i for i, name in enumerate(functions)}
    out.data, out.tables = _allocate(spec, kinds, {s.name for s in pinned.defined()})

    # Symbols for what the stripped member only reaches through section symbols.
    have = {s.name for s in pinned.symbols if s.name and s.type != objfile.STT_SECTION}
    added, siblings = [], {}
    for other in catalog.load()["bodies"]:
        if other["archive"] == spec.archive and other["member"] == spec.member:
            name = other["names"][0]
            siblings[name] = other
            if not other["named"]:
                added.append(f"{name}={other['section']}:{other['offset']},function,global")
    out.section_aliases = {}
    undefined = set(pinned.undefined())
    for sec in pinned.sections:
        if sec.kind in ("rodata", "data", "bss") and sec.size:
            # the mechanical alias the packet declares, and the static's own name where the section
            # carries it (.bss.NAME), so C written against that name links too
            natural = re.match(r"^\.(?:bss|data|rodata)\.([A-Za-z_]\w*)$", sec.name)
            for alias in (catalog.section_alias(spec.member, sec.name), natural and natural[1]):
                if alias and alias not in have and alias not in siblings and alias not in undefined and alias not in out.section_aliases:
                    added.append(f"{alias}={sec.name}:0,object,global")
                    out.section_aliases[alias] = sec.name
    retail_o = directory / "retail.o"
    arguments = [a for item in added for a in ("--add-symbol", item)]
    checked(tool("objcopy"), *arguments, pinned_path, retail_o)

    bindings = dict(out.stubs)
    bindings.update(out.data)
    private = [f" . = {RODATA:#x};", " .rodata : { INPUT_SECTION_FLAGS (SHF_ALLOC & !SHF_WRITE & !SHF_EXECINSTR) *(*) }",
               f" . = {ARENA + layout.MEMBER_DATA:#x};", " .bss : { *(.bss .bss.* COMMON) }",
               " .data : { INPUT_SECTION_FLAGS (SHF_ALLOC & SHF_WRITE) *(*) }",
               f" ASSERT(. <= {ARENA + ARENA_BYTES:#x}, \"the member's data does not fit in the arena\")"]
    (directory / "retail.ld").write_text(_script(CODE, private, bindings))
    target = spec.name
    checked(tool("ld"), "--no-relax", "--gc-sections", "-e", target, "--require-defined", target, "-T", "retail.ld",
            "retail.o", "-o", "retail.elf", "-Map", "retail.map", cwd=directory)
    out.retail = retail = Image(directory / "retail.elf", "retail", target)
    if not CODE <= retail.entry < CODE + CODE_BYTES or retail.text_base + len(retail.text) > CODE + CODE_BYTES:
        raise ValueError("retail text does not fit its region")
    if retail.size != body["size"]:
        retail.size = body["size"]
    linked = retail.text[retail.entry - retail.text_base:retail.entry - retail.text_base + body["size"]]
    problem = pinned_difference(out.pinned["bytes"], linked, body, pinned.relocs(section), retail.entry)
    if problem:
        raise ValueError(f"{target}: the linked retail body is not the pinned bytes: {problem}")

    # Recorded callees: external stubs, the member's other bodies, table slots.
    out.hooks = {address: name for name, address in out.stubs.items()}
    out.siblings = {}
    for name, other in siblings.items():
        if name != target and name in retail.symbols and other["names"][0] == name:
            if (other["section"], other["offset"]) != (body["section"], body["offset"]):
                out.siblings[name] = retail.symbols[name][0]
                out.hooks[retail.symbols[name][0]] = name
    for table in out.tables:
        for k in range(table["slots"]):
            out.hooks[table["base"] + STUB_STEP * k] = f"{table['prefix']}_{4 * k:#x}"
        symbol = table["symbol"]
        table["pointer"] = None
        if table["kind"] == "pointer":
            table["pointer"] = out.data.get(symbol, retail.symbols.get(symbol, (None,))[0])
            if table["pointer"] is None:
                raise ValueError(f"table pointer {symbol} is neither external data nor defined in the retail image")
    for section in retail.obj.sections:      # the initial image of the member's .data (its .bss starts as arena fill)
        if section.name == ".data" and section.size:
            out.member_data.append((section.addr, bytes(section.data)))
    decode_gate(retail)

    if candidate is None:
        return out
    flags = list(cflags or layout.CFLAGS)
    done = run(tool("gcc"), *flags, "-c", candidate, "-o", directory / "candidate.o")
    if done.returncode:
        raise CandidateError(20, done.stderr.strip()[-4000:])
    cand = objfile.Obj((directory / "candidate.o").read_bytes())
    entry = catalog.c_name(target)
    retail_c = {catalog.c_name(name): value[0] for name, value in retail.symbols.items() if not name.startswith(".")}
    known, rom = catalog.global_symbols(), catalog.rom_symbols()
    cand_bind, cursor = {}, max(out.data.values(), default=ARENA + layout.EXTERN_DATA) + 0x400
    for name in cand.undefined():
        if name in bindings:
            cand_bind[name] = bindings[name]
        elif name in retail.symbols:
            cand_bind[name] = retail.symbols[name][0]
        elif name in retail_c:
            cand_bind[name] = retail_c[name]
        elif name.replace(".", "$") in retail.symbols:          # GCC's own spelling of a clone (foo.isra.0)
            cand_bind[name] = retail.symbols[name.replace(".", "$")][0]
        else:
            kind = spec.symbols.get(name) or (known[name][0] if name in known else None)
            if kind is None and name in rom:
                kind = "func" if ROM_CODE[0] <= rom[name] < ROM_CODE[1] else "data"
            if kind is None and re.match(r"^(mem(cpy|set|move|cmp)|str\w+|__\w+[sd][if]\d?|__\w+di3|__\w+si3|abort)$", name):
                kind = "func"                     # libc and libgcc helpers GCC may call on its own
            if kind == "func":
                address = STUBS + STUB_STEP * (len(functions) + len(out.extra))
                out.extra.append(name)
                cand_bind[name] = address
                out.hooks[address] = name
            elif kind == "data":
                cursor = (cursor + 15) & ~15
                cand_bind[name] = cursor
                cursor += 0x100
            # anything else stays undefined and fails the link
    private = [f" . = {CAND_DATA:#x};", " .rodata : { INPUT_SECTION_FLAGS (SHF_ALLOC & !SHF_WRITE & !SHF_EXECINSTR) *(*) }",
               " .data : { INPUT_SECTION_FLAGS (SHF_ALLOC & SHF_WRITE) *(*) *(COMMON) }",
               f" ASSERT(. <= {CAND_DATA + layout.CAND_DATA_BYTES:#x}, \"candidate data does not fit its region\")"]
    (directory / "candidate.ld").write_text(_script(CAND_CODE, private, cand_bind))
    done = run(tool("ld"), "--no-relax", "--gc-sections", "-e", entry, "--require-defined", entry, "-T", "candidate.ld",
               "candidate.o", "-o", "candidate.elf", cwd=directory)
    if done.returncode:
        raise CandidateError(21, done.stderr.strip()[-4000:])
    out.candidate = image = Image(directory / "candidate.elf", "candidate", entry)
    if image.text_base + len(image.text) > CAND_CODE + CODE_BYTES:
        raise CandidateError(21, "candidate text does not fit its region")
    decode_gate(image)
    return out


def pinned_difference(pinned, linked, body, relocs, entry):
    """None if the linked body is the pinned body.  Bytes must be identical except in instructions
    that carry a relocation (a direct call8 to a sibling, a branch or l32r the linker re-resolves):
    those must still be the same instruction with the same register and immediate operands."""
    if len(pinned) != len(linked):
        return "length differs"
    xt = engines.xtemu()
    relocated = {}
    for reloc in relocs:
        at = reloc.offset - body["offset"]
        if 0 <= at < len(pinned):
            if reloc.type == objfile.R_XTENSA_32:
                relocated.update({at + i: None for i in range(4)})
            elif reloc.type == objfile.R_XTENSA_SLOT0_OP:
                size = 2 if pinned[at] & 8 else 3
                relocated.update({at + i: at for i in range(size)})
    for index, (a, b) in enumerate(zip(pinned, linked)):
        if a != b and index not in relocated:
            return f"byte {index:#x} is {b:02x}, pinned {a:02x}"
    for at in sorted({start for start in relocated.values() if start is not None}):
        one = insn.decode_at(pinned, at, body["offset"] + at)
        two = insn.decode_at(linked, at, entry + at)
        fmt = xt.FORMAT.get(one.name, "r") if one.name else ""
        fixed = [(x, y) for kind, x, y in zip(fmt, one.ops, two.ops) if kind != "t"]
        if one.name is None or one.name != two.name or any(x != y for x, y in fixed):
            return f"relocated instruction at {at:#x} is `{two.text}`, pinned `{one.text}`"
    return None


def decode_gate(image):
    """Every instruction of the image must decode in xtemu exactly as objdump prints it, have an
    execution model, and objdump's instruction lines must be the instructions of the image's own
    instruction ranges.  Returns the number of instructions checked; raises DecodeGate otherwise."""
    xt = engines.xtemu()
    listing = checked(tool("objdump"), "-d", image.path)
    seen, bad = {}, []
    for line in listing.splitlines():
        match = LINE.match(line)
        if not match or match[3] == ".byte":
            continue
        pc, raw, name, rest = int(match[1], 16), match[2], match[3], (match[4] or "").strip()
        size = len(raw) // 2
        data = int(raw, 16).to_bytes(size, "little") + b"\0\0\0"
        got = xt.decode(data[0], data[1], data[2], pc)
        seen[pc] = name
        if got is None or got[0] != size:
            bad.append(f"{pc:#x}: objdump `{name} {rest}`, xtemu does not model {raw}")
            continue
        _, mine, ops = got
        fmt = xt.FORMAT.get(mine, "r")
        texts = [part.strip() for part in rest.split(",")] if rest else []
        try:
            want = [xt.operand_value(kind, text.split()[0]) for kind, text in zip(fmt, texts)]
        except ValueError:
            want = None
        same = mine == name and want is not None and len(texts) == len(fmt) == len(ops) and all(
            (a - b) & 0xFFFFFFFF == 0 for a, b in zip(want, ops))
        if not same:
            bad.append(f"{pc:#x}: objdump `{name} {rest}`, xtemu `{mine} {ops}`")
        elif not hasattr(xt.Xt, "x_" + mine.replace(".", "_")):
            bad.append(f"{pc:#x}: `{name}` decodes but xtemu has no execution model for it")
    mine = image.instructions()
    for instruction in mine:
        if instruction.pc not in seen:
            bad.append(f"{instruction.pc:#x}: an instruction of the image's .xt.prop ranges that objdump does not list")
    listed = {instruction.pc for instruction in mine}
    zero = {int(m[1], 16) for m in map(LINE.match, listing.splitlines()) if m and not int(m[2], 16)}   # alignment padding
    for pc in seen:
        if pc not in listed and pc not in zero:
            bad.append(f"{pc:#x}: objdump lists `{seen[pc]}` outside the image's instruction ranges")
    if bad or not mine:
        raise DecodeGate(f"{image.path.name}: decode gate: {len(bad)} problem(s); first: {'; '.join(bad[:4]) or 'no instructions'}")
    image.decoded = len(mine)
    return len(mine)
