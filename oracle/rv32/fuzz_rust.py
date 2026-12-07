#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""Differential robustness fuzzing of a graded Rust port against its retail body.

Runs the exact Rust object a receipt grades (the same bytes `libnet80211_rust.a` ships) beside
the pinned retail body in the verifier's Unicorn machines. Inputs start from the target's own
fixture cases. Mutations touch only the bytes each case writes (frames, IEs and state records),
plus the non-pointer arguments of the catalog prototype, so the fuzzer reaches malformed inputs
near the fixture domain: truncated and overlong lengths, flipped flags and boundary values.
Pointer arguments are never mutated: an invalid pointer breaks the caller's contract, which is
not what frame robustness is about.

Every input runs on both bodies. One of these is recorded:

  rust-fault     the Rust port raised an emulator fault (unmapped access, instruction bound or a
                 clobbered preserved register) where retail did not: always a defect to fix.
  matched-fault  both faulted, retail just past the arena (a frame or record overrun): retail is
                 memory-unsafe on this input and the Rust port mirrors it. Each one is a
                 security-divergence candidate (coordinator policy of 2026-12-06): the Rust port
                 must become safe, with this input as the retail witness.
  matched-wild   both faulted at a wild address within a page of a fixture region (arena, code,
                 stack): a garbage pointer, almost always record state the seed case never set up.
  matched-null   both faulted in the null page (a null pointer plus a small offset); reported
                 separately.
  needs-triage   both faulted at a wild address farther than a page from every fixture region: not
                 assumed to be fixture noise; triage each (fuzz_triage.py).
  retail-fault   only retail faulted: an existing divergence in Rust's favour, to be recorded.
  differs        both returned but the result or arena differs: outside the graded domain, to be
                 classified (in domain -> a port bug; beyond it -> named divergence).
  rust-extra-read both returned and matched, but the Rust port read arena bytes that retail did
                 not read on this input and that the case never wrote (outside the frame and
                 records): an eager read past the input that could fault where retail would not.
                 Extra reads inside the written bytes (e.g. a field read before a check that
                 makes it unused) are in bounds and not counted.
  stray-read     both returned and matched, and retail read an arena byte the case never wrote
                 (the fixture's random background): a parser reading past the frame its case
                 wrote shows up here, as a divergence-policy candidate.

Pointer fields inside the written records (aligned words whose fixture value, in any seed case,
points into a mapped region; so a field that is NULL in one seed is still typed) are never
byte-mutated: a garbage pointer is not something a peer can send. They
are only set to NULL, which is a legitimate state that retail may test before dereferencing.

Findings are counted by scope:
  frame        only non-pointer arena bytes were mutated (what a peer controls: frames, IEs and
               the values parsed out of them);
  null-pointer a pointer field was also set to NULL (a rust-fault here means the port
               dereferences a pointer retail does not);
  arguments    an integer argument was also mutated (a length or offset beyond what the caller
               guarantees is a caller-contract case, reported separately).

Each finding keeps the reproducing input (arguments plus the arena writes), so it can become a
fixture case or a divergence witness. The output holds no retail code or observations beyond
the classification, the input and the faulting address.

    uv run --script oracle/rv32/fuzz_rust.py ieee80211_parse_rsn local/c3-rust/ieee80211_parse_rsn.o \\
        --seconds 300 --seed 1 --output local/fuzz/ieee80211_parse_rsn.json
"""
import argparse
import importlib.util
import json
import random
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
_spec = importlib.util.spec_from_file_location("rv32verify", HERE / "verify.py")
V = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(V)
shared = V.shared
import targets as T  # noqa: E402
import fuzz_triage as FT  # noqa: E402

ARENA, ARENA_BYTES = shared.ARENA, shared.ARENA_BYTES
INTERESTING_BYTES = (0x00, 0x01, 0x02, 0x7f, 0x80, 0xfe, 0xff)
INTERESTING_WORDS = (0, 1, 2, 3, 4, 0x7f, 0x80, 0xff, 0x100, 0x7fff, 0x8000, 0xffff,
                     0x7fffffff, 0x80000000, 0xfffffffe, 0xffffffff)
CLASSES = ("rust-fault", "matched-fault", "matched-wild", "matched-null", "needs-triage", "retail-fault", "differs",
           "rust-extra-read", "stray-read")


NEAR = FT.NEAR  # a fault this close to the arena is a buffer overrun candidate, not a wild pointer


def fixture_regions():
    """The regions a fixture maps: the arena, the code and the stack."""
    return ((ARENA, ARENA + ARENA_BYTES), (shared.CODE, shared.CODE + 0x20000), (shared.STACK, shared.STACK + 0x4000))


class Recorder:
    """Data reads of one machine during one run (relative to the arena), and its fault address."""

    def __init__(self, machine):
        self.reads = set()
        self.fault = None
        machine.cpu.hook_add(shared.uc.UC_HOOK_MEM_READ, self.on_read, begin=ARENA, end=ARENA + ARENA_BYTES - 1)
        machine.cpu.hook_add(shared.uc.UC_HOOK_MEM_UNMAPPED, self.on_unmapped)

    def on_read(self, cpu, access, address, size, value, _):
        for offset in range(size):
            self.reads.add(address - ARENA + offset)

    def on_unmapped(self, cpu, access, address, size, value, _):
        if self.fault is None:
            self.fault = address
        return False


def fault_kind(address):
    """near-arena: within NEAR of the arena (a frame or record overrun); wild: anywhere else (a
    garbage pointer, typically record state the seed case never set up); none: not a memory fault."""
    if address is None:
        return "none"
    return "near-arena" if ARENA - NEAR <= address < ARENA + ARENA_BYTES + NEAR else "wild"


def run(machine, recorder, args, memory, index):
    recorder.reads = set()
    recorder.fault = None
    try:
        return ("ok", machine.run(args, memory, index)), recorder.reads
    except (ValueError, shared.uc.UcError) as exc:
        pc = machine.cpu.reg_read(shared.rv.UC_RISCV_REG_PC)
        where = "" if recorder.fault is None else f" address {recorder.fault:#x} ({fault_kind(recorder.fault)})"
        return ("fault", f"{exc} at pc offset {pc - machine.entry:#x}{where}"), recorder.reads


class Fuzzer:
    def __init__(self, name, rust_object, work, rng):
        self.name, self.rng = name, rng
        code, error = V.build(work, name, None, candidate_object=Path(rust_object))
        if code:
            raise SystemExit(f"build failed ({code}): {error}")
        shared.MUTATIONS = {name: T.TARGETS[name][-1]}
        self.retail = V.Machine(work / "retail.elf", name)
        self.rust = V.Machine(work / "candidate.elf", name)
        self.retail_reads = Recorder(self.retail)
        self.rust_reads = Recorder(self.rust)
        self.seeds = []
        prototype = T.TARGETS[name][2]
        parameters = [] if prototype.strip() in ("", "void") else [p.strip() for p in prototype.split(",")]
        self.mutable_args = [i for i, p in enumerate(parameters) if "*" not in p]
        self.typed = FT.typed_fields(name)

        def recording_case(args, writes=()):
            args, memory = V.case(args, writes)
            ranges = sorted({(address - ARENA, address - ARENA + len(data)) for address, data in writes
                             if 0 <= address - ARENA < ARENA_BYTES})
            self.seeds.append((tuple(args), ranges))
            return args, memory

        # The family cases only: standing fuzzer-found cases are diffs on these and are not
        # built through case().
        self.cases = list(T._cases(name, ARENA, V.NVS, V.IC, recording_case))
        if len(self.cases) != len(self.seeds):
            raise SystemExit(f"{name}: its fixture does not build every case through case()")
        self.pointer_offsets = set()
        for (_, memory), (_, ranges) in zip(self.cases, self.seeds):
            self.pointer_offsets |= self.pointer_words(memory, ranges)

    @staticmethod
    def pointer_words(memory, ranges):
        """Aligned words in the written ranges whose value points into a mapped region."""
        # Values near the arena count too: a fixture may point just outside it on purpose, and a
        # byte flip in such a word would otherwise read as a near-arena overrun.
        mapped = ((ARENA - NEAR, ARENA + ARENA_BYTES + NEAR), (shared.CODE, shared.CODE + 0x20000),
                  (shared.STACK, shared.STACK + 0x4000))
        words = set()
        for start, end in ranges:
            for offset in range(start + (-start % 4), end - 3, 4):
                value = int.from_bytes(memory[offset:offset + 4], "little")
                if any(low <= value < high for low, high in mapped):
                    words.add(offset)
        return words

    def mutate(self, args, memory, ranges):
        """Return (args, memory, nulled): nulled is whether a pointer field was set to NULL."""
        args, memory = list(args), bytearray(memory)
        pointers = {offset for offset in self.pointer_offsets
                    if any(start <= offset and offset + 4 <= end for start, end in ranges)}
        excluded = {word + i for word in pointers for i in range(4)}
        excluded |= {field + i for field in self.typed for i in range(4)}
        writable = [offset for start, end in ranges for offset in range(start, min(end, ARENA_BYTES))
                    if offset not in excluded]
        nulled = False
        for _ in range(self.rng.choice((1, 1, 2, 3, 4, 8))):
            choice = self.rng.random()
            if self.typed and choice < 0.03:
                field = self.rng.choice(sorted(self.typed))
                memory[field:field + 4] = self.rng.choice(self.typed[field]).to_bytes(4, "little")
            elif pointers and choice < 0.05:
                word = self.rng.choice(sorted(pointers))
                memory[word:word + 4] = bytes(4)
                nulled = True
            elif writable and choice < 0.55:
                offset = self.rng.choice(writable)
                kind = self.rng.random()
                if kind < 0.4:
                    memory[offset] = self.rng.choice(INTERESTING_BYTES)
                elif kind < 0.7:
                    memory[offset] ^= 1 << self.rng.randrange(8)
                else:
                    memory[offset] = (memory[offset] + self.rng.choice((-2, -1, 1, 2))) & 0xff
            elif writable and choice < 0.7:
                # Copy a run of written bytes over another (repeated or shifted elements).
                source, target = self.rng.choice(writable), self.rng.choice(writable)
                length = self.rng.randrange(1, 17)
                for i in range(length):
                    if source + i in excluded or target + i in excluded or target + i >= ARENA_BYTES:
                        break
                    memory[target + i] = memory[source + i]
            elif self.mutable_args:
                slot = self.rng.choice(self.mutable_args)
                if slot >= len(args):
                    continue
                value = args[slot]
                if self.rng.random() < 0.5:
                    value = self.rng.choice(INTERESTING_WORDS)
                else:
                    value = (value + self.rng.choice((-64, -8, -2, -1, 1, 2, 8, 64))) & 0xffffffff
                args[slot] = value
        return tuple(args), bytes(memory), nulled

    def classify(self, args, memory, ranges, index):
        expected, retail_reads = run(self.retail, self.retail_reads, args, memory, index)
        actual, rust_reads = run(self.rust, self.rust_reads, args, memory, index)
        written = set()
        for start, end in ranges:
            written.update(range(start, end))
        if actual[0] == "fault" and expected[0] == "fault":
            kind = FT.matched_class(self.retail_reads.fault, fixture_regions(), ARENA, ARENA_BYTES)
            return kind, {"retail": expected[1], "rust": actual[1]}
        if actual[0] == "fault":
            return "rust-fault", {"rust": actual[1]}
        if expected[0] == "fault":
            return "retail-fault", {"retail": expected[1]}
        if expected[1] != actual[1]:
            return "differs", {"return_equal": expected[1][0] == actual[1][0]}
        extra = rust_reads - retail_reads - written
        if extra:
            return "rust-extra-read", {"bytes": len(extra), "first": hex(min(extra))}
        stray = retail_reads - written
        if stray:
            return "stray-read", {"bytes": len(stray), "first": hex(min(stray))}
        return None, None

    def fuzz(self, seconds, limit):
        scopes = ("frame", "null-pointer", "arguments")
        findings = {scope: {kind: [] for kind in CLASSES} for scope in scopes}
        counts = {scope: {kind: 0 for kind in CLASSES} for scope in scopes}
        baseline = {kind: 0 for kind in CLASSES}
        # The unmutated fixture first: its stray reads are the fixture's own background use.
        for index, ((args, memory), (_, ranges)) in enumerate(zip(self.cases, self.seeds)):
            kind, _ = self.classify(args, memory, ranges, index)
            if kind:
                baseline[kind] += 1
        executions, deadline = 0, time.monotonic() + seconds
        while time.monotonic() < deadline:
            seed = self.rng.randrange(len(self.cases))
            (args, memory), (_, ranges) = self.cases[seed], self.seeds[seed]
            mutated_args, memory, nulled = self.mutate(args, memory, ranges)
            scope = ("arguments" if tuple(mutated_args) != tuple(args) else
                     "null-pointer" if nulled else "frame")
            args = mutated_args
            executions += 1
            kind, detail = self.classify(args, memory, ranges, seed)
            if not kind:
                continue
            counts[scope][kind] += 1
            if len(findings[scope][kind]) < limit:
                diff = [(offset, memory[offset]) for start, end in ranges for offset in range(start, end)
                        if memory[offset] != self.cases[seed][1][offset]]
                findings[scope][kind].append({"seed_case": seed, "args": [hex(a) for a in args],
                                       "arena_changes": [[hex(o), hex(v)] for o, v in diff],
                                       "detail": detail})
        return {"executions": executions, "seed_cases": len(self.cases), "fixture_baseline": baseline,
                "counts": counts, "examples": findings}


def main():
    V.shared.reexec = None
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("name", choices=sorted(T.TARGETS))
    parser.add_argument("rust_object", type=Path, help="the exact graded Rust object (build-object.py output)")
    parser.add_argument("--seconds", type=float, default=60)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--examples", type=int, default=20, help="inputs kept per class")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as work:
        fuzzer = Fuzzer(args.name, args.rust_object, Path(work), random.Random(args.seed))
        report = fuzzer.fuzz(args.seconds, args.examples)
    report.update(schema="c3-rust-fuzz/1", name=args.name, seed=args.seed, seconds=args.seconds,
                  rust_object=str(args.rust_object))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=1) + "\n")
    for scope, counts in report["counts"].items():
        print(f"{args.name} [{scope}]: " + ", ".join(f"{kind} {counts[kind]}" for kind in CLASSES))
    print(f"{args.name}: {report['executions']} inputs; fixture baseline {report['fixture_baseline']}")


if __name__ == "__main__":
    main()
