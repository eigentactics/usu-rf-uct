#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Degenerate-fixture scan (verifier-audit-02 scan-method.md, integrator #1090/#1094). Read-only.

For each target, build the retail image only, replay verify.py's own case stream on a
verify.Machine and watch the body's own instructions with one extra code hook (no change to
any family, callbacks module or verifier). Four patterns:

  P1  a function pointer loaded from a table/struct slot whose neighbouring words hold the
      same value in every case (indexed: the slot address varies or comes from an `add`);
  P2  a stubbed callee's a0, read by the body, fed at most one non-zero non-pointer value
      (or one sign); counterfactual reruns overwrite a0 at the return address;
  P3  a body store whose value derives, through a bitwise op, from a body load of the same
      bytes (read-modify-write), where no set bit ever survives (old & new == 0) in any case;
  P4  a relational branch/slt never seeing equal operands, or whose flip-on-equal rerun (the
      branch re-encoded to its non-strict/strict twin with swapped operands; slt's result
      toggled on equality) changes nothing compared.

Reruns compare what verify.py compares on retail: return, arena (and extra ranges the family
appends), call trace, MMIO loads and wide memory.

  uv run -q --no-project --with pyelftools==0.33 --with unicorn==2.1.4 python3 -B \\
      oracle/rv32/degen_scan.py scan OUT.jsonl [--families F,..] [--targets T,..] [-j N] [--timing]
  python3 -B oracle/rv32/degen_scan.py rank OUT.jsonl [...] --out DIR
"""
import argparse
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
# This directory holds a queue.py: import the stdlib's multiprocessing first (stream_hashes.py does too).
_saved = sys.path[:]
sys.path = [p for p in sys.path if Path(p or ".").resolve() != HERE]
import multiprocessing  # noqa: E402
import multiprocessing.pool  # noqa: E402,F401
import multiprocessing.queues  # noqa: E402,F401
sys.path = _saved
ROOT = HERE.parent.parent

ABI = ["zero", "ra", "sp", "gp", "tp", "t0", "t1", "t2", "s0", "s1"] + [f"a{i}" for i in range(8)] \
    + [f"s{i}" for i in range(2, 12)] + ["t3", "t4", "t5", "t6"]
REG = {n: i for i, n in enumerate(ABI)}
REG["fp"] = 8
LOADS = {"lb": 1, "lbu": 1, "lh": 2, "lhu": 2, "lw": 4, "c.lw": 4, "c.lwsp": 4}
SIGNED_LOAD = {"lb", "lh"}
STORES = {"sb": 1, "sh": 2, "sw": 4, "c.sw": 4, "c.swsp": 4}
BRANCHES = {"beq", "bne", "blt", "bge", "bltu", "bgeu", "c.beqz", "c.bnez"}
RELBR = {"blt", "bge", "bltu", "bgeu"}
SLT = {"slt", "sltu", "slti", "sltiu"}
BITWISE = {"and", "andi", "or", "ori", "xor", "xori", "c.and", "c.andi", "c.or", "c.xor"}
TWO_ADDR = {"c.add", "c.and", "c.or", "c.xor", "c.sub", "c.andi", "c.slli", "c.srli", "c.srai", "c.addi",
            "c.addi16sp"}
CALLER_SAVED = [REG[n] for n in ("ra", "t0", "t1", "t2", "a0", "a1", "a2", "a3", "a4", "a5", "a6", "a7",
                                 "t3", "t4", "t5", "t6")]
LINE = re.compile(r"^\s*([0-9a-f]+):\s+([0-9a-f]+)\s+(\S+)\s*([^#<]*)")
MAXK = 63
RERUN_CASES = 3
P4_RERUN_CASES = 4
GRET_FAMILIES = ("wave53", "wave54", "wave55", "wave56", "wave57")


COMPUTED = ("roundup", "rounddown", "mem", "str", "abs", "min", "max", "crc", "ctz", "clz", "popcount")
ONLY = None  # set of patterns to analyse (scan --only); None = all


def want(p):
    return ONLY is None or p in ONLY


# ---- Mitigation (#1169): one rule per pattern. Fixes append cases and cannot remove the
# degenerate ones, so a site whose cases include the counter-example is kept in findings with
# mitigated=True and ranked out.

def p1_status(start, extent, site_records):
    """A uniform run [start, start + 4 * (extent - 1)] at a call site is mitigated when some case at
    that call site loads a slot inside the run, or one slot either side of it, whose neighbours
    differ (identical run 1): a wrong-slot load there reaches a different callee.
    site_records: (load address, identical run) for every case at the call site."""
    lo, hi = start - 4, start + 4 * extent
    return "mitigated" if any(run == 1 and lo <= addr <= hi for addr, run in site_records) else "exposed"


def p3_status(keep1s):
    """keep1 = old & new per case at a read-modify-write site. None: no case with no surviving
    set bit (not a finding). Mitigated: some case also keeps a set bit (the neighbours are seeded)."""
    if not any(k == 0 for k in keep1s):
        return None
    return "exposed" if all(k == 0 for k in keep1s) else "mitigated"


def p4_status(flip_changes):
    """A min/max select site: mitigated when the flip-on-equal rerun of some tied case changes what
    verify compares (a tie at the extreme that matters); exposed when no case ties or none matters."""
    return "mitigated" if any(flip_changes) else "exposed"


# Sites argued equivalent (#1237): no in-domain case can tell the mutant from retail. Each entry
# needs a written argument in the evidence; rank marks the site equivalent=<reason>, counts it
# in its own column and ranks it out like a mitigated site. Keyed (target, pattern, site).
EQUIVALENT = {
    ("r_lld_con_start", "P3", 0x12c):
        "memset(env, 0, 156) at +0x74 and no store to env+132 before the +0xc4 halfword load: "
        "flags is 0 on every path (section-btlld.md, P3-3)",
    ("btdm_flash::r_lld_con_start", "P3", 0x124):
        "flash copy of the P3-3 site: memset(env, 0, 156) before the +0xbc load, no store between "
        "(section-btlld.md, P3-3)",
}


def equivalence(target, f):
    """The written equivalence argument for a finding, or None."""
    return EQUIVALENT.get((target, f["pattern"], f["site"]))


def is_err(x):
    """An esp_err_t-shaped value: a small negative, or ESP_ERR generic/NVS/Wi-Fi/mesh codes."""
    return -4096 <= s32(x) < 0 or any(lo <= x <= hi for lo, hi in ((0x101, 0x10f), (0x1100, 0x11ff),
                                                                     (0x3000, 0x30ff), (0x4000, 0x40ff)))


def s32(x):
    x &= 0xffffffff
    return x - (1 << 32) if x & 0x80000000 else x


class Insn:
    __slots__ = ("pc", "size", "mnem", "ops", "rd", "srcs", "imm", "target", "kind", "width", "word")

    def __init__(self, pc, raw, mnem, ops):
        self.pc, self.size, self.mnem = pc, len(raw) // 2, mnem
        self.word = int(raw, 16)
        self.ops = [o.strip() for o in ops.strip().split(",") if o.strip()]
        self.rd, self.srcs, self.imm, self.target, self.width = None, [], 0, None, 0
        regs = []
        for o in self.ops:
            m = re.fullmatch(r"(-?(?:0x)?[0-9a-f]+)\((\w+)\)", o)
            if m:
                self.imm = int(m.group(1), 0)
                regs.append(("mem", REG[m.group(2)]))
            elif o in REG:
                regs.append(("reg", REG[o]))
            else:
                try:
                    v = int(o, 16) if mnem in BRANCHES or mnem in ("jal", "c.j", "c.jal") else int(o, 0)
                except ValueError:
                    continue
                if mnem in BRANCHES or mnem in ("jal", "c.j", "c.jal"):
                    self.target = v
                else:
                    self.imm = v
        r = [x[1] for x in regs]
        m = mnem
        if m in LOADS:
            self.kind, self.width = "load", LOADS[m]
            self.rd = r[0]
            self.srcs = [r[1]] if len(r) > 1 else [REG["sp"]]
        elif m in STORES:
            self.kind, self.width = "store", STORES[m]
            self.srcs = r[:2] if len(r) > 1 else [r[0], REG["sp"]]
        elif m in BRANCHES:
            self.kind = "branch"
            self.srcs = r
        elif m in ("jal", "c.j", "c.jal"):
            self.kind = "jal"
            self.rd = REG["ra"] if m == "c.jal" else (r[0] if r else 0)
        elif m in ("jalr", "c.jr", "c.jalr"):
            self.kind = "jalr"
            if m == "c.jr":
                self.rd, self.srcs = 0, [r[0]]
            elif m == "c.jalr":
                self.rd, self.srcs = REG["ra"], [r[0]]
            else:
                self.rd, self.srcs = r[0], [r[1]]
        elif m in ("ecall", "ebreak", "c.ebreak", "c.nop", "fence", "fence.i", "unimp", "c.unimp") or not r:
            self.kind = "other"
        else:
            self.kind = "alu"
            self.rd = r[0]
            self.srcs = r[1:]
            if m in TWO_ADDR:
                self.srcs = [r[0]] + r[1:]
            if m == "c.mv":
                self.srcs = r[1:]
        if self.rd == 0:
            self.rd = None if self.kind not in ("jal", "jalr") else 0

    @property
    def is_call(self):
        return self.kind in ("jal", "jalr") and self.rd == REG["ra"]

    @property
    def is_ret(self):
        return self.kind == "jalr" and self.rd == 0 and self.srcs == [REG["ra"]] and self.imm == 0


def disassemble(objdump, elf, name, span=None):
    where = ["--disassemble=" + name] if span is None else [f"--start-address={span[0]:#x}",
                                                             f"--stop-address={span[0] + span[1]:#x}"]
    dump = subprocess.check_output([objdump, "-d", "-M", "no-aliases", *where, str(elf)], text=True)
    out = {}
    for line in dump.splitlines():
        m = LINE.match(line)
        if m:
            pc = int(m.group(1), 16)
            out[pc] = Insn(pc, m.group(2), m.group(3), m.group(4))
    return out


def symbols_of(elf):
    from elftools.elf.elffile import ELFFile
    names = {}
    with open(elf, "rb") as f:
        tab = ELFFile(f).get_section_by_name(".symtab")
        for s in tab.iter_symbols():
            if s["st_info"]["type"] in ("STT_FUNC", "STT_NOTYPE") and s.name and s["st_value"] \
                    and not s.name.startswith(("$", ".L")):
                names.setdefault(s["st_value"], s.name)
    return names


class Scanner:
    """The extra code hook on one Machine: per-case site logs and the rerun overrides."""

    def __init__(self, uc, rv, machine, insns, entry, size, stack, observe):
        self.m, self.insns, self.observe = machine, insns, observe
        self.cpu = machine.cpu
        self.uc, self.rv = uc, rv
        self.entry = entry
        self.body_end = entry + size
        self.stack = (stack, stack + 0x4000)
        self.regs = self.cpu.mem_regions
        self.p2_override = None   # (call_pc, match or None, alt)
        self.slt_flip = None      # pc of an slt site to toggle on equality
        self.p4_count_only = None
        self.cpu.hook_add(self.uc.UC_HOOK_CODE, self.hook, begin=entry, end=entry + size - 1)
        self.reset()

    def reset(self):
        self.taint = [None] * 32       # (frozenset(load ids), bitwise)
        self.lastload = [None] * 32    # (load pc, addr, base_is_add)
        self.lastdef = [None] * 32
        self.loads = []
        self.pending = []
        self.toggle = None
        self.p1, self.p2, self.p3, self.p4 = {}, {}, {}, {}
        self.rt = [None] * 32           # P2 v2: (frozenset(call pcs), copy-only) for callee results
        self.p2use = {}                 # call pc -> {"branch", "return", "store"}
        self.p2args = {}                # call pc -> [(a0 returned, (a0..a3 at the call))]

    def r(self, n):
        return 0 if n == 0 else self.cpu.reg_read(self.rv.UC_RISCV_REG_X0 + n)

    def mapped(self, value):
        return any(lo <= value <= hi for lo, hi, _ in self.regions)

    def hook(self, cpu, pc, size, _):
        if self.toggle is not None:
            rd = self.toggle
            self.toggle = None
            cpu.reg_write(self.rv.UC_RISCV_REG_X0 + rd, self.r(rd) ^ 1)
        pend = self.pending
        if pend and pend[-1][0] == pc:
            _, call_pc, callee, cargs = pend.pop()
            a0 = self.r(10)
            if self.p2_override is not None and self.p2_override[0] == call_pc:
                match, alt = self.p2_override[1], self.p2_override[2]
                if match is None or a0 == match:
                    cpu.reg_write(self.rv.UC_RISCV_REG_X10, alt & 0xffffffff)
            self.p2.setdefault(call_pc, [callee, []])[1].append(a0)
            self.p2args.setdefault(call_pc, []).append((a0, cargs))
            self.rt[10] = (frozenset((call_pc,)), True)
        i = self.insns.get(pc)
        if i is None:
            return
        k = i.kind
        taint = self.taint
        rt = self.rt
        if k == "store" and rt[i.srcs[0]] is not None and rt[i.srcs[0]][1]:
            for c in rt[i.srcs[0]][0]:
                self.p2use.setdefault(c, set()).add("store")
        elif k == "branch":
            for s_ in i.srcs:
                if rt[s_] is not None:
                    for c in rt[s_][0]:
                        self.p2use.setdefault(c, set()).add("branch")
        elif k == "jalr" and i.is_ret and rt[10] is not None and rt[10][1]:
            for c in rt[10][0]:
                self.p2use.setdefault(c, set()).add("return")
        elif k == "alu" and i.rd:
            ids, pure, anyt = set(), True, False
            for s_ in i.srcs:
                if rt[s_] is not None:
                    ids |= rt[s_][0]
                    pure = pure and rt[s_][1]
                    anyt = True
            copy = i.mnem in ("c.mv", "slli", "srli", "srai", "c.slli", "c.srli", "c.srai") \
                or (i.mnem in ("addi", "c.addi") and i.imm == 0) or (i.mnem in ("andi", "c.andi") and i.imm == 255)
            rt[i.rd] = (frozenset(ids), pure and copy) if anyt else None
        elif k == "load" and i.rd:
            rt[i.rd] = None
        if k == "load":
            base = self.r(i.srcs[0])
            addr = (base + i.imm) & 0xffffffff
            lid = len(self.loads)
            try:
                loaded = bytes(cpu.mem_read(addr, i.width))
            except self.uc.UcError:
                loaded = None
            self.loads.append((pc, addr, i.width, loaded))
            bdef = self.lastdef[i.srcs[0]]
            self._def(i.rd, (frozenset((lid,)), False), (pc, addr, bdef in ("add", "c.add")), i.mnem)
        elif k == "store":
            base = self.r(i.srcs[1])
            addr = (base + i.imm) & 0xffffffff
            if not (self.stack[0] <= addr < self.stack[1]):
                t = taint[i.srcs[0]]
                if t is not None and t[1]:
                    for lid in t[0]:
                        lpc, la, lw, loaded = self.loads[lid]
                        if loaded is not None and la < addr + i.width and addr < la + lw:
                            mask = (1 << (8 * i.width)) - 1
                            try:
                                now = bytes(cpu.mem_read(addr, i.width))
                            except self.uc.UcError:
                                break
                            # "old" is what the body loaded (the memory may have been cleared since).
                            ob = bytes(loaded[addr + j - la] if la <= addr + j < la + lw else now[j]
                                       for j in range(i.width))
                            old = int.from_bytes(ob, "little")
                            new = self.r(i.srcs[0]) & mask
                            self.p3.setdefault(pc, []).append((addr, old, new, lpc))
                            break
        elif k == "branch":
            if i.mnem in RELBR:
                a, b = self.r(i.srcs[0]), self.r(i.srcs[1])
                rec = self.p4.setdefault(pc, [0, 0])
                rec[0] += 1
                rec[1] += a == b
        elif k in ("jal", "jalr"):
            if k == "jalr" and not i.is_ret:
                tr = i.srcs[0]
                target = (self.r(tr) + i.imm) & ~1 & 0xffffffff
                ll = self.lastload[tr]
                # Not a switch jump table (target inside the body) nor a table in the image itself.
                if ll is not None and target and not (self.entry <= target < self.body_end) \
                        and not (0x10000 <= ll[1] < 0x30000):
                    lpc, la, base_add = ll
                    left = right = 0
                    for step, sign in ((4, -1), (4, 1)):
                        n = 0
                        for kk in range(1, MAXK + 1):
                            try:
                                w = int.from_bytes(bytes(cpu.mem_read(la + sign * step * kk, 4)), "little")
                            except self.uc.UcError:
                                break
                            if w != target:
                                break
                            n += 1
                        if sign < 0:
                            left = n
                        else:
                            right = n
                    self.p1.setdefault(pc, []).append((lpc, la, target, left, right, base_add))
            if i.is_call:
                target = i.target if k == "jal" else (self.r(i.srcs[0]) + i.imm) & ~1 & 0xffffffff
                self.pending.append((pc + i.size, pc, target, tuple(self.r(10 + j) for j in range(4))))
                for n in CALLER_SAVED:
                    rt[n] = None
                    taint[n] = None
                    self.lastload[n] = None
                    self.lastdef[n] = None
            elif i.rd:
                rt[i.rd] = None
                self._def(i.rd, None, None, i.mnem)
        elif k == "alu":
            if i.mnem in SLT:
                a = self.r(i.srcs[0])
                b = self.r(i.srcs[1]) if i.mnem in ("slt", "sltu") else i.imm & 0xffffffff
                rec = self.p4.setdefault(pc, [0, 0])
                rec[0] += 1
                eq = a == b
                rec[1] += eq
                if eq and self.slt_flip == pc and i.rd:
                    self.toggle = i.rd
            ids, bw, anyt = set(), False, False
            for s in i.srcs:
                t = taint[s]
                if t is not None:
                    ids |= t[0]
                    bw = bw or t[1]
                    anyt = True
            if anyt and i.mnem in BITWISE:
                bw = True
            ll = None
            if (i.mnem == "c.mv" or (i.mnem == "addi" and i.imm == 0)) and i.srcs:
                ll = self.lastload[i.srcs[0]]
            self._def(i.rd, (frozenset(ids), bw) if anyt else None, ll, i.mnem)

    def _def(self, rd, taint, lastload, mnem):
        if not rd:
            return
        self.taint[rd] = taint
        self.lastload[rd] = lastload
        self.lastdef[rd] = mnem

    def run(self, case):
        self.reset()
        self.regions = list(self.regs())
        try:
            obs = self.observe(self.m, case)
        except Exception as exc:  # a faulting case: its exception is the observation
            obs = ("fault " + repr(exc)).encode()
        return hashlib.sha256(obs).hexdigest()


def a0_consumed(insns, start, void):
    """Is a0 read on some path from `start` before being written (calls count as reads)?"""
    seen, work = set(), [start]
    order = sorted(insns)
    nxt = {pc: order[j + 1] if j + 1 < len(order) else None for j, pc in enumerate(order)}
    while work:
        pc = work.pop()
        while pc is not None and pc not in seen:
            seen.add(pc)
            i = insns.get(pc)
            if i is None:
                return True  # left the body: be conservative
            if 10 in i.srcs or i.is_call:
                return True
            if i.kind == "jalr":
                if i.is_ret:
                    if not void:
                        return True
                    break
                return True  # tail call
            if i.rd == 10:
                break
            if i.kind == "branch":
                work.append(i.target)
            if i.kind == "jal" and not i.is_call:
                pc = i.target
                continue
            pc = nxt[pc]
    return False


def loops_of(insns):
    return [(i.target, pc) for pc, i in insns.items() if i.target is not None and i.target <= pc
            and i.kind in ("branch", "jal") and not i.is_call]


def select_site(insns, i, loops):
    """An argmax/argmin update: a forward branch inside a loop whose skipped arm copies one operand
    into the other (`mv max, new`) or stores one of them, AND carries a payload (another register
    write or a store). A pure min/max with no payload is equivalent under `<` vs `<=` and is left out."""
    if i.kind != "branch" or i.target is None or i.target <= i.pc:
        return False
    if not any(lo <= i.pc <= hi for lo, hi in loops):
        return False
    ops = set(i.srcs)
    update = payload = False
    for p, j in insns.items():
        if not (i.pc < p < i.target):
            continue
        if j.kind == "alu" and (j.mnem == "c.mv" or (j.mnem == "addi" and j.imm == 0)) \
                and j.rd in ops and j.srcs and j.srcs[0] in ops and j.srcs[0] != j.rd:
            update = True
        elif j.kind == "store" and j.srcs[0] in ops and not update:
            update = True
        elif (j.kind == "alu" and j.rd and j.rd not in ops) or j.kind == "store":
            payload = True
    return update and payload


def flip_word(word):
    """blt<->bge, bltu<->bgeu with rs1/rs2 swapped: the non-strict/strict twin."""
    rs1 = (word >> 15) & 31
    rs2 = (word >> 20) & 31
    word &= ~((31 << 15) | (31 << 20))
    return (word | (rs2 << 15) | (rs1 << 20)) ^ (1 << 12)


def load_verify():
    sys.path.insert(0, str(HERE))
    spec = importlib.util.spec_from_file_location("verify_rv32", HERE / "verify.py")
    v = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(v)
    return v


V = None


def observe_verify(m, case):
    value, arena, calls = m.run(*case)
    return repr((value, calls, m.mmio_loads, getattr(m, "widemem", None))).encode() + arena


def observe_flash(m, case):
    return repr(m.run(*case)).encode()


def scan_target(name, timing=False):
    global V
    if V is None:
        V = load_verify()
    v = V
    family = v.TARGETS[name][3]
    out = dict(target=name, family=family, member=v.TARGETS[name][0])
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        code, err = v.build(d, name, None)
        if code:
            out["error"] = f"build {code}: {str(err)[-200:]}"
            return out
        elf = d / "retail.elf"
        try:
            cases = [(a, mem, i) for i, (a, mem) in enumerate(v.cases(name, v.shared.ARENA, v.NVS, v.IC, v.case))]
        except Exception as exc:
            out["error"] = "cases " + repr(exc)[:200]
            return out
        try:
            insns = disassemble(v.shared.tool("objdump"), elf, name)
            m = v.Machine(elf, name)
            plain = v.Machine(elf, name) if timing else None
            altm = lambda: v.Machine(elf, name, altfill=True)  # noqa: E731
        except Exception as exc:
            out["error"] = "machine " + repr(exc)[:200]
            return out
        analyse(out, v.shared.uc, v.shared.rv, m, plain, altm, cases, insns, symbols_of(elf), family,
                v.TARGETS[name][1] == "void", v.shared.STACK, observe_verify)
    return out


def analyse(out, uc, rv, m, plain, altm, cases, insns, syms, family, void, stack, observe):
    out["cases"] = len(cases)
    if plain is not None:
        for rep in range(2):  # pass 1 warms the translation cache; pass 2 is timed
            t0 = time.perf_counter()
            for c in cases:
                try:
                    observe(plain, c)
                except Exception:
                    pass
        out["t_plain"] = time.perf_counter() - t0
    sc = Scanner(uc, rv, m, insns, m.entry, m.size, stack, observe)
    entry = m.entry
    if True:
        if plain is not None:
            for c in cases:
                sc.run(c)
        t0 = time.perf_counter()
        base, logs = [], []
        for c in cases:
            base.append(sc.run(c))
            logs.append((sc.p1, sc.p2, sc.p3, sc.p4, sc.p2use, sc.p2args))
        out["t_scan"] = time.perf_counter() - t0
        out["observed"] = dict(p1_sites=len({pc for lg in logs for pc in lg[0]}),
                               p2_sites=len({pc for lg in logs for pc in lg[1]}),
                               p3_sites=len({pc for lg in logs for pc in lg[2]}),
                               p4_sites=len({pc for lg in logs for pc in lg[3]}))
        # determinism: rerun case 0 unchanged
        det = sc.run(cases[0]) == base[0] if cases else True
        out["deterministic"] = det
        t1 = time.perf_counter()
        findings = []
        regions = list(m.cpu.mem_regions())

        def is_ptr(x):
            return x >= 0x10000 and any(lo <= x <= hi for lo, hi, _ in regions)

        # ---- P1
        # Grouped by (call site, start of the identical run): one group per table reached.
        p1 = {}
        for ci, lg in enumerate(logs):
            for pc, recs in lg[0].items():
                for r in recs:
                    p1.setdefault((pc, r[1] - 4 * r[3]), []).append((ci, *r))
        for (pc, start), recs in (sorted(p1.items()) if want("p1") else ()):
            addrs = {r[2] for r in recs}
            indexed = len(addrs) > 1 or any(r[6] for r in recs)
            runs = [r[4] + r[5] + 1 for r in recs]
            if min(runs) >= 2:
                site_recs = [(r[2], r[4] + r[5] + 1) for (pc2, _), rr in p1.items() if pc2 == pc for r in rr]
                status = p1_status(start, max(r[4] + r[5] + 1 for r in recs), site_recs)
                findings.append(dict(mitigated=status == "mitigated",pattern="P1-indexed" if indexed else "P1-struct", site=pc - entry,
                                     load_site=recs[0][1] - entry, cases_reaching=len({r[0] for r in recs}),
                                     evidence=dict(table_run_start=hex(start), slots=sorted(hex(x) for x in addrs)[:8],
                                                   callee=sorted({syms.get(r[3], hex(r[3])) for r in recs}),
                                                   min_identical_run=min(runs), max_identical_run=max(runs))))
        # ---- P2 (v2, #1144): a status the body branches on or passes on unchanged (return or store).
        p2 = {}
        uses, argsets = {}, {}
        for ci, lg in enumerate(logs):
            for pc, (callee, vals) in lg[1].items():
                e = p2.setdefault(pc, [callee, {}])
                for x in vals:
                    e[1].setdefault(x, set()).add(ci)
            for pc, u in lg[4].items():
                uses.setdefault(pc, set()).update(u)
            for pc, recs in lg[5].items():
                argsets.setdefault(pc, []).extend(recs)
        for pc, (callee, vals) in (p2.items() if want("p2") else ()):
            use = uses.get(pc, set())
            name = syms.get(callee, hex(callee))
            if not use or name.startswith("__") or name.lstrip("w0123456789cb_").startswith(COMPUTED):
                continue
            if any(is_ptr(x) for x in vals if x):
                continue  # pointer or gret words: not a status
            nz = {x: c for x, c in vals.items() if x != 0}
            if not nz or not all(is_err(x) for x in nz):
                continue
            # computed from its arguments: a non-trivial result equal to one of the call's arguments
            if any(r == a and s32(r) not in range(-16, 17) for r, args in argsets.get(pc, ()) for a in args if r):
                continue
            reach = set().union(*vals.values())
            signs = {x >> 31 for x in nz}
            ev = dict(callee=name, values=sorted(hex(x) for x in vals)[:8], uses=sorted(use),
                      cases_nonzero=len(set().union(*nz.values())))
            same_tests, opp_tests = [], []
            if len(nz) == 1:
                (x, cs), = nz.items()
                alt = x ^ 0x102 if (x ^ 0x102) else x ^ 0x104
                for ci in sorted(cs)[:RERUN_CASES]:
                    sc.p2_override = (pc, x, alt)
                    same_tests.append((ci, hex(alt), sc.run(cases[ci]) != base[ci]))
            if len(signs) == 1 and "branch" in use:
                for x, cs in list(nz.items())[:2]:
                    alt = (-s32(x)) & 0xffffffff if s32(x) not in (0, -2**31) else 1
                    for ci in sorted(cs)[:RERUN_CASES]:
                        sc.p2_override = (pc, x, alt)
                        opp_tests.append((ci, hex(alt), sc.run(cases[ci]) != base[ci]))
            sc.p2_override = None
            same = any(t[2] for t in same_tests)
            opp = any(t[2] for t in opp_tests)
            if same and use & {"return", "store"}:
                pat = "P2-propagate"
            elif same:
                pat = "P2-value-branch"
            elif opp:
                pat = "P2-sign"
            else:
                continue
            ev.update(same_sign_reruns=same_tests, opposite_sign_reruns=opp_tests, error_like=True)
            f = dict(pattern=pat, site=pc - entry, cases_reaching=len(reach), evidence=ev)
            if family in GRET_FAMILIES:
                f["mitigated_by"] = ["gret-strict"]
            findings.append(f)
        # ---- P3
        p3 = {}
        for ci, lg in enumerate(logs):
            for pc, recs in lg[2].items():
                p3.setdefault(pc, []).extend((ci, *r) for r in recs)
        for pc, recs in (p3.items() if want("p3") else ()):
            keep1 = [r[2] & r[3] for r in recs]
            status = p3_status(keep1)
            if status is not None:
                mmio = all(r[1] >= 0x60000000 for r in recs)
                pairs = sorted({(hex(r[2]), hex(r[3])) for r in recs})[:6]
                findings.append(dict(mitigated=status == "mitigated",
                                     pattern="P3-mmio" if mmio else "P3", site=pc - entry, load_site=recs[0][4] - entry,
                                     cases_reaching=len({r[0] for r in recs}),
                                     evidence=dict(addresses=sorted({hex(r[1]) for r in recs})[:6], old_new=pairs,
                                                   cases_seeded=sum(k != 0 for k in keep1))))
        # ---- P4
        p4 = {}
        for ci, lg in enumerate(logs):
            for pc, (n, eq) in lg[3].items():
                e = p4.setdefault(pc, [0, 0, []])
                e[0] += n
                e[1] += eq
                if eq:
                    e[2].append(ci)
        loops = loops_of(insns)
        boundary = 0
        for pc, (n, eq, eqcases) in (p4.items() if want("p4") else ()):
            i = insns[pc]
            sel = select_site(insns, i, loops)
            if not sel:
                boundary += eq == 0
                continue
            reruns = []
            if eq:
                # the first and the last tied cases: fixes append theirs at the end
                for ci in list(dict.fromkeys(eqcases[:P4_RERUN_CASES] + eqcases[-P4_RERUN_CASES:])):
                    if i.kind == "branch":
                        w = i.word
                        m.cpu.mem_write(pc, flip_word(w).to_bytes(4, "little"))
                        m.cpu.ctl_remove_cache(pc, pc + 4)
                        try:
                            ch = sc.run(cases[ci]) != base[ci]
                        finally:
                            m.cpu.mem_write(pc, w.to_bytes(4, "little"))
                            m.cpu.ctl_remove_cache(pc, pc + 4)
                    else:
                        sc.slt_flip = pc
                        ch = sc.run(cases[ci]) != base[ci]
                        sc.slt_flip = None
                    reruns.append((ci, ch))
                    if ch:
                        break
            status = p4_status([c for _, c in reruns])
            findings.append(dict(mitigated=status == "mitigated", pattern="P4-select", site=pc - entry, cases_reaching=len(cases),
                                 evidence=dict(insn=f"{i.mnem} {','.join(i.ops)}", executions=n, equal=eq,
                                               kind="never-tied" if not eq else "tie-masked" if status == "exposed"
                                               else "tie-effective",
                                               flip_reruns=reruns)))
        out["p4_boundary_never_tied"] = boundary
        out["p4_relational_sites"] = len(p4)
        out["t_rerun"] = time.perf_counter() - t1
        out["findings"] = findings
        # P3 altfill mitigation
        if any(f["pattern"] == "P3" and not f.get("mitigated") for f in findings) and altm is not None:
            try:
                ma = altm()
                sa = Scanner(uc, rv, ma, insns, ma.entry, ma.size, stack, observe)
                seen = {}
                for c in cases:
                    sa.run(c)
                    for pc, recs in sa.p3.items():
                        seen.setdefault(pc - entry, []).extend(r[1] & r[2] for r in recs)
                for f in findings:
                    if f["pattern"] == "P3" and any(seen.get(f["site"], [])):
                        f["mitigated_by"] = f.get("mitigated_by", []) + ["altfill"]
            except Exception as exc:
                out["altfill_error"] = repr(exc)[:200]
    return out


def scan_flash(item, timing=False):
    """One libbtdm_app_flash.a ledger body on verify_btdm_flash.FlashMachine (stream_hashes --flash)."""
    key, fn, member, section, source = item
    import verify_btdm_flash as vb
    out = dict(target=key, family="btdm_flash", member=member)
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        st, msg = vb.build_pair(d, fn, member, ROOT / source, section)
        if st != "ok":
            out["error"] = f"build {st}: {str(msg)[-200:]}"
            return out
        elf = d / "retail.elf"
        mk = lambda **kw: vb.FlashMachine(elf, fn, **kw)  # noqa: E731
        m = mk()
        fixture = vb.fx.cases_for(fn, {**m.symbols, **m.helpers})
        if fixture is not None:
            runs = [(c["args"], vb._fixture_mem(c), 0, True, False, c.get("noreturn", False),
                     tuple(c.get("abs", {}).items()), c.get("timer"), c.get("aes_polls"), c.get("ret_by_cb"),
                     c.get("cb_writes"), c.get("cb_effects")) for c in fixture]
        else:
            runs = vb.generic_cases() + vb.searched_cases(fn)
        insns = disassemble(vb.tool("objdump"), elf, fn, (m.entry, m.size))
        analyse(out, vb.uc, vb.rv, m, mk() if timing else None, lambda: mk(altfill_mode=True), runs, insns,
                symbols_of(elf), "btdm_flash", fn in vb.fx.VOID_RETURN, vb.STACK, observe_flash)
    return out


def flash_items():
    sys.path.insert(0, str(ROOT / "tools"))
    import regress
    ledger = json.loads((ROOT / "ledger/esp32c3.json").read_text())
    entries = {k: e for k, e in ledger["entries"].items() if e.get("archive") == "libbtdm_app_flash.a"}
    jobs, _ = regress.plan(entries, default_sha=ledger["archive"]["sha256"])
    return [(j["key"], j["target"], entries[j["key"]]["member"], entries[j["key"]].get("section") or None,
             j["source"]) for j in jobs]


def _one(args):
    name, timing = args
    try:
        if isinstance(name, tuple):
            return scan_flash(name, timing)
        return scan_target(name, timing)
    except Exception as exc:
        return dict(target=name if isinstance(name, str) else name[0], error="scan " + repr(exc)[:300])


def cmd_scan(a):
    global V, ONLY
    if a.only:
        ONLY = set(a.only.split(","))
    V = load_verify()
    names = sorted(V.TARGETS)
    if a.families:
        fam = set(a.families.split(","))
        names = [n for n in names if V.TARGETS[n][3] in fam]
    if a.targets:
        names = [n for n in a.targets.split(",")]
    if a.flash:
        names = flash_items()
        if a.targets:
            names = [n for n in names if n[0] in a.targets.split(",")]
    done = set()
    out = Path(a.out)
    if out.exists():
        done = {json.loads(line)["target"] for line in out.read_text().splitlines() if line.strip()}
    todo = [(n, a.timing) for n in names if (n if isinstance(n, str) else n[0]) not in done]
    with out.open("a") as f:
        if a.jobs > 1:
            with multiprocessing.get_context("fork").Pool(a.jobs, maxtasksperchild=50) as pool:
                for r in pool.imap_unordered(_one, todo, chunksize=1):
                    f.write(json.dumps(r) + "\n")
                    f.flush()
        else:
            for t in todo:
                f.write(json.dumps(_one(t)) + "\n")
                f.flush()


WEIGHT = {"P2-propagate/err": 9, "P1-indexed": 8, "P3": 7, "P4-select/tie-masked": 7, "P4-select/never-tied": 6,
          "P2-sign/err": 5, "P2-value-branch/err": 6, "P2-propagate": 4, "P1-struct": 3, "P2-sign": 2, "P3-mmio": 2, "P2-unfed": 1}


def subclass(f):
    p = f["pattern"]
    if p.startswith("P2-") and p != "P2-unfed" and f["evidence"].get("error_like"):
        return p + "/err"
    if p == "P4-select":
        return p + "/" + f["evidence"]["kind"]
    return p


def brief(f):
    e, p = f["evidence"], f["pattern"]
    if p.startswith("P1"):
        return f"`{','.join(e['callee'])}` in every slot of a {e['min_identical_run']}-word run at {e['table_run_start']}"
    if p.startswith("P2"):
        return f"`{e['callee']}` a0 in {{{', '.join(e['values'][:4])}}}; " + (
            "same-sign rerun changes output" if any(t[2] for t in e.get("same_sign_reruns", ())) else
            "opposite-sign rerun changes output" if e.get("opposite_sign_reruns") else "fed only 0")
    if p.startswith("P3"):
        return f"old->new {', '.join(a + '->' + b for a, b in e['old_new'][:3])} at {e['addresses'][0]}"
    return f"`{e['insn']}` {e['executions']} runs, {e['equal']} ties ({e['kind']})"


def cmd_rank(a):
    ledger = json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"]
    rows, stats, errors = [], {}, []
    for path in a.inputs:
        for line in Path(path).read_text().splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            fam = r.get("family", "?")
            st = stats.setdefault(fam, {"targets": 0, "cases": 0, "errors": 0, "p4_boundary_never_tied": 0})
            st["targets"] += 1
            if r.get("error"):
                st["errors"] += 1
                errors.append((fam, r["target"], r["error"][:120]))
                continue
            st["cases"] += r.get("cases", 0)
            st["p4_boundary_never_tied"] += r.get("p4_boundary_never_tied", 0)
            led = ledger.get(r["target"]) or {}
            for f in r.get("findings", []):
                sub = subclass(f)
                why = equivalence(r["target"], f)
                if why and not f.get("mitigated"):
                    f = dict(f, mitigated=True, equivalent=why, mitigated_by=f.get("mitigated_by", []) + ["equivalent"])
                key = "equivalent" if f.get("equivalent") else "mitigated" if f.get("mitigated") else f["pattern"]
                st[key] = st.get(key, 0) + 1
                rows.append(dict(family=fam, target=r["target"], member=r.get("member"), **f, subclass=sub,
                                 deterministic=r.get("deterministic"),
                                 ledger=dict(accepted=bool(led), whole=led.get("coverage") == "whole",
                                             board_reached=bool(led.get("board_reached")), source=led.get("source"))))
    per_body = {}
    for row in rows:
        if row.get("mitigated"):
            continue
        per_body[row["target"]] = per_body.get(row["target"], 0) + 1
    for row in rows:
        row["rank_key"] = [int(not row.get("mitigated")), int(row["ledger"]["accepted"] and row["ledger"]["whole"]),
                           int(row["ledger"]["board_reached"]), WEIGHT.get(row["subclass"], 0),
                           int(not row.get("mitigated_by")), per_body.get(row["target"], 0)]
    rows.sort(key=lambda x: [-k for k in x["rank_key"]] + [x["target"], x["site"]])
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    with (out / "findings.jsonl").open("w") as f:
        for i, row in enumerate(rows, 1):
            f.write(json.dumps(dict(rank=i, **row)) + "\n")
    lines = ["# Degenerate-fixture scan: ranked findings", "",
             f"{sum(not r.get('mitigated') for r in rows)} exposed sites in {len(per_body)} bodies, plus "
             f"{sum(bool(r.get('mitigated')) and not r.get('equivalent') for r in rows)} mitigated (a case at the site "
             "already holds the counter-example; ranked out) and "
             f"{sum(bool(r.get('equivalent')) for r in rows)} argued equivalent (EQUIVALENT in degen_scan.py; ranked out); "
             "full records in [findings.jsonl](findings.jsonl).",
             "Sort: not mitigated > ledger C (whole) > board-reached > pattern weight > not mitigated > sites in the body.", "",
             "## Totals per family and pattern", "",
             "| family | targets | cases | errors | " + " | ".join(sorted(WEIGHT_P)) + " | mitigated | equivalent | P4-boundary never tied |",
             "|---" * (7 + len(WEIGHT_P)) + "|"]
    for fam in sorted(stats):
        st = stats[fam]
        lines.append(f"| {fam} | {st['targets']} | {st['cases']} | {st['errors']} | "
                     + " | ".join(str(st.get(p, 0)) for p in sorted(WEIGHT_P))
                     + f" | {st.get('mitigated', 0)} | {st.get('equivalent', 0)} | {st['p4_boundary_never_tied']} |")
    tot = {p: sum(st.get(p, 0) for st in stats.values()) for p in WEIGHT_P}
    lines.append("| **all** | " + str(sum(st["targets"] for st in stats.values())) + " | "
                 + str(sum(st["cases"] for st in stats.values())) + " | " + str(sum(st["errors"] for st in stats.values()))
                 + " | " + " | ".join(str(tot[p]) for p in sorted(WEIGHT_P)) + " | "
                 + str(sum(st.get("mitigated", 0) for st in stats.values())) + " | "
                 + str(sum(st.get("equivalent", 0) for st in stats.values())) + " | "
                 + str(sum(st["p4_boundary_never_tied"] for st in stats.values())) + " |")
    lines += ["", f"## Top {a.top}", "", "| rank | family | body | pattern | site | evidence | mitigated | ledger |",
              "|---|---|---|---|---|---|---|---|"]
    for i, row in enumerate([r for r in rows if not r.get("mitigated")][:a.top], 1):
        led = row["ledger"]
        ls = ("whole" if led["whole"] else "candidate" if led["accepted"] else "none") + (", board" if led["board_reached"] else "")
        lines.append(f"| {i} | {row['family']} | `{row['target']}` | {row['subclass']} | +{row['site']:#x} | {brief(row)} | "
                     f"{','.join(row.get('mitigated_by', [])) or '-'} | {ls} |")
    if errors:
        lines += ["", f"## Scan errors ({len(errors)})", ""] + [f"- {fam} `{t}`: {e}" for fam, t, e in errors[:200]]
    (out / "ranked.md").write_text("\n".join(lines) + "\n")
    print(len(rows), "findings;", len(errors), "errors")


WEIGHT_P = ("P1-indexed", "P1-struct", "P2-propagate", "P2-sign", "P2-unfed", "P2-value-branch", "P3", "P3-mmio", "P4-select")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan")
    s.add_argument("out")
    s.add_argument("--families")
    s.add_argument("--targets")
    s.add_argument("-j", "--jobs", type=int, default=int(os.environ.get("TESTQ_JOBS", "1")))
    s.add_argument("--timing", action="store_true")
    s.add_argument("--flash", action="store_true", help="the libbtdm_app_flash.a ledger bodies instead")
    s.add_argument("--only", help="comma-separated patterns to analyse (p1,p2,p3,p4); default all")
    r = sub.add_parser("rank")
    r.add_argument("inputs", nargs="+")
    r.add_argument("--out", required=True)
    r.add_argument("--top", type=int, default=60)
    a = p.parse_args()
    if a.cmd == "scan":
        cmd_scan(a)
    else:
        cmd_rank(a)


if __name__ == "__main__":
    main()
