#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Search for wave58 (libopenthread_br.a) fixture cases that reach both outcomes of retail branches.

Runs only the pinned retail body (never a candidate) in the same Unicorn machine the
verifier uses. Starting from the family's generic cases, it mutates arguments, arena
words, the 0x410000-region words and per-callback return scripts, guided by the operand
values seen at each one-sided conditional branch (input-to-state substitution). A case is
kept when it adds a retail branch edge; the kept set is reduced to a greedy cover and
written as wave58_cases.json entries (seed index, args, writes, high, script).

    python3 -B oracle/rv32/w58_fuzz.py NAME [--seconds 60] --output local/w58fuzz/NAME.json
"""
import argparse
import importlib.util
import json
import random
import struct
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
import wave58_callbacks as w58  # noqa: E402
from targets import TARGETS  # noqa: E402
import targets as T  # noqa: E402

ARENA = shared.ARENA
AB = shared.ARENA_BYTES
HB, HN = w58.HIGH_BASE, w58.HIGH_BYTES
rv = shared.rv


def u32(b, o):
    return struct.unpack_from("<I", b, o)[0]


class Input:
    __slots__ = ("seed", "args", "arena", "high", "script")

    def __init__(self, seed, args, arena, high, script):
        self.seed, self.args, self.arena, self.high, self.script = seed, list(args), bytearray(arena), dict(high), {k: list(v) for k, v in script.items()}

    def copy(self):
        return Input(self.seed, self.args, self.arena, self.high, self.script)


class Fuzzer:
    def __init__(self, name, work, rng):
        self.name, self.rng = name, rng
        code, err = V.build(work, name, None)
        if code:
            raise SystemExit(f"build failed: {err}")
        shared.MUTATIONS = {name: TARGETS[name][-1]}
        elf = work / "retail.elf"
        self.m = V.Machine(elf, name, track=True)
        self.mutant = V.Machine(elf, name, mutate=True)
        self.pcs = sorted(self.m.edges)
        from elftools.elf.elffile import ELFFile
        with open(elf, "rb") as fh:
            self.rodata = [(sec["sh_addr"], sec["sh_addr"] + sec["sh_size"]) for sec in ELFFile(fh).iter_sections()
                           if sec.name.startswith(".rodata") or sec.name.startswith(".w58_")]
        self.cmp = {}
        self.cur_cmp = {}
        for pc in self.pcs:
            self.m.cpu.hook_add(shared.uc.UC_HOOK_CODE, self._on_branch, begin=pc, end=pc)
        self.snap = None
        self.m.cpu.hook_add(shared.uc.UC_HOOK_CODE, self._on_entry, begin=self.m.entry, end=self.m.entry)
        # A data read inside the linked image (text/rodata of retail) differs between the
        # retail and candidate images, so a case that makes one is not a valid fixture.
        self.bad = False
        self.m.cpu.hook_add(shared.uc.UC_HOOK_MEM_READ, self._on_image_read, begin=0x10000, end=0x2afff)
        # Generic seeds and the existing extra cases.
        generic = []
        self.base_cases = []
        orig_case = V.case

        def rec_case(args, writes=()):
            return orig_case(args, writes)
        all_cases = list(T.cases(name, ARENA, V.NVS, V.IC, rec_case))
        ngen = 12
        self.generic_mem = [m[:AB] for _, m in all_cases[:ngen]]
        self.existing = all_cases
        self.n_existing = len(all_cases)
        bufs = [ARENA + 0x2800 + i * 0x180 for i in range(6)]
        hi = [ARENA + off for _, (secs, off, sz) in w58.LAYOUT.items() if off >= 0x4000]
        self.ptrs = ([b + o for b in bufs for o in (0, 0, 0, 4, 8, 0x10, 0x20, 0x40, 0x80)]
                     + [ARENA + 0x2400, ARENA + 0x2600] + hi
                     + [w58.ENV_BUF + k * 0x400 for k in range(8)] + [w58.ENV_BUF + 0x800 + k * 0x100 for k in range(4)])
        self.globals = [ARENA + off for _, (secs, off, sz) in w58.LAYOUT.items() if secs and off < 0x4000 and sz == 4]
        self.small = [0, 0, 0, 1, 1, 2, 3, 4, 5, 6, 7, 8, 16, 17, 32, 40, 58, 64, 0x80, 0x86, 0x87, 0x88, 0x8f, 0x9b,
                      255, 0x100, 0x2c, 0x3a, 0x11, 0x06, 0x29, 0x0a, 547, 546, 0x7fffffff,
                      0x80000000, 0xffffffff, 0xfffffffe, 0x1000, 1280, 1500, 0xfe80, 0xff02, 0x64ff9b00, 0x0000ff64]

    def _on_image_read(self, cpu, access, address, size, value, _):
        if not self.rodata_ok(address):
            self.bad = True

    def rodata_ok(self, address):
        return any(lo <= address < hi for lo, hi in self.rodata)

    def _on_entry(self, cpu, address, size, _):
        if self.snap is None:
            self.snap = bytes(cpu.mem_read(HB, HN))

    def _on_branch(self, cpu, address, size, _):
        ins = int.from_bytes(cpu.mem_read(address, 4), "little")
        if ins & 3 != 3:
            a = cpu.reg_read(rv.UC_RISCV_REG_X0 + (((ins >> 7) & 7) + 8))
            b = 0
            f3 = (ins >> 13) & 7
        else:
            a = cpu.reg_read(rv.UC_RISCV_REG_X0 + ((ins >> 15) & 31)) if (ins >> 15) & 31 else 0
            b = cpu.reg_read(rv.UC_RISCV_REG_X0 + ((ins >> 20) & 31)) if (ins >> 20) & 31 else 0
            f3 = (ins >> 12) & 7
        lst = self.cur_cmp.setdefault(address, [])
        if len(lst) < 6 and (a, b) not in lst:
            lst.append((a, b))

    def memory(self, inp):
        high = [[a, struct.pack("<I", v).hex()] for a, v in sorted(inp.high.items())]
        return bytes(inp.arena) + w58.encode_ext(high, inp.script)

    def run(self, inp, index):
        """Run retail; return (edge set, cmp dict, calls) or None if retail faults."""
        before = {pc: set(e) for pc, e in self.m.edges.items()}
        for e in self.m.edges.values():
            e.clear()
        self.cur_cmp = {}
        self.snap = None
        self.bad = False
        try:
            _, _, calls = self.m.run(tuple(inp.args), self.memory(inp), index)
            ok = True
        except (ValueError, shared.uc.UcError):
            ok = False
        got = {(pc, t) for pc, e in self.m.edges.items() for t in e}
        for pc, e in self.m.edges.items():
            e.clear()
            e.update(before[pc])
        if not ok or self.bad:
            return None
        return got, self.cur_cmp, calls, self.snap

    def pick(self, pool):
        return self.rng.choice(pool)

    def value(self):
        r = self.rng.random()
        if r < 0.45:
            return self.pick(self.ptrs)
        if r < 0.9:
            return self.pick(self.small)
        return self.rng.getrandbits(32)

    def mutate(self, inp, calls):
        rng = self.rng
        for _ in range(rng.choice((1, 1, 2, 3, 4, 6))):
            op = rng.random()
            if op < 0.35:
                region = rng.random()
                if region < 0.25:
                    off = 0x1200 + rng.randrange(0x90) // 4 * 4
                elif region < 0.35:
                    off = 0x2400 + rng.randrange(0x400) // 4 * 4
                elif region < 0.4:
                    off = 0x980
                else:
                    off = 0x2800 + rng.randrange(0x900) // 4 * 4
                if rng.random() < 0.3:
                    inp.arena[off + rng.randrange(4)] = rng.choice((0, 1, 2, 3, 0xff, 0x80, 0x3a, 0x86, 0x87, 0x88, 0x60, 0x11, 0x06, rng.getrandbits(8)))
                elif rng.random() < 0.2:
                    struct.pack_into("<H", inp.arena, off, rng.choice((0, 1, 2, 0xffff, 547, 546, 0x86dd, 0xdd86, 0x0800, rng.getrandbits(16))))
                else:
                    struct.pack_into("<I", inp.arena, off, self.value() & 0xffffffff)
            elif op < 0.55:
                objs = [(ARENA + off, sz) for _, (secs, off, sz) in w58.LAYOUT.items() if off >= 0x4000]
                objs += [(w58.ENV_BUF + k * 0x100, 0x100) for k in range(0x20)]
                base, size = rng.choice(objs)
                a = base + rng.randrange(min(size, 0x40) if rng.random() < 0.5 else size) // 4 * 4
                inp.high[a] = self.value() & 0xffffffff
            elif op < 0.65 and inp.args:
                i = rng.randrange(len(inp.args))
                inp.args[i] = self.value() & 0xffffffff
            else:
                names = [c[0] for c in calls if isinstance(c, tuple) and c and isinstance(c[0], str)]
                if not names:
                    continue
                cb = rng.choice(names)
                n = sum(1 for x in names if x == cb)
                k = rng.randrange(n) if n else 0
                seq = inp.script.get(cb, [])
                cur = [u32(inp.arena, 0x980)] * n
                for i, v in enumerate(seq[:n]):
                    cur[i] = v
                cur[k] = self.value() & 0xffffffff
                if rng.random() < 0.25:
                    regs = [i for i, x in enumerate(next(c for c in calls if isinstance(c, tuple) and c and c[0] == cb)[1:5])
                            if x == "SP" or (isinstance(x, int) and (ARENA <= x < ARENA + AB or HB <= x < HB + HN))]
                    if rng.random() < 0.3 or not regs:
                        target = rng.choice(self.globals)
                        data = struct.pack("<I", rng.choice((0, 0, self.value() & 0xffffffff))).hex()
                    else:
                        target = rng.choice(regs)
                        data = b"".join(struct.pack("<I", self.value() & 0xffffffff) for _ in range(rng.choice((1, 2, 4, 5, 8)))).hex()
                    cur[k] = [cur[k], target, data]
                if rng.random() < 0.3:
                    cur = [self.value() & 0xffffffff for _ in range(n)]
                inp.script[cb] = cur
        return inp

    def i2s(self, inp, pairs, calls):
        rng = self.rng
        a, b = rng.choice(pairs)
        if rng.random() < 0.5:
            a, b = b, a
        repl = rng.choice((b, b, b + 1, b - 1, (b ^ 1), 0 if a else self.pick(self.ptrs))) & 0xffffffff
        hits = []
        for i, v in enumerate(inp.args):
            if v == a:
                hits.append(("arg", i))
        for cb, seq in inp.script.items():
            for i, v in enumerate(seq):
                if isinstance(v, int) and v == a:
                    hits.append(("script", cb, i))
        packs = []
        if a <= 0xff:
            packs.append(("B", 1))
        if a <= 0xffff:
            packs.append(("<H", 2))
            packs.append((">H", 2))
        packs.append(("<I", 4))
        packs.append((">I", 4))
        for fmt, w in packs:
            try:
                pat = struct.pack(fmt, a)
            except struct.error:
                continue
            start = 0
            found = 0
            while found < 64:
                j = inp.arena.find(pat, start)
                if j < 0:
                    break
                hits.append(("arena", j, fmt))
                found += 1
                start = j + 1
            if self.snap is not None and w == 4 and fmt == "<I":
                j = self.snap.find(pat)
                cnt = 0
                while j >= 0 and cnt < 32:
                    if j % 4 == 0:
                        hits.append(("high", HB + j))
                    cnt += 1
                    j = self.snap.find(pat, j + 1)
        # Default callback return value lives at RET_SLOT; a callback with no script returning `a`.
        names = [c[0] for c in calls if isinstance(c, tuple) and c and isinstance(c[0], str)]
        if names and u32(inp.arena, 0x980) == a:
            for cb in set(names):
                hits.append(("cbdefault", cb, sum(1 for x in names if x == cb)))
        if not hits:
            return None
        for _ in range(rng.choice((1, 1, 2))):
            h = rng.choice(hits)
            if h[0] == "arg":
                inp.args[h[1]] = repl
            elif h[0] == "script":
                if h[2] < len(inp.script.get(h[1], ())):
                    inp.script[h[1]][h[2]] = repl
            elif h[0] == "arena":
                fmt = h[2]
                w = struct.calcsize(fmt)
                mask = (1 << (8 * w)) - 1
                struct.pack_into(fmt, inp.arena, h[1], repl & mask)
            elif h[0] == "high":
                inp.high[h[1]] = repl
            else:
                n = h[2]
                cur = [u32(inp.arena, 0x980)] * n
                cur[rng.randrange(n)] = repl
                inp.script[h[1]] = cur
        return inp

    def search(self, seconds, max_execs):
        rng = self.rng
        corpus = []  # (Input, edges, cmp, calls)
        covered = set()
        idx = self.n_existing
        for i, (args, mem) in enumerate(self.existing):
            seed = i if i < 12 else 0
            ext = w58.decode_ext(mem[AB:]) if len(mem) > AB else {"high": [], "script": {}}
            high = {}
            for a, h in ext["high"]:
                data = bytes.fromhex(h)
                for k in range(0, len(data), 4):
                    high[a + k] = u32(data.ljust(4, b"\0"), k)
            inp = Input(seed, list(args) + [0] * (8 - len(args)), mem[:AB], high, ext["script"])
            inp.args = list(args)
            r = self.run(inp, i)
            if r is None:
                continue
            covered |= r[0]
            corpus.append((inp, r[0], r[1], r[2], r[3], i < 12 or True, i))
        self.baseline_edges = set(covered)
        nargs = len(self.existing[0][0]) if self.existing else 0
        kept = []
        t0 = time.time()
        execs = 0
        while time.time() - t0 < seconds and execs < max_execs:
            if all(len({t for (p, t) in covered if p == pc}) == 2 for pc in self.pcs):
                break
            execs += 1
            one_sided = [pc for pc in self.pcs if len({t for (p, t) in covered if p == pc}) == 1]
            parent = None
            inp = None
            if one_sided and rng.random() < 0.6:
                pc = rng.choice(one_sided)
                cands = [c for c in corpus if pc in c[2]]
                if cands:
                    parent = rng.choice(cands)
                    self.snap = parent[4]
                    inp = self.i2s(parent[0].copy(), parent[2][pc], parent[3])
            if inp is None:
                parent = rng.choice(corpus[-40:] if rng.random() < 0.5 else corpus)
                inp = self.mutate(parent[0].copy(), parent[3])
            r = self.run(inp, idx)
            if r is None:
                continue
            new = r[0] - covered
            if new:
                covered |= r[0]
                entry = (inp, r[0], r[1], r[2], r[3], False, idx)
                corpus.append(entry)
                kept.append(entry)
        # Greedy cover of edges the generic/existing cases miss, using only new cases.
        need = covered - self.baseline_edges
        chosen = []
        while need:
            best = max(kept, key=lambda c: len(c[1] & need))
            gain = best[1] & need
            if not gain:
                break
            chosen.append(best)
            need -= gain
        missing = [hex(pc - self.m.entry) for pc in self.pcs if len({t for (p, t) in covered if p == pc}) != 2]
        return chosen, missing, execs

    def encode(self, inp):
        base = self.generic_mem[inp.seed]
        writes = []
        i = 0
        arena = inp.arena
        while i < AB:
            if arena[i] != base[i]:
                j = i
                while j < AB and (arena[j] != base[j] or (j + 1 < AB and arena[j + 1] != base[j + 1])):
                    j += 1
                writes.append([ARENA + i, bytes(arena[i:j]).hex()])
                i = j
            else:
                i += 1
        high = [[a, struct.pack("<I", v).hex()] for a, v in sorted(inp.high.items())]
        return {"seed": inp.seed, "args": [a & 0xffffffff for a in inp.args], "writes": writes, "high": high, "script": inp.script}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--seconds", type=float, default=60)
    ap.add_argument("--execs", type=int, default=200000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    rng = random.Random(args.seed)
    with tempfile.TemporaryDirectory() as work:
        fz = Fuzzer(args.name, Path(work), rng)
        chosen, missing, execs = fz.search(args.seconds, args.execs)
        out = {"name": args.name, "execs": execs, "missing": missing,
               "cases": [fz.encode(c[0]) for c in chosen]}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(out, indent=1) + "\n")
    print(args.name, "execs", execs, "new cases", len(out["cases"]), "missing", missing)


if __name__ == "__main__":
    main()
