# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""The engine-neutral Machine: one linked image, one engine, run(case, index) -> observation.

It is the production form of ../oracle-proto/oracle_demo.py's Machine and touches the engine only
through engines.INTERFACE, so the same code drives xtemu and the Unicorn adapter.

The windowed ABI as the Machine applies it (RV32 has none of this):
  * The body is entered as if by `call8`/`callx8`: arguments in the caller's a10..a15 (the callee's
    a2..a7 after its `entry`), further arguments on the caller's stack, the return address in the
    caller's a8 with the call size 2 in bits 31:30, PS.CALLINC = 2.  The result comes back in the
    caller's a10 (a11 for the high word of a 64-bit result).
  * There are no callee-saved registers to compare.  Instead the caller's window must come back:
    WindowBase and WindowStart as at entry and the caller's a0..a7 intact (in the deep and forced
    passes, a0..a7 of every older frame).  A body that returns with `ret`, or damages a save area,
    fails here.
  * Every external callee, sibling body and table slot is a code hook at the callee's address,
    reached before its `entry`.  The hook records the call, sets the result in a10, poisons the
    other caller-saved registers (a8, a9, a11..a15) and returns to the address in a8.

Window passes (machine.mode):
  clean   the caller is the only live frame.
  deep    CHAIN older call8 frames are live, so the body's own register use overflows into them
          through the same stores _WindowOverflow8 makes.
  forced  the deep chain, and at every callee every frame older than the current one is written to
          its save area and its registers are poisoned, which is what a context switch does; with
          machine.preempt = k the same happens before the k-th instruction the image executes, as
          an interrupt would.  A body that keeps data in the 16 bytes below its stack pointer, or
          writes into a caller's save area, fails this pass.
"""
import hashlib
import json
import re
import struct

from . import layout, models
from .layout import (ARENA, ARENA_BYTES, CALLBACKS, CAND_CODE, CAND_DATA, CHAIN, CODE, FRAME, M32, MMIO_BYTES, MMIO_HI,
                     MMIO_LO, RODATA, SLOTS, SP0, SPD, STACK_HI, STACK_LO, STOP, STUBS)

CALLBACK_COUNT = 64
CASE_KEYS = {"args", "stack", "memory", "returns", "calls", "reads", "seed", "mmio", "note", "beyond_domain"}
# One argument kind: i integer, s C string, f printf format, x not compared, sp a pointer into the stack (the pointer
# alone), pN a pointer to N bytes.  `sp` is matched before `s` (issue 1, s3-oracle-fix: with `s` first, every `sp` was
# read as `s` and its pointee dumped as a NUL-terminated string, through the caller's spill slots and frame), and not
# where digits follow, so "sp4" stays `s` then `p4`.
KIND = re.compile(r"sp(?!\d)|p\d+|i|s|f|x")
_FILLS = {}


def arena_fill(seed):
    """The pseudo-random arena a case starts from (the oracle_demo sequence), cached per seed."""
    if seed not in _FILLS:
        state, words = (seed * 0x9E3779B1 + 0x7F4A7C15) & M32, []
        for _ in range(ARENA_BYTES // 4):
            state = (state * 1664525 + 1013904223) & M32
            words.append(state)
        _FILLS[seed] = struct.pack(f"<{len(words)}I", *words)
    return _FILLS[seed]


def fault_class(text):
    """The engine-independent part of a fault message: its kind, without addresses."""
    text = re.sub(r"0x[0-9a-fA-F]+|-?\b\d+\b", "#", text)
    return re.split(r" at |:| \(", text, maxsplit=1)[0].strip()


def digest(observation):
    """A digest of one observation that two engines must agree on."""
    if "fault" in observation:
        observation = {"fault": fault_class(observation["fault"])}
    return hashlib.sha256(json.dumps(observation, sort_keys=True, default=list).encode()).hexdigest()


class Machine:
    def __init__(self, build, role, engine, spec, track=False):
        self.build, self.role, self.engine, self.spec = build, role, engine, spec
        self.image = image = build.retail if role == "retail" else build.candidate
        self.xt = xt = engine.create()
        self.faults = engine.faults          # the exception class the engine raises for a CPU fault
        for base, size in ((RODATA, layout.RODATA_BYTES + layout.CAND_DATA_BYTES), (ARENA, ARENA_BYTES),
                           (STACK_LO, STACK_HI - STACK_LO), (CODE, 2 * layout.CODE_BYTES), (STUBS, layout.STUB_BYTES),
                           (SLOTS, layout.SLOT_BYTES), (CALLBACKS, layout.CALLBACK_BYTES), (MMIO_LO, MMIO_BYTES)):
            xt.mem_map(base, size)
        # The retail image's read-only data is at the same addresses in both machines; text is each
        # image's own.  The member's .data/.bss live in the arena and are written by run().
        self.private = []                    # [(address, bytes)] to restore after a stray store
        for vaddr, blob, memsz, flags in build.retail.segments:
            if RODATA <= vaddr < RODATA + layout.RODATA_BYTES:
                xt.mem_write(vaddr, blob)
                self.private.append((vaddr, bytes(blob) + bytes(memsz - len(blob))))
            elif role == "retail" and CODE <= vaddr < CODE + layout.CODE_BYTES:
                xt.mem_write(vaddr, blob)
        if role == "candidate":
            for vaddr, blob, memsz, flags in image.segments:
                if CAND_CODE <= vaddr < CAND_CODE + layout.CODE_BYTES:
                    xt.mem_write(vaddr, blob)
                elif CAND_DATA <= vaddr < CAND_DATA + layout.CAND_DATA_BYTES:
                    xt.mem_write(vaddr, blob)
                    self.private.append((vaddr, bytes(blob) + bytes(memsz - len(blob))))
                else:
                    raise ValueError(f"candidate segment at {vaddr:#x} is outside the candidate's regions")
        self.entry, self.size = image.entry, image.size
        self.text_lo, self.text_hi = image.text_base, image.text_base + len(image.text) - 1
        self.names = dict(build.hooks)
        for i in range(CALLBACK_COUNT):
            self.names[CALLBACKS + 16 * i] = f"cb_{i}"
        self.address_of = {name: address for address, name in self.names.items()}
        for address, name in self.names.items():
            xt.hook_code(address, lambda x, pc, name=name: self.stub(name, pc))
        xt.hook_mem(MMIO_LO, MMIO_HI, read=self.mmio_load, write=self.mmio_store)
        xt.hook_mem(RODATA, RODATA + layout.RODATA_BYTES + layout.CAND_DATA_BYTES - 1, write=self.private_store)
        xt.hook_mem(STACK_LO, STACK_HI - 1, write=self.stack_store)
        # the body's own accesses to non-frame RAM (the arena: phy_param, coex_schm_env, g_phyFuns, caller buffers):
        # their widths are observed as MMIO's are (round 12): a split access is another access, which can tear
        xt.hook_mem(ARENA, ARENA + ARENA_BYTES - 1, read=self.ram_load, write=self.ram_store)
        xt.hook_code(self.text_lo, self.on_text, end=self.text_hi)
        self.sites, self.edges, self.jumps = {}, {}, {}
        if track:
            from . import insn
            body = image.body()
            self.sites = insn.sites(body)
            self.edges = {pc: set() for pc in self.sites}
            self.jumps = {i.pc: set() for i in body if i.name == "jx"}
        self.mode, self.preempt, self.mutation, self.bound = "clean", None, None, layout.INSN_BOUND
        self.rodata_reads, self.rodata_all = None, False      # watch_rodata(): the read-only bytes a run loads
        self.expect = None       # an observation: the run ends at the first call, register store or load that departs from it
        self.windows = {mode: [0, 0, 0] for mode in layout.MODES}       # overflows, underflows, forced spills
        self.lint, self.undeclared = set(), set()
        self.visited = None                  # a set to collect executed addresses (case_search.py)
        self.sizing = None                   # {(callee, position): [bytes written behind a stack pointer]} (phy_prepare.py)
        self.written = set()                 # stack bytes the run has stored to
        self.arena_at_calls = None           # a list: the arena at each call is kept there (failure diagnostics)
        self.stack_fill = None               # the byte the stack holds at entry (None: the case index's low byte)
        self.layout_check = False            # run() faults on a layout-dependent case (layout_dependence; phy_prepare.py)
        self._checking = False
        self.pending = self.pending_jump = None
        self.steps = self.forced = 0
        self._dirty = False

    # ---- fixture addressing ---------------------------------------------------------------
    def resolve(self, key):
        """An arena offset, an absolute address, or "symbol" / "symbol+0x10" -> an address."""
        if isinstance(key, int):
            return ARENA + key if key < ARENA_BYTES else key
        name, _, offset = key.partition("+")
        offset = int(offset, 0) if offset else 0
        build = self.build
        for table in (build.data, build.stubs, build.siblings, self.address_of):
            if name in table:
                return table[name] + offset
        if name in build.retail.symbols:
            return build.retail.symbols[name][0] + offset
        raise ValueError(f"case refers to {name!r}, which is neither fixture data nor a retail symbol")

    def value(self, item):
        """An integer, ("ptr", key) or ("fn", callee name) -> a 32-bit value."""
        if isinstance(item, tuple):
            kind, key = item
            if kind == "ptr":
                return self.resolve(key)
            if kind == "fn":
                return self.address_of[key]
            raise ValueError(f"unknown value {item!r}")
        return item & M32

    def blob(self, item):
        if isinstance(item, (bytes, bytearray)):
            return bytes(item)
        if isinstance(item, (list, tuple)) and item and not isinstance(item[0], str):
            return b"".join(self.blob(part) for part in item)
        return self.value(item).to_bytes(4, "little")

    def region(self, address):
        if ARENA <= address < ARENA + ARENA_BYTES:
            return "arena"
        if STACK_LO <= address < STACK_HI:
            return "stack"
        if RODATA <= address < ARENA:
            return "image"
        if CODE <= address < STUBS and address not in self.names:
            return "image"
        return None

    # ---- hooks ----------------------------------------------------------------------------
    def on_text(self, xt, pc):
        if self.pending is not None:
            self.edges[self.pending].add(pc)
        self.pending = pc if pc in self.edges else None
        if self.pending_jump is not None:
            self.jumps[self.pending_jump].add(pc)
        self.pending_jump = pc if pc in self.jumps else None
        if self.visited is not None:
            self.visited.add(pc)
        if self.steps == self.preempt:
            self.force_spill()
        self.steps += 1

    def force_spill(self):
        """Write every live frame older than the current one to its save area, oldest first, as
        _WindowOverflow4/8/12 would, and poison its registers."""
        xt = self.xt
        ar = xt.ar
        while True:
            wb, ws = xt.wb, xt.ws
            older = ((ws | ws << 16) >> wb) & 0xFFFE
            if not older:
                return
            window = (wb + (older & -older).bit_length() - 1) & 15
            size = next(k for k in (1, 2, 3) if ws >> ((window + k) & 15) & 1)
            frame = [ar[(4 * window + n) & 63] for n in range(4 * size + 2)]
            callee_sp = frame[4 * size + 1]
            for i in range(4):
                xt.store((callee_sp - 16 + 4 * i) & M32, 4, frame[i], hooked=False)
            if size > 1:
                outer_sp = xt.load((frame[1] - 12) & M32, 4, hooked=False)
                for i in range(4, 4 * size):
                    xt.store((outer_sp - 16 * size + 4 * (i - 4)) & M32, 4, frame[i], hooked=False)
            for n in range(4 * size):
                ar[(4 * window + n) & 63] = (0xF00D0000 + 0x100 * window + n) & M32
            xt.ws = ws & ~(1 << window)
            self.forced += 1

    def _fill(self, window, size, callee_sp):
        """What _WindowUnderflow4/8/12 load for the frame that starts at `window`."""
        xt = self.xt
        for i in range(4):
            xt.ar[(4 * window + i) & 63] = xt.load((callee_sp - 16 + 4 * i) & M32, 4, hooked=False)
        if size > 1:
            outer_sp = xt.load((xt.ar[(4 * window + 1) & 63] - 12) & M32, 4, hooked=False)
            for i in range(4, 4 * size):
                xt.ar[(4 * window + i) & 63] = xt.load((outer_sp - 16 * size + 4 * (i - 4)) & M32, 4, hooked=False)
        xt.ws = xt.ws | 1 << window

    def departs(self, key, mine):
        """A mutant run is over once an event differs from the retail observation it is compared with: the whole
        observations then differ whatever follows.  (Sweeps of long bodies: most mutants depart early.)"""
        theirs = self.expect[key]
        if len(mine) > len(theirs) or mine[-1] != theirs[len(mine) - 1]:
            raise self.faults(f"departs from the expected observation at {key}[{len(mine) - 1}]")

    def note_read(self, address, size):
        """The harness reads memory on the body's behalf (a string or buffer argument, a string result):
        for a data mutant that is a load of those bytes like the body's own."""
        if self.rodata_reads is not None and address < RODATA + layout.RODATA_BYTES and address + size > RODATA:
            self.rodata_reads.update(range(address, address + size))

    def cstring(self, address, limit=256):
        out = bytearray()
        while len(out) < limit:
            byte = self.xt.load((address + len(out)) & M32, 1, hooked=False)
            if not byte:
                break
            out.append(byte)
        self.note_read(address, len(out) + 1)
        return out.decode(errors="replace")

    def render(self, name, position, kind, value, args):
        """One argument as it is compared."""
        if kind == "s":
            return ("str", self.cstring(value))
        if kind == "sp":
            return "SP" if STACK_LO <= value < STACK_HI else value
        if kind[0] == "p":
            region, size = self.region(value), int(kind[1:])
            where = {"stack": "SP", "image": "IMG"}.get(region) or (f"arena+{value - ARENA:#x}" if region == "arena" else hex(value))
            if region is None or self.region(value + size - 1) != region:
                return (where, None)                   # not fixture memory: the pointer itself is the observation
            self.note_read(value, size)
            return (where, self.xt.mem_read(value, size).hex())
        region = self.region(value)
        if region == "stack" and self.sizing is not None:
            # sizing probe: how many bytes behind this pointer has the body written before the call?
            count = 0
            while count < 256 and value + count in self.written:
                count += 1
            self.sizing.setdefault((name, position), []).append(count)
            return "SP"
        if region in ("stack", "image") and self.role == "retail":
            # the raw value differs between the images for reasons that are not behaviour; the
            # fixture must say how to compare it (s, pN or sp) rather than have it ignored
            self.lint.add(f"{name} argument {position} is a pointer into the {region} ({value:#x}) but its kind is 'i'")
        return value

    def stack_argument(self, index):
        """The index-th argument word the caller put on its stack for the call being made (the seventh argument
        word is index 0): at the caller's a1 + 4 * index, which is where the windowed ABI has the callee find it."""
        return self.xt.load((self.xt.reg(1) + 4 * index) & M32, 4, hooked=False)

    def format_args(self, text, args, start):
        """The variadic arguments a printf-style format consumes, rendered by conversion: one argument word per
        conversion, from the registers and then from the caller's stack (round 8: the words past the registers are
        compared too)."""
        out, position = [], start
        for flags, conversion in re.findall(r"%([-+ #0-9.lhzjt]*)([a-zA-Z%])", text):
            if conversion == "%":
                continue
            value = args[position] if position < len(args) else self.stack_argument(position - len(args))
            out.append(("str", self.cstring(value)) if conversion == "s" else value)
            position += 1
        return out

    def stub(self, name, pc):
        xt = self.xt
        if self.mode == "forced":
            self.force_spill()
        args = [xt.reg(10 + i) for i in range(6)]
        if name in self.spec.builtins:
            return self.builtin(name, args, pc)
        kinds = self.spec.callees.get(name)
        if kinds is None:
            self.undeclared.add(name)
            kinds = ""
        record = [name]
        tokens = KIND.findall(kinds)
        registers = args
        # positions past the six registers are the argument words on the caller's stack: callee models (OUT, FILL,
        # SNAP, a POKE through an argument) and the comparison see them as arguments 6, 7, ...
        args = args + [self.stack_argument(index) for index in range(len(tokens) - 6)]
        for position, kind in enumerate(tokens):
            if kind == "x":
                continue
            if kind == "f":
                text = self.cstring(args[position])
                record.append(("fmt", text, *self.format_args(text, registers, position + 1)))
                break
            record.append(self.render(name, position, kind, args[position], args))
        record.extend(self.call_models.snapshots(name, args, self.fixture_read))
        record.append(hashlib.sha256(xt.mem_read(ARENA, ARENA_BYTES)).hexdigest()[:16])
        if self.arena_at_calls is not None:                 # a failure diagnostic (verify._detail): the arena behind the digest
            self.arena_at_calls.append(xt.mem_read(ARENA, ARENA_BYTES))
        self.calls.append(tuple(record))
        if self.expect is not None:
            self.departs("calls", self.calls)
        serial = len(self.calls)
        self.arguments.setdefault(name, []).append(args)
        result = self.call_models.apply(name, args, self.fixture_write, self.poke)
        for register in (9, 11, 12, 13, 14, 15):          # what a real callee leaves behind is garbage, other per case
            xt.reg(register, self.garbage(register, serial))
        if result is None:
            result = (0x51EED000 ^ serial * 0x9E3779B1 ^ self.index) & M32
        elif result > M32:
            xt.reg(11, result >> 32)
        xt.reg(10, result & M32)
        self.results.append((name, result & M32))
        back = xt.reg(8)
        if back >> 30 != 2:
            raise self.faults(f"{name} was not reached by call8/callx8 (a8={back:#x})")
        xt.reg(8, 0xBAD00000 + serial)
        xt.pc = (pc & 0xC0000000) | (back & 0x3FFFFFFF)

    def garbage(self, register, serial):
        """What `register` holds after the serial-th stubbed call (or, serial 0, at entry where it is no argument): a
        word mixed from the case's seed and index, the call and the register (s3-oracle-fix 7a: other per case, so a
        body or candidate that reads a dead register is seen to)."""
        state = (self.seed * 0x9E3779B1 ^ self.index * 0x85EBCA6B ^ serial * 0xC2B2AE35 ^ register * 0x27D4EB2F) & M32
        state = ((state ^ state >> 15) * 0x2C1B3C6D) & M32
        state = ((state ^ state >> 12) * 0x297A2D39) & M32
        return (state ^ state >> 15) & M32

    def builtin(self, name, args, pc):
        """memcpy, memmove and memset are performed, not just recorded: the body goes on to use the
        buffer.  The record holds where the buffers are, the length and the bytes copied."""
        xt = self.xt
        target, second, count = args[0], args[1], args[2]

        def where(address):
            region = self.region(address)
            return {"stack": "SP", "image": "IMG"}.get(region) or (f"arena+{address - ARENA:#x}" if region == "arena" else hex(address))
        ok = count <= 4096 and (not count or (self.region(target) in ("arena", "stack") and self.region(target + count - 1) in ("arena", "stack")))
        if name == "memset":
            data, record = bytes([second & 0xFF]) * count, [name, where(target), second & 0xFF, count]
        else:
            ok = ok and (not count or (self.region(second) is not None and self.region(second + count - 1) is not None))
            data = self.xt.mem_read(second, count) if ok and count else b""
            self.note_read(second, len(data))
            record = [name, where(target), where(second), count, data.hex()]
        if not ok:
            raise self.faults(f"{name} of {count} bytes outside fixture memory ({target:#x})")
        for offset, byte in enumerate(data):
            xt.store(target + offset, 1, byte, hooked=False)
        if self.region(target) == "stack":
            self.written.update(range(target, target + count))
        record.append(hashlib.sha256(xt.mem_read(ARENA, ARENA_BYTES)).hexdigest()[:16])
        if self.arena_at_calls is not None:
            self.arena_at_calls.append(xt.mem_read(ARENA, ARENA_BYTES))
        self.calls.append(tuple(record))
        if self.expect is not None:
            self.departs("calls", self.calls)
        serial = len(self.calls)
        for register in (9, 11, 12, 13, 14, 15):
            xt.reg(register, self.garbage(register, serial))
        xt.reg(10, target)
        self.results.append((name, target))
        back = xt.reg(8)
        if back >> 30 != 2:
            raise self.faults(f"{name} was not reached by call8/callx8 (a8={back:#x})")
        xt.reg(8, 0xBAD00000 + serial)
        xt.pc = (pc & 0xC0000000) | (back & 0x3FFFFFFF)

    def fixture_read(self, address, size):
        if self.region(address) not in ("arena", "stack", "image") or self.region(address + size - 1) is None:
            raise self.faults(f"SNAP of {size} bytes at {address:#x}: not fixture memory")
        self.note_read(address, size)
        return self.xt.mem_read(address, size)

    def fixture_write(self, address, data):
        if self.region(address) not in ("arena", "stack") or self.region(address + len(data) - 1) not in ("arena", "stack"):
            # the pointer came from the body under test: a fault of that run, not an error of the fixture
            raise self.faults(f"callee model writes {len(data)} bytes at {address:#x}: not in the arena or on the stack")
        for offset, byte in enumerate(data):
            self.xt.store(address + offset, 1, byte, hooked=False)
        if self.region(address) == "stack":
            self.written.update(range(address, address + len(data)))      # defined memory, as a store of the body is

    def poke(self, key, data):
        """A POKE model's store.  A callee reaches globals and caller-provided memory (the arena) by name, and the
        stack only through an address the body gave away: one it passed in a stack-pointer argument of a call it
        has made, or one it stored where the key says.  Anything else is an error of the fixture."""
        if isinstance(key, (tuple, list)) and key and key[0] == "arg":
            _, callee, ordinal, position, offset = key
            kinds = KIND.findall(self.spec.callees.get(callee, ""))
            if position >= len(kinds) or not (kinds[position] == "sp" or kinds[position][0] == "p"):
                raise ValueError(f"POKE through argument {position} of {callee}: its declared kind is not a pointer into the caller's memory")
            made = self.arguments.get(callee, ())
            if ordinal >= len(made):
                return                                 # the body has not made that call: nothing was given away yet
            address = (made[ordinal][position] + offset) & M32
        elif isinstance(key, (tuple, list)) and key and key[0] == "at":
            _, where, offset = key
            address = (int.from_bytes(self.xt.mem_read(self.resolve(where), 4), "little") + offset) & M32
        else:
            address = self.resolve(key)
            if not (ARENA <= address and address + len(self.blob(data)) <= ARENA + ARENA_BYTES):
                raise ValueError(f"POKE at {key!r} ({address:#x}): outside the arena; a callee reaches the stack only through "
                                 f"an address the body gave away (an \"arg\" or \"at\" key)")
        self.fixture_write(address, self.blob(data))

    def watch_rodata(self):
        """Record which bytes of the member's read-only data a run loads (table entries in the case search;
        which cases a data mutant can change).  `rodata_all` is set when a callee is handed a pointer to it."""
        if self.rodata_reads is None:
            self.rodata_reads = set()
            self.xt.hook_mem(RODATA, RODATA + layout.RODATA_BYTES - 1, read=self.rodata_load)

    def rodata_load(self, xt, address, size):
        self.rodata_reads.update(range(address, address + size))
        return None                                          # an ordinary load

    def mmio_load(self, xt, address, size):
        word = address & ~3
        modelled = self.read_models.word(address, xt.load(word, 4, hooked=False))
        if modelled is not None:
            xt.store(word, 4, modelled, hooked=False)        # the model's word is what the register holds now
        value = xt.load(address, size, hooked=False)
        self.loads.append((len(self.calls), address, size, value))
        if self.expect is not None:
            self.departs("loads", self.loads)
        return value

    def mmio_store(self, xt, address, size, value):
        self.stores.append((len(self.calls), address, size, value))
        if self.expect is not None:
            self.departs("stores", self.stores)

    def ram_load(self, xt, address, size):
        self.ram.add((address - ARENA, size))
        return None                                          # an ordinary load

    def ram_store(self, xt, address, size, value):
        self.ram.add((address - ARENA, size))

    def stack_store(self, xt, address, size, value):
        self.written.update(range(address, address + size))

    def private_store(self, xt, address, size, value):
        self._dirty = True
        self.violations.append(f"store to read-only or image-private data at {address:#x}")

    # ---- one case -------------------------------------------------------------------------
    def run(self, case, index):
        """Run the body on one case; return its observation.  Engine faults propagate."""
        xt, build = self.xt, self.build
        unknown = set(case) - CASE_KEYS
        if unknown:
            raise ValueError(f"case {index}: unknown keys {sorted(unknown)}")
        self.index, self.calls, self.loads, self.stores, self.violations = index, [], [], [], []
        self.ram = set()                     # (arena offset, width) of the body's RAM accesses (ram_widths)
        self.ram_widths = {}
        self.results = []                    # (callee, value it returned), for the return-domain rule
        self.arguments = {}                  # callee -> [the six argument registers of each call], for POKE "arg" keys
        self.read_models = models.Reads(case.get("reads", {}), MMIO_LO, MMIO_HI)
        returns = {}
        for name, item in (case.get("returns") or {}).items():      # a result may be a pointer or a callee address
            returns[name] = [self.value(v) for v in item] if isinstance(item, list) else self.value(item)
        self.call_models = models.Calls(case.get("calls"), returns)
        self.forced = self.steps = 0
        if self.rodata_reads is not None:
            self.rodata_reads, self.rodata_all = set(), False
        self.written = set()
        self.pending = self.pending_jump = None
        xt.unaligned_log = []
        seed = case.get("seed", index)
        self.seed = seed
        if self._dirty:
            for address, blob in self.private:
                xt.mem_write(address, blob)
            self._dirty = False
        xt.mem_write(ARENA, arena_fill(seed))
        for address, blob in build.member_data:
            xt.mem_write(address, blob)
        for table in build.tables:
            if table["pointer"] is not None:
                xt.mem_write(table["pointer"], table["table"].to_bytes(4, "little"))
            xt.mem_write(table["table"], b"".join((table["base"] + 16 * k).to_bytes(4, "little") for k in range(table["slots"])))
        for key, item in list(self.spec.base_memory.items()) + list(case.get("memory", {}).items()):
            address, data = self.resolve(key), self.blob(item)
            if not (ARENA <= address and address + len(data) <= ARENA + ARENA_BYTES):
                raise ValueError(f"case {index}: memory at {key!r} ({address:#x}) is outside the arena")
            xt.mem_write(address, data)
        xt.mem_write(STACK_LO, bytes([index & 255 if self.stack_fill is None else self.stack_fill]) * (STACK_HI - STACK_LO))
        xt.mem_write(MMIO_LO, struct.pack("<I", case.get("mmio", (0x5A5A0000 ^ seed * 0x01000193) & M32)) * (MMIO_BYTES // 4))
        if self.mutation is not None:
            address, original, replacement = self.mutation
            if xt.mem_read(address, len(original)) != original:
                raise ValueError("negative-control opcode differs from the pinned image")
            xt.mem_write(address, replacement)
        xt.callinc, xt.lcount, xt.sar = 2, 0, index & 31
        for name in ("br", "fcr", "fsr", "scompare1", "threadptr", "lbeg", "lend"):      # optional engine state
            if hasattr(xt, name):
                setattr(xt, name, 0)
        ar = xt.ar
        for i in range(64):           # every physical register other per case (7a): the caller's a10.. past the arguments too
            ar[i] = (0x9158CA1D * (i + 1) ^ index * 0x9137 ^ self.garbage(64 + i, 0)) & M32
        if self.mode == "clean":
            xt.wb, xt.ws = 0, 1
            caller_sp = SP0
            xt.reg(1, SP0)
            xt.mem_write(SP0 - 12, (SP0 + 32).to_bytes(4, "little"))
            live = 8                                   # the caller's a0..a7 must come back
        else:
            # frame i at window 2i, sp SPD + FRAME * (CHAIN - 1 - i); each called by call8 from the one before
            xt.ws = sum(1 << (2 * i) for i in range(CHAIN))
            for i in range(CHAIN):
                xt.wb = 2 * i
                xt.reg(1, SPD + FRAME * (CHAIN - 1 - i))
                if i:
                    xt.reg(0, 2 << 30 | (STOP - 0x100 + 4 * i) & 0x3FFFFFFF)
            caller_sp = SPD
            oldest_sp = SPD + FRAME * (CHAIN - 1)
            xt.mem_write(oldest_sp - 12, (oldest_sp + FRAME).to_bytes(4, "little"))
            live = 8 * CHAIN                           # a0..a7 of every older frame must come back
        xt.reg(8, 2 << 30 | STOP & 0x3FFFFFFF)
        arguments = [self.value(item) for item in case.get("args", ())]
        if self.layout_check:            # the search keeps no case outside an argument range (round 12; verify excludes them)
            for position, (low, high) in getattr(self.spec, "arg_ranges", {}).items():
                if position < len(arguments) and not low <= arguments[position] <= high:
                    raise self.faults(f"argument {position} = {arguments[position]} is outside its range {low}..{high}")
        if len(arguments) > 6:
            raise ValueError(f"case {index}: more than six register arguments; put the rest in case['stack']")
        for i, value in enumerate(arguments):
            xt.reg(10 + i, value)
        for i, item in enumerate(case.get("stack", ())):
            xt.mem_write(caller_sp + 4 * i, self.value(item).to_bytes(4, "little"))
        caller_wb, caller_ws = xt.wb, xt.ws
        base = (4 * caller_wb + 8 - live) & 63
        keep = [ar[(base + i) & 63] for i in range(live)]
        spills, fills = xt.spills, xt.fills
        try:                                   # the mutated bytes stay until the observation is built: a result
            xt.emu_start(self.entry, STOP, count=self.bound)       # compared as a string is read from them
            counts = self.windows[self.mode]
            counts[0] += xt.spills - spills
            counts[1] += xt.fills - fills
            counts[2] += self.forced
            fault = self.faults
            if xt.wb != caller_wb:
                raise fault("caller window not restored (wrong return sequence or frame damage)")
            if self.mode != "clean":
                # unwind: the older frames return in turn; a spilled one is reloaded as _WindowUnderflow8 does
                for i in range(CHAIN - 2, -1, -1):
                    if not xt.ws >> (2 * i) & 1:
                        self._fill(2 * i, 2, ar[(4 * (2 * i + 2) + 1) & 63])
            if xt.ws != caller_ws or [ar[(base + i) & 63] for i in range(live)] != keep:
                raise fault(f"caller window not restored ({self.mode} pass: wrong return sequence or frame damage)")
            if self.violations:
                raise fault(self.violations[0])
            observation = dict(ret=xt.reg(10), arena=hashlib.sha256(xt.mem_read(ARENA, ARENA_BYTES)).hexdigest(),
                               calls=tuple(self.calls), stores=tuple(self.stores), loads=tuple(self.loads),
                               # unaligned accesses are compared by address and size: a candidate that adds
                               # or removes one differs even where silicon would give the same bytes
                               unaligned=tuple((address, size) for _, address, size in xt.unaligned_log),

                               window="restored")
            self.ram_widths = ram_widths(self.ram)
            if self.spec.ret_kind == "s":
                observation["ret"] = ("str", self.cstring(observation["ret"]))
            if self.spec.ret64:
                observation["ret_hi"] = xt.reg(11)
            if self.spec.void:
                del observation["ret"]
            if self.layout_check and self.mutation is None and self.expect is None and self.sizing is None and not self._checking:
                why = self.layout_dependence(case, index, observation)
                if why:
                    raise fault("layout-dependent case: " + why)
            return observation
        finally:
            if self.mutation is not None:
                xt.mem_write(self.mutation[0], self.mutation[1])


def ram_widths(accesses):
    """Round 12 (s3-oracle-fix): {arena byte: frozenset of the widths of the body's accesses that cover it}.  It is not
    part of the observation: verify compares it per case, on the bytes both retail and the candidate access, so a
    split access (a 16-bit field as two bytes: it can tear on the other core) or a wider one is rejected, while an
    extra, missing or repeated load is not (a compiler reloads, reuses and schedules ordinary accesses)."""
    out = {}
    for offset, width in accesses:
        for byte in range(offset, offset + width):
            out.setdefault(byte, set()).add(width)
    return {byte: frozenset(widths) for byte, widths in out.items()}


def ram_mismatch(retail, candidate):
    """[(byte, retail widths, candidate widths)] where both access a byte with different widths, in byte order."""
    return [(byte, sorted(retail[byte]), sorted(candidate[byte])) for byte in sorted(set(retail) & set(candidate))
            if retail[byte] != candidate[byte]]


LAYOUT_FILLS = (0xA5, 0x5A)


def _layout_dependence(self, case, index, seen):
    """Issue 2 (s3-oracle-fix).  None, or why the observation of `case` depends on stack bytes the body never wrote: the
    case is run again (same pass) with the stack holding other bytes at entry, and an observation that changes read
    frame, save-area or caller-frame bytes nobody wrote.  What those bytes hold is the frame layout of one compilation
    (and whatever the caller left), not behaviour, so such a case is outside the domain: it is neither compared nor
    counted.  The bytes a case gives (its stack words), the body's own stores and what callee models write stay as
    they are, so a body that reads only memory it or its caller defined gives the same observation."""
    kept = (self.steps, self.calls, self.loads, self.stores, self.ram, self.results, self.arguments, self.written, self.forced,
            self.violations, list(self.windows[self.mode]), self.stack_fill, self.read_models, self.call_models)
    base = index & 255 if self.stack_fill is None else self.stack_fill
    self._checking = True
    try:
        for flip in LAYOUT_FILLS:
            self.stack_fill = base ^ flip
            try:
                other = self.run(case, index)
            except self.faults as fault:
                other = {"fault": str(fault)}
            if other != seen:
                found = difference(seen, other)
                return (f"the observation changes ({found[0] if found else 'fault'}) when the stack holds {base ^ flip:#04x} "
                        f"instead of {base:#04x} at entry: the body reads stack bytes it never wrote")
        return None
    finally:
        self._checking = False
        (self.steps, self.calls, self.loads, self.stores, self.ram, self.results, self.arguments, self.written, self.forced,
         self.violations, windows, self.stack_fill, self.read_models, self.call_models) = kept
        self.windows[self.mode][:] = windows


Machine.layout_dependence = _layout_dependence


def observe(machine, case, index, mode="clean", preempt=None):
    """run() with the pass selected; a CPU fault becomes the observation {"fault": text}."""
    machine.mode, machine.preempt = mode, preempt
    try:
        return machine.run(case, index)
    except machine.faults as fault:
        return {"fault": str(fault)}


def difference(want, got):
    """None if the observations are equal, else (key, retail excerpt, candidate excerpt)."""
    if "fault" in got and "fault" not in want:
        return "fault", None, got["fault"]
    for key in want:
        if got.get(key) != want[key]:
            return key, _excerpt(want[key], got.get(key)), _excerpt(got.get(key), want[key])
    extra = sorted(set(got) - set(want))
    if extra:
        return extra[0], None, _excerpt(got[extra[0]], None)
    return None


def _excerpt(value, other):
    """The first differing element of a sequence, with its position, or the value itself."""
    if isinstance(value, tuple) and isinstance(other, tuple):
        n = next((i for i, (a, b) in enumerate(zip(value, other)) if a != b), min(len(value), len(other)))
        return dict(position=n, length=len(value), item=_plain(value[n]) if n < len(value) else None)
    return _plain(value)


def _plain(value):
    if isinstance(value, tuple):
        return [_plain(item) for item in value]
    return value
