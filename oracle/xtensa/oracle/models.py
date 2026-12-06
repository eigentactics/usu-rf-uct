# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Per-case models of what hardware registers read and what stubbed callees do: the kinds of
oracle/rv32/phy_hooks.py, ported to the S3 peripheral window.

On C3 a case encodes its hooks as a table in the arena (HOOK_MAGIC at arena + 0x3400).  Here a
case is a dict, so the models are plain tuples in case["reads"] and case["calls"]; the kinds and
their semantics are the same.

Read models, case["reads"] = {register address (word aligned): model or [models]}:
  ("MMIO", [v0, v1, ...])   each load of the register returns the next value; the last repeats.
                            A bare list means the same.
  ("TICK", start, step)     the n-th load returns start + n * step (mod 2**32): a free-running timer.
  ("BITS", n, mask)         loads 0..n-1 return the register's current word with `mask` clear, load n
                            and later with `mask` set: a status bit hardware raises after n polls.
  ("BUSY", n, mask)         a busy bit the body sets and hardware clears: each load that finds `mask`
                            set counts, one that finds it clear resets the count, and the n-th load
                            returns the word with `mask` cleared (stored).  Several BUSY models may
                            share a register, one per bit.
The modelled word is written to the register before the load proceeds, so read-modify-write
sequences and sub-word loads see it, and every load is recorded with the value it returned.

Callee models, case["calls"] = {callee name: [model, ...]}:
  ("RET", [v0, v1, ...])            the callee returns the next value; the last repeats.
  ("RUNS", [(n0, v0), (n1, v1)..])  v0 for the first n0 calls, then v1 for n1 calls, ...; last repeats.
  ("ABS",)                          the callee returns |first argument| as a signed 32-bit value.
  ("OUT", arg, width, offset, [v0, ...])   on each call store the next value (`width` bytes, little
                            endian) at argument `arg` + offset: a helper filling an out-parameter.
  ("FILL", arg, offset, bytes)      on each call store `bytes` at argument `arg` + offset.
  ("SNAP", arg, length, offset)     add the `length` bytes at argument `arg` + offset, as they are
                            when the call is made, to the call record.  Adds an observation only.
  ("POKE", key, bytes)              on each call store `bytes` at the fixture address `key` (an arena
                            offset or "symbol+offset"): another task changing shared state while the
                            body is inside the callee, such as right after an unlock.  New on S3.
                            What a callee can reach (integrator rule, round 7): globals and caller-provided
                            memory, which is the arena, and memory whose address the body gave away.  So a
                            plain key must name arena memory, and the stack is reached only through
                              ("arg", callee, n, position, offset)   the address the body passed in that
                                    argument (declared sp or pN) of the n-th call of `callee`, plus offset;
                                    nothing is stored while that call has not been made;
                              ("at", key, offset)   the address the body stored at fixture address `key`,
                                    plus offset.
                            A frame slot whose address the body never gives away is reached by no model.
case["returns"] = {callee: value or [values]} is shorthand for a RET model.
Stores made by OUT and FILL land only in the arena or on the stack; a pointer anywhere else is a
fixture error.  Values must stay inside what the hardware or callee really returns; each case says
why in its "note".
"""
from .layout import M32

READ_KINDS = ("MMIO", "TICK", "BITS", "BUSY")
CALL_KINDS = ("RET", "RUNS", "ABS", "OUT", "FILL", "SNAP", "POKE")


def _read_models(spec):
    if isinstance(spec, tuple) and spec and spec[0] in READ_KINDS:
        return [spec]
    if isinstance(spec, list) and spec and isinstance(spec[0], tuple):
        return list(spec)
    return [("MMIO", list(spec))]


def check_reads(reads, lo, hi):
    """Normalize case["reads"]; ValueError for anything malformed or outside the window."""
    out = {}
    for address, spec in reads.items():
        if address & 3 or not lo <= address <= hi:
            raise ValueError(f"read model at {address:#x}: not a word-aligned register in the MMIO window")
        entries = _read_models(spec)
        kinds = {entry[0] for entry in entries}
        if not kinds <= set(READ_KINDS) or (len(entries) > 1 and kinds != {"BUSY"}):
            raise ValueError(f"read model at {address:#x}: one MMIO, TICK or BITS model, or several BUSY models")
        for entry in entries:
            if entry[0] == "MMIO" and not (len(entry) == 2 and len(entry[1]) >= 1):
                raise ValueError(f"MMIO model at {address:#x} needs at least one value")
            if entry[0] in ("TICK", "BITS", "BUSY") and len(entry) != 3:
                raise ValueError(f"{entry[0]} model at {address:#x} takes two parameters")
        out[address] = entries
    return out


class Reads:
    """The read models of one run.  `load(address, size, current)` returns the word the register
    holds for this load (None: no model, the register keeps its word)."""

    def __init__(self, reads, lo, hi):
        self.models = check_reads(reads, lo, hi)
        self.position = {}

    def word(self, address, current):
        word = address & ~3
        entries = self.models.get(word)
        if not entries:
            return None
        kind = entries[0][0]
        if kind == "MMIO":
            values = entries[0][1]
            n = self.position.get(word, 0)
            self.position[word] = n + 1
            return values[min(n, len(values) - 1)] & M32
        if kind == "TICK":
            n = self.position.get(word, 0)
            self.position[word] = n + 1
            return (entries[0][1] + n * entries[0][2]) & M32
        if kind == "BITS":
            n = self.position.get(word, 0)
            self.position[word] = n + 1
            _, count, mask = entries[0]
            return (current | mask) & M32 if n >= count else current & ~mask & M32
        for index, (_, count, mask) in enumerate(entries):        # BUSY, one model per bit
            key = (word, index)
            seen = 0
            if current & mask:
                seen = self.position.get(key, 0) + 1
                if seen >= count:
                    current &= ~mask
                    seen = 0
            self.position[key] = seen
        return current & M32


class Calls:
    """The callee models of one run."""

    def __init__(self, calls, returns):
        self.models = {}
        for name, value in (returns or {}).items():
            self.models.setdefault(name, []).append(("RET", list(value) if isinstance(value, (list, tuple)) else [value]))
        for name, entries in (calls or {}).items():
            for entry in entries:
                if entry[0] not in CALL_KINDS:
                    raise ValueError(f"callee model for {name}: unknown kind {entry[0]!r}")
                self.models.setdefault(name, []).append(entry)
        for name, entries in self.models.items():
            if sum(entry[0] in ("RET", "RUNS", "ABS") for entry in entries) > 1:
                raise ValueError(f"callee {name}: more than one model sets its return value")
        self.count = {}

    def snapshots(self, name, args, read):
        """SNAP records for one call, taken before anything is filled in."""
        out = []
        for entry in self.models.get(name, ()):
            if entry[0] == "SNAP":
                _, arg, length, offset = entry
                out.append(("snap", arg, read((args[arg] + offset) & M32, length).hex()))
        return out

    def apply(self, name, args, write, poke=None):
        """Run the OUT, FILL and POKE models of one call; return the modelled return value or None."""
        n = self.count.get(name, 0)
        self.count[name] = n + 1
        result = None
        for entry in self.models.get(name, ()):
            kind = entry[0]
            if kind == "RET":
                result = entry[1][min(n, len(entry[1]) - 1)] & M32
            elif kind == "RUNS":
                seen = 0
                for run, value in entry[1]:
                    result = value & M32
                    seen += run
                    if n < seen:
                        break
            elif kind == "ABS":
                value = args[0] & M32
                result = (0x100000000 - value if value & 0x80000000 else value) & M32
            elif kind == "OUT":
                _, arg, width, offset, values = entry
                value = values[min(n, len(values) - 1)] & ((1 << 8 * width) - 1)
                write((args[arg] + offset) & M32, value.to_bytes(width, "little"))
            elif kind == "FILL":
                _, arg, offset, data = entry
                write((args[arg] + offset) & M32, bytes(data))
            elif kind == "POKE":
                poke(entry[1], entry[2])                 # bytes, or a value the Machine resolves (a pointer, a callee)
        return result
