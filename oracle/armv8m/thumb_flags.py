# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Walk where the condition flags left at a point of a linked image can be read.

A flag is unobserved when every path from the point writes it before any
instruction reads it.  The walk follows branches, IT slots and table
branches, steps over calls, and continues from a return at every place the
returning function can return to.  Two image-wide facts make stepping over a
call and returning through a pointer sound, and `closure` checks both:

  entry  no function reads a flag before writing it, so a callee (or the
         target of a tail jump) never reads its caller's flags; a function
         here is any sized function, unsized function symbol or direct call
         target;
  call   after every indirect call no flag is read before it is written, so
         a function entered through a pointer returns to a place that does
         not read the flags it leaves.

Each fact is checked assuming both, which is sound for a property of this
kind: an execution that read a stale flag would have a first such read, and
the walk from the point that left the flag reaches it through steps that are
all modeled here.  Exception entry and return save and restore the flags.
"""

from bisect import bisect_right
from collections import namedtuple
from dataclasses import dataclass, field

from .thumb_flow import CONDITIONS, IT, NZCV, OPAQUE, effect, is_return

Entry = namedtuple("Entry", "pc size names")

CALLS = frozenset(("bl", "blx", "blxns"))
CARRY_IN = frozenset(("adc", "adcs", "sbc", "sbcs", "rsc", "rscs", "rrx", "rrxs"))
SELECT = {"vseleq": "eq", "vselvs": "vs", "vselge": "ge", "vselgt": "gt"}


def flag_use(instruction):
    """Flags an instruction reads and definitely writes."""
    op = instruction.op
    reads = frozenset(CONDITIONS.get(instruction.predicate, ""))
    if IT.fullmatch(op) and instruction.operands:
        return reads | frozenset(CONDITIONS.get(instruction.operands[0], "")), frozenset()
    if op in CARRY_IN or "rrx" in ",".join(instruction.operands):
        reads |= {"C"}
    if op.split(".")[0] in SELECT:
        reads |= frozenset(CONDITIONS[SELECT[op.split(".")[0]]])
    if op == "mrs":
        # Only the program status registers hold the flags; MSP, PSP, CONTROL and the masks do not.
        special = instruction.operands[1] if len(instruction.operands) == 2 else "psr"
        return reads | (NZCV if "psr" in special else frozenset()), frozenset()
    if op == "vmrs" and instruction.operands and instruction.operands[0].startswith("apsr"):
        return reads, frozenset() if instruction.predicate else NZCV
    if op == "msr" and instruction.operands and "apsr" in instruction.operands[0]:
        return reads, frozenset() if instruction.predicate else NZCV
    action = effect(instruction)
    if action is OPAQUE or instruction.predicate:
        # An unmodeled instruction is taken to leave the flags as they are, which keeps them live.
        return reads, frozenset()
    return reads | (action.reads & NZCV), action.writes & NZCV


@dataclass
class Walk:
    reads: dict = field(default_factory=dict)       # address -> flags read there
    escapes: set = field(default_factory=set)       # (kind, address): flow the walk could not follow
    complete: bool = True

    @property
    def clean(self):
        return self.complete and not self.reads and not self.escapes


def entries(image):
    """Every place the image enters code as a function, by address.

    Besides the functions with a size these are the function symbols without
    one (hand-written helpers) and every direct call target; such an entry
    runs to the next one.  An unsized symbol inside a sized function is left
    to that function.
    """
    cached = image.__dict__.get("_flag_entries")
    if cached is not None:
        return cached
    sized = sorted(image.functions)

    def inside(pc):
        index = bisect_right(sized, pc) - 1
        return index >= 0 and pc < sized[index] + image.functions[sized[index]].size

    names = {}
    for name, addresses in getattr(image, "symbols", {}).items():
        for pc in addresses:
            names.setdefault(pc, name)
    for instruction in image.instructions.values():
        if instruction.op in CALLS and instruction.target is not None:
            names.setdefault(instruction.target, f"call target {instruction.target:#x}")
    starts = sorted(set(sized) | {pc for pc in names if pc in image.instructions and not inside(pc)})
    table = {}
    for index, pc in enumerate(starts):
        if pc in image.functions:
            table[pc] = image.functions[pc]
        else:
            end = starts[index + 1] if index + 1 < len(starts) else max(image.instructions) + 4
            table[pc] = Entry(pc, end - pc, (names[pc],))
    image.__dict__["_flag_entries"] = (table, starts)
    return table, starts


def owner(image, pc):
    table, starts = entries(image)
    index = bisect_right(starts, pc) - 1
    if index >= 0 and pc < starts[index] + table[starts[index]].size:
        return table[starts[index]]
    return None


def continuations(image, function):
    """Where a return from `function` can go by direct calls, and whether it can also return through a pointer."""
    cache = image.__dict__.setdefault("_flag_continuations", {})
    if function.pc not in cache:
        cache[function.pc] = _continuations(image, function)
    return cache[function.pc]


def _continuations(image, function):
    direct, pointer = set(), False
    pending, seen = [function], set()
    while pending:
        current = pending.pop()
        if current.pc in seen:
            continue
        seen.add(current.pc)
        entries = (current.pc, *image.alternate_entries(current))
        reached = False
        for entry in entries:
            if entry in image.roots or image._address_taken(entry):
                pointer = True
                reached = True
            for site in image.inbound[entry]:
                parent = owner(image, site.pc)
                if parent is not None and parent.pc == current.pc:
                    continue
                reached = True
                if site.kind in CALLS:
                    direct.add(image.instructions[site.pc].next)
                elif parent is None:
                    pointer = True
                else:
                    pending.append(parent)       # a tail transfer: its own callers get the return
        if not reached:
            pointer = True                       # no known caller: assume a pointer
    return direct, pointer


def walk(image, starts, flags=NZCV, *, follow_returns=True, budget=200000):
    """Find the instructions that can read one of `flags` left live at `starts`."""
    result = Walk()
    pending = [(pc, frozenset(flags)) for pc in starts]
    seen = set()
    returned = set()
    while pending:
        state = pending.pop()
        if state in seen:
            continue
        seen.add(state)
        if len(seen) > budget:
            result.complete = False
            break
        pc, live = state
        instruction = image.instructions.get(pc)
        function = owner(image, pc)
        if instruction is None or function is None or instruction.op.startswith("."):
            result.escapes.add(("not an instruction", pc))
            continue
        reads, writes = flag_use(instruction)
        if reads & live:
            result.reads[pc] = result.reads.get(pc, frozenset()) | (reads & live)
            live -= reads
            if not live:
                continue
        op = instruction.op
        following = (pc + instruction.size, live)

        def leave(remaining):
            """The function returns, or hands its return to the function it jumps to."""
            if not follow_returns or not remaining:
                return
            key = (function.pc, remaining)
            if key in returned:
                return
            returned.add(key)
            direct, _ = continuations(image, function)
            pending.extend((address, remaining) for address in direct)

        if op in CALLS:
            target = instruction.target
            kept = live
            if target is not None and target in image.functions:
                kept = live - (image.summary(target).writes & NZCV)
            # By the entry fact the callee reads none of these; what it does not write comes back.
            if kept:
                pending.append((following[0], kept))
            if instruction.predicate:
                pending.append(following)
        elif is_return(instruction) or (op in {"bx", "bxns"} and instruction.operands != ("lr",)) or (
                op in {"ldr", "pop", "ldm", "ldmia"} and "pc" in ",".join(instruction.operands[:1] if op == "ldr"
                                                                             else instruction.operands)):
            leave(live)
            if instruction.predicate:
                pending.append(following)
        elif op in {"b", "cbz", "cbnz"}:
            target = instruction.target
            if target is None:
                result.escapes.add(("branch", pc))
            elif function.pc <= target < function.pc + function.size:
                pending.append((target, live))
            else:
                leave(live)                      # a tail transfer to another function
            if op != "b" or instruction.predicate:
                pending.append(following)
        elif op in {"tbb", "tbh"}:
            table = image.table_branches(function).get(pc)
            if table is None:
                result.escapes.add(("table branch", pc))
            else:
                pending.extend((target, live) for target in table.targets)
        elif op in {"udf", "bkpt"}:
            continue
        elif live - writes:
            pending.append((following[0], live - writes))
    return result


def closure(image):
    """Check the two image-wide facts; the result is cached on the image."""
    cached = getattr(image, "_flag_closure", None)
    if cached is not None:
        return cached
    table, starts = entries(image)
    entered = walk(image, starts, follow_returns=False, budget=4000000)
    after = [instruction.next for pc, instruction in sorted(image.instructions.items())
             if instruction.op in {"blx", "blxns"} and instruction.target is None and owner(image, pc) is not None]
    calls = walk(image, after, budget=4000000)
    image._flag_closure = {
        "entry_reads": entered.reads, "call_reads": calls.reads, "escapes": entered.escapes | calls.escapes,
        "complete": entered.complete and calls.complete, "entries": len(starts),
        "unsized_entries": sum(1 for pc in starts if pc not in image.functions), "indirect_calls": len(after),
        "holds": entered.clean and calls.clean}
    return image._flag_closure


def unobserved_after_return(image, function, flags=NZCV):
    """True when no instruction can read `flags` left by a return of `function`."""
    if not closure(image)["holds"]:
        return False
    direct, _ = continuations(image, function)
    return walk(image, sorted(direct), flags).clean
