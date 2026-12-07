# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Entry-state domains for the linked proposal checker.

A domain says which entry states of a body the linked firmware can produce:
argument kinds, device words with a constrained value, and the stated bounds
behind any R-RANGE proposal.  Everything it leaves open is varied: the other
argument values, the entry flags, the scratch registers, every device word
the body or its callees read, and every linked RAM word they read that does
not hold an address.  A share of the cases replaces the body's direct callees
by arbitrary AAPCS callees, so that a label does not rest on what the linked
callees happen to return.
"""

from dataclasses import dataclass, field
from random import Random

FLASH_USED = 0x60000
VECTORS = 0x134


@dataclass(frozen=True)
class Any:
    """Any 32-bit value."""


@dataclass(frozen=True)
class Choice:
    values: tuple[int, ...]


@dataclass(frozen=True)
class Span:
    """An inclusive range, sampled at its edges and inside."""
    low: int
    high: int


@dataclass(frozen=True)
class Buffer:
    """A pointer to `size` case bytes in scratch RAM, in its own slot."""
    size: int
    slot: int = 0
    nullable: bool = False
    content: tuple[bytes, ...] = ()     # whole contents to try besides random bytes


def draw(kind, random):
    from .linked_engine import boundary

    if isinstance(kind, Choice):
        return random.choice(kind.values)
    if isinstance(kind, Span):
        pick = random.randrange(4)
        if pick == 0:
            return random.choice((kind.low, kind.high, min(kind.low + 1, kind.high), max(kind.high - 1, kind.low)))
        if pick == 1:
            candidates = [value for value in (0, 1, 2, 3, 4, 5, 7, 8, 9, 0x3f, 0x40, 0x7f, 0x80, 0xff, 0x100, 0x1ff,
                                              0x200, 0x7fff, 0x8000, 0xffff) if kind.low <= value <= kind.high]
            return random.choice(candidates or [kind.low])
        return random.randint(kind.low, kind.high)
    return boundary(random)


@dataclass(frozen=True)
class Domain:
    symbol: str
    arguments: tuple                                  # kinds of r0..r3
    peripherals: tuple = ()                           # (word address, kind): device words with constrained values
    relative: tuple = ()                              # (argument index, offset, kind): device words at a base argument
    frozen: tuple[tuple[int, int], ...] = ()          # (first, end) linked RAM ranges whose image contents stand
    stack: tuple = ()                                 # kinds of the stack arguments
    real: tuple[str, ...] = ()                        # callees that stay the linked code in every case
    pointed: tuple[str, ...] = ()                     # functions the body calls through a pointer, watched as callees
    count: int = 1200
    havoc_share: int = 4                              # every n-th case has arbitrary AAPCS callees; 0 for none
    budget: int = 20000
    scope: tuple[str, ...] = ()
    bounds: dict = field(default_factory=dict)        # "byte.bit" -> stated bound for an R-RANGE proposal

    def entry(self, random, index):
        from .linked_engine import SCRATCH, Case, boundary

        registers, ram, devices = [], [], []
        for kind in (*self.arguments, *(Any(),) * (4 - len(self.arguments))):
            if isinstance(kind, Buffer):
                if kind.nullable and random.randrange(6) == 0:
                    registers.append(0)
                    continue
                address = SCRATCH + kind.slot * 0x20000
                pick = random.randrange(len(kind.content) + 3)
                if pick < len(kind.content):
                    data = kind.content[pick]
                elif pick == len(kind.content):
                    data = bytes(random.choice((0, 1, 0x7f, 0x80, 0xff)) for _ in range(kind.size))
                else:
                    data = random.randbytes(kind.size)
                registers.append(address)
                ram.append((address, data))
            else:
                registers.append(draw(kind, random))
        registers += [boundary(random) for _ in range(9)]
        for address, kind in self.peripherals:
            devices.append((address, draw(kind, random)))
        for argument, offset, kind in self.relative:
            devices.append((registers[argument] + offset, draw(kind, random)))
        stack = tuple(draw(kind, random) for kind in self.stack)
        return Case(tuple(registers), random.randrange(16), tuple(ram), tuple(devices), stack, index,
                    primask=random.choice((0, 0, 1)))

    def cases(self, image):
        """Reproducible cases; device and linked RAM words the retail run reads are varied once seen."""
        from dataclasses import replace
        from .linked_engine import DEVICE_RAM, RAM_BASE, RAM_SIZE, Machine, boundary

        random = Random(self.symbol)
        function = image.function(self.symbol)
        machine = Machine([(address, data) for address, data, _ in image.sections], budget=self.budget, learn=True)
        initial = machine.ram
        fixed = {address for address, _ in self.peripherals}
        words, devices, result = [], [], []
        seen = set()

        def learn(case):
            reads = set()
            outcome = machine.run(function.pc, case, reads=reads)
            if outcome.error:
                return
            pinned = fixed | {address for address, _ in case.peripherals}
            for address in sorted(reads):
                value = int.from_bytes(initial[address - RAM_BASE:address - RAM_BASE + 4], "little")
                pointer = RAM_BASE <= value < RAM_BASE + RAM_SIZE or VECTORS <= value < FLASH_USED
                if (address not in seen and not pointer and address < RAM_BASE + DEVICE_RAM
                        and not any(first <= address < end for first, end in self.frozen)):
                    words.append(address)
                seen.add(address)
            for entry in outcome.traffic:
                address = entry[0] & -4
                if len(entry) == 2 and address not in seen and address not in pinned:
                    devices.append(address)
                seen.add(address)

        for index in range(self.count):
            case = self.entry(random, index)
            kind = "args"
            if index >= self.count // 4:
                kind = "state"
                ram, device = list(case.ram), list(case.peripherals)
                for address in random.sample(words, min(len(words), random.choice((0, 1, 1, 2, 3, 5, 8)))):
                    ram.append((address, boundary(random).to_bytes(4, "little")))
                for address in random.sample(devices, min(len(devices), random.choice((0, 1, 1, 2, 3, 5, 8)))):
                    device.append((address, boundary(random)))
                case = replace(case, ram=tuple(ram), peripherals=tuple(device))
            if self.havoc_share and index % self.havoc_share == self.havoc_share - 1:
                case = replace(case, havoc_calls=True)
                kind = "callee"
            case = replace(case, tag=f"{kind}:{index}")
            if not case.havoc_calls:
                learn(case)
            result.append(case)
        return result


RING = 0x40000       # ring storage offset in scratch RAM, as the ADDR word's low bits
DEFAULT_ADDRESSES = bytes([0xff] * 12 + [0] * 24)

DOMAINS = {domain.symbol: domain for domain in (
    Domain(
        "sli_rail_8fe50548d7c92364e9952b2618407b80",
        arguments=(Buffer(64), Any(), Any()),
        scope=("any handle, 32-bit mask and options; any sequencer-RAM word; any entry flags",),
    ),
    Domain(
        "sli_rail_7ccc3c14971040883cbefc15a5cc66b4",
        arguments=(Buffer(64), Buffer(36, slot=1, nullable=True, content=(DEFAULT_ADDRESSES, bytes(36)))),
        scope=("any handle; a NULL or 36-byte address configuration; any entry flags",),
    ),
    Domain(
        "sli_rail_d098fb7ee08dc8d454a1df118de69bc4",
        arguments=(Choice((0x54004008, 0x54004098)), Buffer(0x10000, slot=0), Span(0, 0xffff)),
        relative=((0, 4, Choice((RING, RING + 0x4000, 0x20000000 | RING))),),
        budget=400000,
        scope=("the ring is BUFC buffer 0 or 3, the two linked bases",
               "the length is at most 0xffff at every linked caller",
               "the ADDR word points at RAM storage with room for the write; CTRL and WRITEOFFSET are any value"),
        bounds={
            "52.6": "The carry read by ADC is the one `lsls r6, r3` at +0x32 leaves. r6 is the constant 1 and the "
                    "count is (CTRL & 7) + 6 from +0x2c and +0x30, so 6..13 for every CTRL value; a 1 shifted left "
                    "by 6..13 leaves C clear. A count of 0 would keep the incoming C and a count of 32 would set it.",
            **{f"132.{bit}": "r2 is length - 1 on the path that `bls` at +0xc takes for a length of at most 4, so r2 "
                             "is 0xffffffff or 0..3. `bhi` at +0x86 is taken only for 0xffffffff under the retail "
                             "immediate 3 and under every changed immediate, all of which are at least 7. The flags "
                             "the compare leaves reach the return on the table-branch path; they are the same "
                             "return escape as the upheld 90.4."
               for bit in range(2, 8)},
        },
    ),
    Domain(
        "sli_rail_ac518f867270b9f0917e2ebaa1bf7e9f",
        arguments=(Any(), Choice((0, 1, 2, 3, 4, 0xff, 0xffffffff)), Any(), Any()),
        pointed=("sli_rail_4520652711d56d79a92b925080040a23", "sli_rail_a8ad4c6e1a6fd4bd419176ffe7e198ac"),
        real=("sli_rail_a8ad4c6e1a6fd4bd419176ffe7e198ac",),
        count=2000,
        havoc_share=2,
        scope=("any time, mode, owner and context",
               "the callback table keeps its linked initial values (the firmware is its only writer)",
               "the action callback (slot 1) is the linked one in every case; the status callback (slot 0) "
               "may return any status, which is more than the linked one does"),
    ),
    Domain(
        "sli_rail_a2bb09bbf0f5a66273c06b6551b0acd9",
        arguments=(),
        real=("__aeabi_uldivmod",),
        scope=("no arguments; the clock frequency is what the linked query returns for any device and RAM state, "
               "or any 32-bit value from an arbitrary callee",
               "the 64-bit division helper is the linked one in every case"),
    ),
    Domain(
        "sli_rail_c56d74b2e97779a8ba6abf73cb41be06",
        arguments=(Buffer(64), Any(), Any(), Any()),
        stack=(Any(), Any(), Any()),
        scope=("any handle contents, delay, channel, flags and the three stack arguments; any device state",),
    ),
    Domain(
        "sli_rail_d02596bebc40577addedcb0f3fcccabb",
        arguments=(Buffer(64, nullable=True), Any()),
        scope=("a NULL or 64-byte handle and any offset; any device and linked RAM state",),
    ),
    Domain(
        "sli_rail_99f0e717b1ae5f07aeace88464176fa9",
        arguments=(Choice((0, 1, 2, 3, 4, 5, 0x80, 0xffffffff)), Choice((0, 1, 2, 0x100, 0xffffffff))),
        pointed=("sli_rail_a8ad4c6e1a6fd4bd419176ffe7e198ac",),
        real=("sli_rail_a8ad4c6e1a6fd4bd419176ffe7e198ac",),
        scope=("any mode and notify argument",
               "the callback table keeps its linked initial values (the firmware is its only writer)"),
    ),
)}
