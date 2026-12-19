#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""Search for extra libsmartconfig (wave49) fixture cases that reach unreached retail branch outcomes.

The libmesh case search (mesh_cases.py) applied to the smartconfig frame decoders.
The wave49 fixture gives every body twelve generic cases (decoder globals pointing at
filled buffers), which reach almost none of the ESP-Touch / AirKiss decoder branches.
This runs the pinned retail body under the verifier's Machine and mutates only the
arena bytes, argument registers and callback return slots that a run actually reads:
decoder state (pTouchGlob, pAkDiret, pAkTrans, pETGuideGlob, psni_info and the
structures they point at), the promiscuous-packet buffer and its 802.11 header, and
callback results. A case is kept only when retail returns cleanly and reaches a branch
outcome no earlier case reached; comparison operands seen at each branch are fed back
as mutation values. The OS adapter pointer and jump table, the NVS pointer and the
sc_fp function-pointer table are never mutated (that would re-point callbacks).
Values that fall in the linked image's code/rodata range are never written, so a case
never makes the body read image layout (which differs between retail and candidate).

Accepted cases are written to sc_cases/<name>.json as sparse diffs against one of the
base cases; targets.py appends them after the base cases, in order, so the verifier
replays exactly the searched sequence (the malloc bump pointer carries across cases).
The retail body alone chooses cases; the candidate is run only to report divergences.

  uv run --script oracle/rv32/sc_cases.py NAME --source FILE.c [--seconds S] [--write]
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import case_search as M  # noqa: E402
import wave49_callbacks  # noqa: E402

OUT = HERE / "sc_cases"
CODE_LO, CODE_HI = 0x10000, 0x2B000


def protected(name):
    # g_wifi_nvs and g_osi_funcs_p pointers, the OS adapter table, the sc_fp table.
    # The pinned retail const objects linked into arena slots (wave49_callbacks.RODATA).
    ro = [(wave49_callbacks.LAYOUT[n][1], wave49_callbacks.LAYOUT[n][1] + max(len(b), wave49_callbacks.LAYOUT[n][2]))
          for n, b in wave49_callbacks.RODATA.items()]
    # The OSI allocator window (wave49_callbacks.ALLOC_BASE..ALLOC_END) is never written.
    alloc = [(wave49_callbacks.ALLOC_BASE, wave49_callbacks.ALLOC_END)]
    return [(0x810, 0x814), (0x840, 0x844), (0x2500, 0x2700), (0x37c0, 0x3800)] + ro + alloc


class SmartconfigConfig(M.ArchiveConfig):
    """libsmartconfig search domain for the archive-agnostic case-search engine."""

    label = "libsmartconfig"
    families = ("wave49",)
    directory = "sc_cases"
    generator = "sc_cases.py"
    state_prefixes = ("_w49",)

    def held(self, name):
        return M.T._W49_HELD.get(name, ())

    def callbacks(self, name):
        return wave49_callbacks

    def protected(self, name, base):
        return protected(name)

    def called_slots(self, machine, cb):
        return sorted({cb.RET_MAP[c[0]] for c in machine.band_calls
                       if isinstance(c, tuple) and c and c[0] in cb.RET_MAP})



class Searcher(M.Searcher):
    """mesh_cases.Searcher that also keeps, per run, the operand pairs seen at each branch."""

    def __init__(self, elf, name, cand_elf=None):
        self.pairs = {}
        self.fault = None
        super().__init__(elf, name, SmartconfigConfig(), cand_elf)
        self.forbidden = self.cfg.forbidden(name)
        self.ov_guard = set()
        self.m.cpu.hook_add(M.uc.UC_HOOK_MEM_UNMAPPED, self._unmapped)
        # memcmp/strncmp operands (CmpLog for byte strings): the 0/non-0 result
        # branch is reached by copying one operand's bytes over the other.
        from elftools.elf.elffile import ELFFile
        self.memcmps = []
        with open(elf, "rb") as fh:
            tab = ELFFile(fh).get_section_by_name(".symtab")
            for fn in ("memcmp", "strncmp", "bcmp"):
                sym = tab.get_symbol_by_name(fn)
                if sym and sym[0]["st_shndx"] != "SHN_UNDEF":
                    addr = sym[0]["st_value"]
                    self.m.cpu.hook_add(M.uc.UC_HOOK_CODE, self._memcmp, begin=addr, end=addr)

    def _memcmp(self, cpu, address, size, _):
        if len(self.memcmps) < 16:
            regs = [cpu.reg_read(M.rv.UC_RISCV_REG_A0 + i) for i in range(3)]
            self.memcmps.append(tuple(regs))

    def _unmapped(self, cpu, access, address, size, value, _):
        self.fault = address
        return False

    def _cmp(self, cpu, address, size, _):
        r1, r2 = self.branch_ops[address]
        x = cpu.reg_read(M.rv.UC_RISCV_REG_X0 + r1) if r1 else 0
        y = cpu.reg_read(M.rv.UC_RISCV_REG_X0 + r2) if r2 else 0
        self.cmpvals.add(x & 0xffffffff)
        self.cmpvals.add(y & 0xffffffff)
        lst = self.pairs.setdefault(address, [])
        if len(lst) < 8 and (x, y) not in lst:
            lst.append((x, y))

    def try_case(self, args, memory, index):
        self.pairs = {}
        self.memcmps = []
        self.fault = None
        return super().try_case(args, memory, index)

    def repaired(self, rng, args, memory, index, bufs, guard, tries=4):
        """Run a case; when retail faults on an unmapped address near an argument or an arena
        word the run read, make that value a pointer to a fixture buffer and retry. This is
        how pointer arguments and pointer fields of the decoder state get their buffers."""
        for _ in range(tries):
            got = self.try_case(args, memory, index)
            if got is not None or self.fault is None:
                return got, args, memory
            fa = self.fault
            sites = [("arg", i) for i, v in enumerate(args) if 0 <= (fa - v) & 0xffffffff < 0x800]
            mem = bytearray(memory)
            for a, n in self.reads.items():
                off = a - M.ARENA
                if n != 4 or off & 3 or off + 4 > M.ARENA_BYTES or guarded(off, 4, guard):
                    continue
                v = int.from_bytes(mem[off:off + 4], "little")
                if 0 <= (fa - v) & 0xffffffff < 0x800:
                    sites.append(("mem", off))
            if not sites:
                return None, args, memory
            site = rng.choice(sites)
            p = rng.choice(bufs)
            if site[0] == "arg":
                args = tuple(p if i == site[1] else v for i, v in enumerate(args))
            else:
                mem[site[1]:site[1] + 4] = p.to_bytes(4, "little")
                memory = bytes(mem)
        return None, args, memory


def guarded(off, n, guard):
    return any(lo <= off + k < hi for lo, hi in guard for k in range(n))


def i2s(rng, args, memory, reads, called, pairs, guard):
    """Input-to-state step: make one operand of a one-sided branch equal (or adjacent) to the
    other by rewriting the argument / arena bytes / callback slot that held it, or by moving a
    read value by the operands' difference (for operands computed from an input)."""
    x, y = rng.choice(pairs)
    if rng.random() < 0.5:
        x, y = y, x
    x &= 0xffffffff
    y &= 0xffffffff
    target = (y + rng.choice((0, 0, 0, 1, -1))) & 0xffffffff
    delta = (target - x) & 0xffffffff
    mem = bytearray(memory)
    args = list(args)
    sites = []
    for i, v in enumerate(args):
        if v & 0xffffffff == x:
            sites.append(("arg", i, target))
        sites.append(("argd", i, (v + delta) & 0xffffffff))
    for a, n in reads.items():
        off = a - M.ARENA
        if off < 0 or off + n > M.ARENA_BYTES or guarded(off, n, guard):
            continue
        cur = int.from_bytes(mem[off:off + n], "little")
        mask = (1 << (8 * n)) - 1
        if cur == x & mask:
            sites.append(("mem", off, n, target & mask))
        if n > 1 and int.from_bytes(mem[off:off + n], "big") == x & mask:
            sites.append(("memb", off, n, target & mask))
        sites.append(("memd", off, n, (cur + delta) & mask))
    for slot in called:
        off = slot - M.ARENA
        sites.append(("mem", off, 4, target))
    exact = [t for t in sites if t[0] in ("arg", "mem", "memb")]
    pool = exact if exact and rng.random() < 0.8 else sites
    if not pool:
        return None
    for _ in range(rng.choice((1, 1, 1, 2))):
        site = rng.choice(pool)
        if site[0] in ("arg", "argd"):
            v = site[2]
            if CODE_LO <= v < CODE_HI:
                continue
            args[site[1]] = v
        else:
            _, off, n, v = site
            if n == 4 and CODE_LO <= v < CODE_HI:
                continue
            mem[off:off + n] = v.to_bytes(n, "big" if site[0] == "memb" else "little")
    return tuple(args), bytes(mem)


def equalize(rng, args, memory, memcmps, guard):
    """Make one recorded memcmp's operands equal (or differ in one byte)."""
    if not memcmps:
        return None
    p, q, n = rng.choice(memcmps)
    n = min(n, 64)
    if rng.random() < 0.5:
        p, q = q, p
    mem = bytearray(memory)
    off = p - M.ARENA
    if off < 0 or off + n > M.ARENA_BYTES or guarded(off, n, guard):
        p, q = q, p
        off = p - M.ARENA
        if off < 0 or off + n > M.ARENA_BYTES or guarded(off, n, guard):
            return None
    qo = q - M.ARENA
    if 0 <= qo and qo + n <= M.ARENA_BYTES:
        src = bytes(memory[qo:qo + n])
    else:
        return None  # the other operand is image data; skip rather than read layout
    mem[off:off + n] = src
    if rng.random() < 0.25 and n:
        k = rng.randrange(n)
        mem[off + k] ^= 1 << rng.randrange(8)
    return tuple(args), bytes(mem)


# Targets whose search credits only in-domain outcomes (C3 snowball 07, coordinator 2026-12-19): a
# case targets._w49_stub_domain labels beyond domain (an out-of-table stub result, a band-mode word
# other than 1, a set g_change_ap) is run but never credited or kept, and a labelled base case's
# in-domain twin seeds the corpus instead. Opt-in, so every other pinned pool regenerates unchanged.
SCREENED = frozenset({"sc_get_ssid_passwd"})


class _Screen:
    def __init__(self, name):
        import domain_label
        self._reason = domain_label.reason_of
        self._name = name

    def _label(self):
        return M.T._w49_stub_domain(self._name, M.ARENA)

    def beyond(self, args, memory):
        _, labelled = self._label()((tuple(args), M.T.CaseMemory(bytes(memory))))
        return bool(self._reason(labelled))

    def twin(self, args, memory):
        lab = self._label()
        lab((tuple(args), M.T.CaseMemory(bytes(memory))))
        if not lab.twins:          # labelled by an earlier rule, which adds no twin
            return None
        targs, tmem = lab.twins[0]
        return tuple(targs), bytes(tmem)


def screen_for(name):
    return _Screen(name) if name in SCREENED else None


def search(name, source, seconds, seed, resume=None, iterations=None, target=None):
    import random
    import tempfile
    import time
    rng = random.Random(seed)
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        code, error = M.V.build(work, name, Path(source) if source else None)
        if code:
            raise SystemExit(f"build failed: {error}")
        s = Searcher(work / "retail.elf", name, work / "candidate.elf" if source else None)
        base = list(M.T.cases(name, M.ARENA, M.V.NVS, M.V.IC, M.V.case, mesh_base_only=True))
        # The shared mutate() reads these; case_search.py's own driver sets them from the config the
        # same way (SmartconfigConfig keeps ArchiveConfig's defaults: no fixed arguments, no NULL words).
        s.fixed_args = s.cfg.fixed_args(name, base)
        s.null_words = s.cfg.nullable(name, base)
        s.forbidden = s.cfg.forbidden(name)
        cb = wave49_callbacks
        slots = lambda: sorted({cb.RET_MAP[c[0]] for c in s.m.band_calls if isinstance(c, tuple) and c and c[0] in cb.RET_MAP})
        corpus, divergences, accepted = [], [], []
        index = 0
        held = set(s.cfg.held(name))   # base cases the verifier holds out of grading: not run, not counted
        screen = screen_for(name)
        twins = []
        for bi, (args, memory) in enumerate(base):
            if bi in held:
                continue
            got = s.try_case(args, memory, index)
            if got is None:
                raise SystemExit(f"base case {bi} fails on retail")
            d = s.commit_candidate(args, memory, index, got[3]) if s.cand else None
            if d:
                divergences.append(dict(case=index, diagnostic=d))
            if screen is not None and screen.beyond(args, memory):
                # Run as the verifier does (its allocator state carries), but its outcomes do not
                # count there, so they do not count here; its in-domain twin seeds the corpus.
                s.m.edges = got[1]
                twin = screen.twin(args, memory)
                if twin is not None:
                    twins.append((bi, *twin))
            else:
                corpus.append((bi, args, memory, dict(s.reads), slots(), dict(s.pairs), list(s.memcmps)))
            index += 1
        for bi, args, memory in twins:
            # The verifier runs the twins after every other case; credit their outcomes now and
            # leave the machine state as it was.
            got = s.try_case(args, memory, index)
            if got is None:
                raise SystemExit(f"in-domain twin of base case {bi} fails on retail")
            s.restore(s.m, got[2])
            corpus.append((bi, args, memory, dict(s.reads), slots(), dict(s.pairs), list(s.memcmps)))
        total = len(s.m.edges)
        start_both = sum(len(e) == 2 for e in s.m.edges.values())
        stored = []
        if resume is not None and resume.is_file():
            stored = json.loads(resume.read_text())["cases"]
        for entry in stored:
            memory = bytearray(base[entry["base"]][1])
            for offset, data in entry["diff"]:
                chunk = bytes.fromhex(data)
                memory[offset:offset + len(chunk)] = chunk
            args, memory = tuple(entry["args"]), bytes(memory)
            got = s.try_case(args, memory, index)
            if got is None:
                raise SystemExit(f"stored case {index} fails on retail")
            d = s.commit_candidate(args, memory, index, got[3]) if s.cand else None
            if d:
                divergences.append(dict(case=index, diagnostic=d))
            corpus.append((entry["base"], args, memory, dict(s.reads), slots(), dict(s.pairs), list(s.memcmps)))
            accepted.append(entry)
            index += 1
        bufs = [M.ARENA + 0x2800 + i * 0x180 for i in range(6)]
        nargs = len(base[0][0])
        guard = protected(name)
        t0 = time.monotonic()
        it = 0
        # Why the search ended: iterations (the budget), complete, target (calibration only) or time.
        # An --iterations budget makes the pool independent of host speed (oracle/case-manifest.json).
        stop = "time"
        while True:
            if all(len(e) == 2 for e in s.m.edges.values()):
                stop = "complete"
                break
            if target is not None and target <= {pc - s.m.entry for pc, e in s.m.edges.items() if len(e) == 2}:
                stop = "target"
                break
            if iterations is not None and it >= iterations:
                stop = "iterations"
                break
            if time.monotonic() - t0 >= seconds:
                stop = "time"
                break
            it += 1
            one_sided = [pc for pc, e in s.m.edges.items() if len(e) == 1]
            mutated = None
            if one_sided and rng.random() < 0.7:
                pc = rng.choice(one_sided)
                holders = [c for c in corpus if pc in c[5]]
                if holders:
                    bi, args, memory, reads, called, pairs, cmps = rng.choice(holders[-20:] if rng.random() < 0.5 else holders)
                    mutated = i2s(rng, args, memory, reads, called, pairs[pc], guard)
            if mutated is None:
                pick = corpus[-1 - min(int(rng.expovariate(0.15)), len(corpus) - 1)] if rng.random() < 0.6 else rng.choice(corpus)
                bi, args, memory, reads, called, pairs, cmps = pick
                if cmps and rng.random() < 0.2:
                    mutated = equalize(rng, args, memory, cmps, guard)
                if mutated is None:
                    mutated = M.mutate(rng, s, memory, args, reads, called, nargs, bufs, guard)
            args2, mem2 = mutated
            got, args2, mem2 = s.repaired(rng, args2, mem2, index, bufs, guard)
            if got is None:
                continue
            new, before, saved, result = got
            if screen is not None and new and screen.beyond(args2, mem2):
                s.m.edges = before      # labelled beyond domain at grading: never credited or kept
                new = 0
            if not new:
                s.restore(s.m, saved)
                continue
            corpus.append((bi, args2, mem2, {**reads, **s.reads}, slots(), dict(s.pairs), list(s.memcmps)))
            d = s.commit_candidate(args2, mem2, index, result) if s.cand else None
            if d:
                divergences.append(dict(case=index, diagnostic=d))
            accepted.append(dict(base=bi, args=list(args2), diff=M.diff(base[bi][1], mem2)))
            index += 1
        both = sum(len(e) == 2 for e in s.m.edges.values())
        unreached = sorted(hex(pc - s.m.entry) for pc, e in s.m.edges.items() if len(e) != 2)
        return dict(function=name, total=total, both_before=start_both, both_after=both,
                    cases=accepted, unreached=unreached, divergences=divergences,
                    iterations=it, seconds=round(time.monotonic() - t0, 1), stop=stop)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("name", choices=[n for n, t in M.TARGETS.items() if t[3] == "wave49"])
    p.add_argument("--source")
    p.add_argument("--seconds", type=float, default=300)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--iterations", type=int, help="iteration budget: the pool then does not depend on host speed")
    p.add_argument("--require-iteration-bound", action="store_true",
                   help="fail (exit 2, write no pool) if the --seconds cap ends the search first")
    p.add_argument("--until-covered", help="calibration only: stop once these offsets (comma-separated hex) "
                                           "are reached both ways, and report the iteration count")
    p.add_argument("--summary", type=Path, help="write the run summary (JSON) here")
    p.add_argument("--out", type=Path, default=OUT, help="pool directory (default: sc_cases/ beside this script)")
    p.add_argument("--resume", action="store_true", help="replay sc_cases/<name>.json first and append to it")
    p.add_argument("--divergences", type=Path)
    p.add_argument("--replay", action="store_true", help="only re-run the stored cases and report divergences")
    p.add_argument("--write", action="store_true")
    a = p.parse_args()
    target = {int(x, 16) for x in a.until_covered.split(",") if x} if a.until_covered else None
    r = search(a.name, a.source, 0 if a.replay else a.seconds, a.seed, (OUT / f"{a.name}.json") if (a.resume or a.replay) else None,
               0 if a.replay else a.iterations, target)
    summary = {k: v for k, v in r.items() if k != "cases"}
    summary["new_cases"] = len(r["cases"])
    summary["divergences"] = len(r["divergences"])
    print(json.dumps(summary))
    if a.summary:
        a.summary.write_text(json.dumps(summary) + "\n")
    if a.require_iteration_bound and r.get("stop") == "time":
        print(f"{a.name}: the {a.seconds:g} s cap ended the search after {r['iterations']} iterations; "
              "no pool written (--require-iteration-bound)", file=sys.stderr)
        raise SystemExit(2)
    if r["divergences"]:
        print(json.dumps(r["divergences"][:3], default=str)[:3000], file=sys.stderr)
    if a.divergences:
        a.divergences.write_text(json.dumps(r["divergences"], default=str) + "\n")
    if a.write and r["cases"]:
        a.out.mkdir(exist_ok=True)
        (a.out / f"{a.name}.json").write_text(json.dumps(
            dict(function=a.name, seed=a.seed, generator="sc_cases.py", cases=r["cases"]), separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
