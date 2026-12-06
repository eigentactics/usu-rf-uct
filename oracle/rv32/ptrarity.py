#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Function-pointer calls whose pointer type takes fewer registers than the callee reads (ptrarity).

C4-3 (#1340) and C4-4 (#1385) were ledger C that called a table slot through a `void(void)`
pointer type (`((get_index_fn)r_plf_funcs_p[46])()`) where the routine in the slot reads a0.
The compiled C happened to leave its own entry a0 untouched, so it forwarded the value by
accident and every differential run matched retail. Only the source shows it. This check is
static.

For every ledger C source (replacements.json):
  1. compile it as verify.py does (-Os, -ffunction-sections, ...) plus -g;
  2. find every indirect call (icall/itail) and evaluate its target slot symbolically
     (table_links.evaluate), and resolve the slot to the routine retail keeps there
     (table_links.World.resolve: stores, static data, IDF registrations, the osi/phyfun slot
     entries, the BT ROM-table shim);
  3. take the call's source line from the debug line table, and from the source statement there
     the pointer type: a cast `((R (*)(params))expr)(..)`, a typedef'd cast `((name_fn)expr)(..)`,
     or a variable/member of a typedef'd type, resolved against the file and the headers it
     includes; failing a type, the number of arguments at the call (equal for a prototyped type);
     a 64-bit scalar takes two registers;
  4. compare with the routine's registers (table_links.callee_registers: provably read, or
     declared):
       SHORT  the pointer type passes fewer registers than the routine reads (the C4-3 shape);
       LONG   it passes more than the routine declares (informational).
     Variadic pointer types and routines are left out.
  5. for SHORT, the caller's own compiled code at the call says what the missing registers hold:
     "forwarded" (still the caller's entry a<k>: the C forwards by accident) or "dropped"
     (anything else: retail's value is lost).

    source ~/esp/esp-idf/export.sh
    python3 -B oracle/rv32/ptrarity.py OUT.json [-j N] [--sources FILE...]
"""
import argparse
import collections
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

_saved = sys.path[:]
sys.path = [p for p in sys.path if Path(p or ".").resolve() != Path(__file__).resolve().parent]  # rv32-capacity/queue.py
import multiprocessing  # noqa: E402
import multiprocessing.queues  # noqa: E402,F401
from concurrent.futures.process import ProcessPoolExecutor  # noqa: E402
sys.path = _saved

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path[:0] = [str(HERE.parents[1] / "tools"), str(HERE)]  # analysis/ in the development layout
import retail_arity as ra  # noqa: E402
import table_links as tl  # noqa: E402

CC = ["riscv32-esp-elf-gcc", "-march=rv32imc", "-mabi=ilp32", "-Os", "-msmall-data-limit=0", "-ffreestanding",
      "-fno-common", "-ffunction-sections", "-fdata-sections", "-g"]
LINE = re.compile(r"^(/\S+):(\d+)(?: \(discriminator \d+\))?$")
C_TYPES = {"int", "char", "short", "long", "unsigned", "signed", "void", "float", "double", "_Bool", "bool"}
KEYWORDS = {"if", "while", "for", "switch", "sizeof", "__typeof__", "typeof", "_Alignof", "__alignof__"}
TYPEWORD = re.compile(r"^(?:const\s+|volatile\s+|unsigned\s+|signed\s+|struct\s+\w+\s*|union\s+\w+\s*|enum\s+\w+\s*)*"
                      r"(?:[A-Za-z_]\w*)(?:\s*\*\s*(?:const\s*)?)*$")


def sources(ledger=ROOT / "ledger/esp32c3.json"):
    out = set()
    for entry in json.loads(ledger.read_text())["entries"].values():
        s = entry.get("source", "")
        if s.endswith(".c") and (ROOT / s).exists():
            out.add(s)
    return sorted(out)


# --- compiled side ------------------------------------------------------------------------

def preprocess(src):
    """(stripped preprocessed text, {(file, line): offset of that line's text}) of SRC: gcc -E
    puts a macro's whole expansion on the line that uses it, and `# N "file"` markers give
    each output line its source line."""
    p = subprocess.run([*[x for x in CC if x != "-g"], "-E", str(ROOT / src)], capture_output=True, text=True)
    if p.returncode:
        return None, {}
    out, where, pos = [], {}, 0
    cur_file, cur_line = None, 0
    for line in p.stdout.split("\n"):
        m = re.match(r'^#\s+(\d+)\s+"([^"]+)"', line)
        if m:
            cur_line, cur_file = int(m[1]), os.path.realpath(m[2])
            out.append("")
            pos += 1
            continue
        if cur_file is not None:
            where.setdefault((cur_file, cur_line), pos)
            cur_line += 1
        out.append(line)
        pos += len(line) + 1
    return strip("\n".join(out)), where


def compile_dump(src, tmp):
    obj = Path(tmp) / (Path(src).stem + ".o")
    p = subprocess.run([*CC, "-c", str(ROOT / src), "-o", str(obj)], capture_output=True, text=True)
    if p.returncode:
        return None, p.stderr[-400:]
    text = subprocess.run(["riscv32-esp-elf-objdump", "-drl", str(obj)], capture_output=True, text=True,
                          check=True).stdout
    return text, None


def line_map(text):
    """{(section, offset): (file, line)} from `objdump -drl`."""
    out, section, cur = {}, None, None
    for line in text.splitlines():
        m = ra.SECTION.match(line)
        if m:
            section, cur = m[1], None
            continue
        m = LINE.match(line)
        if m:
            cur = (m[1], int(m[2]))
            continue
        m = ra.INSN.match(line)
        if m and section and cur:
            out[(section, int(m[1], 16))] = cur
    return out


def entry_tags(fn):
    """{instruction index of an icall/itail: {a<k>: set of tags}}: 'E<k>' when the register still
    holds the function's entry a<k> on that path."""
    out = {}
    init = {a: frozenset({f"E{k}"}) for k, a in enumerate(ra.AREGS)}

    def step(st, i, info, record):
        kind, rd, uses, base, callee, _ = info
        if record and kind in ("icall", "itail"):
            out[i] = {a: st.get(a, frozenset({"X"})) for a in ra.AREGS}
        st = dict(st)
        if kind in ("call", "icall"):
            for r in ra.CLOBBER:
                st[r] = frozenset({"X"})
        if rd:
            st[rd] = frozenset({"W"})
        return st
    ra._flow(fn, init, step, fn.text_labels)
    return out


def site_values(fn):
    """{instruction index of an icall/itail: {a<k>: symbolic value or '?'}}: table_links' values
    (&sym, *(addr), entry a<k>, constants) plus byte/half loads, at each indirect call, on every
    path (a join of different values is '?'). After a call, a0 is that call's result."""
    out = {}
    init = {f"a{k}": frozenset({(("arg", k), 0)}) for k in range(8)}
    init["sp"] = frozenset({(("sp",), 0)})
    calls = [0]

    def get(st, r):
        v = st.get(r)
        if not v or len(v) != 1:
            return tl.Q
        return next(iter(v))

    def value(ins, rel, st, i):
        if ins.op in ("lbu", "lb", "lhu", "lh") and len(ins.ops) == 2 and not rel:
            m = ra.MEM.match(ins.ops[1])
            b = get(st, m[2]) if m else tl.Q
            if tl._q(b) or b[0][0] in ("hi", "const"):
                return tl.Q
            return ((ins.op, (b[0], b[1] + int(m[1] or "0", 0))), 0)
        return tl._value(ins, rel, st, get)

    def step(st, i, info, record):
        st = {r: (v if len(v) <= 1 else frozenset({tl.Q})) for r, v in st.items()}
        kind, rd, uses, base, callee, _ = info
        ins = fn.insns[i]
        rel = {t: tl._sym(x) for t, x in ins.relocs}
        if record and kind in ("icall", "itail"):
            out[i] = {f"a{k}": fmt_value(get(st, f"a{k}")) for k in range(8)}
        o = dict(st)
        if kind in ("call", "icall"):
            for r in ra.CLOBBER:
                o.pop(r, None)
            o["a0"] = frozenset({(("result", callee or "indirect"), 0)})
        if rd:
            o[rd] = frozenset({value(ins, rel, st, i)})
        return o
    ra._flow(fn, init, step, fn.text_labels)
    return out


def fmt_value(v):
    if tl._q(v):
        return "?"
    base, off = v
    k = base[0]
    if k in ("lbu", "lb", "lhu", "lh"):
        return f"{k}[{fmt_value(base[1])}]" + (f"+{off:#x}" if off else "")
    if k == "result":
        return f"result({base[1]})" + (f"+{off:#x}" if off else "")
    if k == "const":
        return hex(off & 0xffffffff)
    try:
        return tl.fmt(v)
    except Exception:
        return "?"


# --- source side --------------------------------------------------------------------------

def strip(text):
    """Comments and string/char literals blanked, line structure kept."""
    def blank(m):
        return re.sub(r"[^\n]", " ", m[0])
    return re.sub(r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'', blank, text, flags=re.S)


def _close(text, i):
    """Index of the ')' / ']' matching the opener at I."""
    depth, pairs = 0, {"(": ")", "[": "]"}
    want = []
    for j in range(i, len(text)):
        c = text[j]
        if c in "([":
            want.append(pairs[c])
        elif c in ")]":
            if not want:
                return None
            want.pop()
            if not want:
                return j
    return None


def _open(text, j):
    """Index of the '(' / '[' matching the closer at J."""
    depth = 0
    for i in range(j, -1, -1):
        c = text[i]
        if c in ")]":
            depth += 1
        elif c in "([":
            depth -= 1
            if depth == 0:
                return i
    return None


OSI_MEMBERS = {}  # wifi_osi_funcs_t member name -> byte offset (calleeargs_live.osi_members)
PHY_MEMBERS = {}  # struct phy_funcs member name -> byte offset (rate_helpers/phy/phy_funcs.h comments)


def phy_members():
    path = ROOT / "targets/esp32c3/baseline/main/rate_helpers/phy/phy_funcs.h"
    out = {}
    if path.exists():
        for m in re.finditer(r"^\s*\w+\s+([A-Za-z_]\w*)\s*;\s*/\*\s*(0x[0-9a-fA-F]+)", path.read_text(), re.M):
            out[m[1]] = int(m[2], 16)
    return out


def member_offset(callee, slot):
    """The byte offset of a member named in a callee expression (`g_osi_funcs_p->_timer_arm`,
    `g_phyFuns->i2c_write`, `__builtin_offsetof(struct wifi_osi_funcs, _timer_done)`) when the
    slot is in that table, or None."""
    m = re.search(r"__builtin_offsetof\s*\(\s*struct\s+\w+\s*,\s*([A-Za-z_]\w*)\s*\)", callee) or \
        re.search(r"(?:->|\.)\s*([A-Za-z_]\w*)\s*\)*$", callee)
    if not m:
        return None
    base = slot[0]
    if base[0] == "load" and not tl._q(base[1]) and base[1][0][0] == "sym":
        table = {"g_osi_funcs_p": OSI_MEMBERS, "g_phyFuns": PHY_MEMBERS}.get(base[1][0][1])
        if table:
            return table.get(m[1])
    return None


def index_bytes(callee):
    """The byte offset a callee expression indexes a word table at (`r_ip_funcs_p[1872 / 4]`,
    `((t)[(340) / 4])`), or None."""
    m = re.findall(r"\[([^\[\]]*)\]", callee)
    if not m:
        # an accessor given the byte offset: slot(ip_table(), 1096), adv_entry(&t, 1920),
        # read_entry(read_table(&t), (228)), (uintptr_t)(table) + ((1668))
        n = re.findall(r"(?:,|\+)\s*\(*\s*(\d+)[uU]?\s*\)*\s*\)*\s*$", callee.replace("\n", " "))
        return int(n[-1]) if n and int(n[-1]) % 4 == 0 else None
    expr = re.sub(r"sizeof\s*\(\s*void\s*\*\s*\)", "4", m[-1])
    expr = re.sub(r"(?<=\d)[uUlL]+", "", expr)
    if not re.fullmatch(r"[\d\s+\-*/()x a-fA-F]*", expr) or re.search(r"[a-wyzA-Z]", expr.replace("0x", "")):
        return None
    try:
        return int(eval(expr.replace("/", "//"), {"__builtins__": {}})) * 4
    except Exception:
        return None


def split_args(inner):
    if not inner.strip() or inner.strip() == "void":
        return []
    out, depth, cur = [], 0, ""
    for c in inner:
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        if c == "," and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += c
    out.append(cur)
    return [x.strip() for x in out]


class SourceTypes:
    """Typedefs of function-pointer types visible in a source file (the file and the local
    headers it includes, recursively), and declared types of variables/struct members."""

    def __init__(self, path=None, text=None):
        self.texts = [text] if text is not None else []
        if path is not None:
            self._load(Path(path), set())
        joined = "\n".join(self.texts)
        self.fn_typedefs = {m[2]: (m[1], m[3]) for m in re.finditer(
            r"\btypedef\s+([^;{}()]*?)\(\s*\*\s*([A-Za-z_]\w*)\s*\)\s*\(([^;]*?)\)\s*;", joined)}
        self.decls = collections.defaultdict(set)  # name -> declared type names
        for m in re.finditer(r"\b([A-Za-z_]\w*)\s+(?:const\s+)?([A-Za-z_]\w*)\s*(?:=|;|,|\))", joined):
            if m[1] in self.fn_typedefs:
                self.decls[m[2]].add(m[1])
        self.ptr_decls = {m[2]: m[3] for m in re.finditer(
            r"\b([^;{}()]*?)\(\s*\*\s*([A-Za-z_]\w*)\s*\)\s*\(([^;{}]*?)\)\s*[;=,]", joined)}

    def _load(self, path, seen):
        if path in seen or not path.exists():
            return
        seen.add(path)
        text = strip(path.read_text(errors="replace"))
        self.texts.append(text)
        for inc in re.findall(r'#\s*include\s+"([^"]+)"', path.read_text(errors="replace")):
            self._load(path.parent / inc, seen)

    def params_of_callee_text(self, callee):
        """(params text or None, how) of the pointer type the callee expression is called through."""
        c = callee.strip()
        while c.startswith("(") and _close(c, 0) == len(c) - 1:
            c = c[1:-1].strip()
        m = re.match(r"^\(\s*([^()]*?)\(\s*\*\s*\)\s*\((.*?)\)\s*\)", c, re.S)  # (R (*)(params)) expr
        if m:
            return m[2], "cast"
        m = re.match(r"^\(\s*(?:const\s+)?([A-Za-z_]\w*)\s*\)", c)  # (name_fn) expr
        if m and m[1] in self.fn_typedefs:
            return self.fn_typedefs[m[1]][1], f"typedef {m[1]}"
        m = re.match(r"^[A-Za-z_]\w*\s*\((.*)\)$", c, re.S)  # a macro naming the type: SLOT(table, 600, update_fn)
        if m:
            for t in re.findall(r"[A-Za-z_]\w*", m[1]):
                if t in self.fn_typedefs:
                    return self.fn_typedefs[t][1], f"typedef {t} (macro argument)"
        m = re.search(r"(?:->|\.)\s*([A-Za-z_]\w*)$", c) or re.match(r"^([A-Za-z_]\w*)$", c)
        if m:
            name = m[1]
            ts = sorted(self.decls.get(name, ()))
            if ts:
                note = f"{name}" if len(ts) == 1 else f"{name}, declared {len(ts)} ways"
                return self.fn_typedefs[ts[0]][1], f"typedef {ts[0]} ({note})"
            if name in self.ptr_decls:
                return self.ptr_decls[name], f"declared ({name})"
        return None, None


def indirect_calls(text, i, pointers=None, end=None):
    """[(callee text, args list)] of the calls through a pointer in the statement starting at
    offset I of the stripped TEXT (preprocessed, so macros are expanded)."""
    # the statement: to the first ';' or '{' at depth 0 after the line start
    depth, j = 0, i
    while j < len(text):
        c = text[j]
        if c in "([":
            depth += 1
        elif c in ")]":
            depth -= 1
        elif c in ";{" and depth <= 0 and end is None:
            break
        if end is not None and j + 1 >= end and depth <= 0:
            j += 1
            break  # the source line's whole text (a macro's expansion), parentheses balanced
        j += 1
    stmt = text[i:j]
    out = []
    if re.match(r"^\s*(?:__asm__|asm|__asm)\b", stmt) or re.search(r"\b(?:__asm__|__asm)\s*(?:volatile|__volatile__)?\s*\(", stmt):
        return [("__asm__", None)]  # an inline-asm call: its registers are explicit operands
    for k, c in enumerate(stmt):
        if c != "(":
            continue
        prev = stmt[:k].rstrip()
        if not prev:
            continue
        if prev[-1] in ")]":
            o = _open(prev, len(prev) - 1)
            if o is None:
                continue
            group = prev[o:]
            before = prev[:o].rstrip()
            kw = re.search(r"([A-Za-z_]\w*)$", before)
            if kw and kw[1] in KEYWORDS:
                continue
            inner = group[1:-1].strip()
            if re.fullmatch(r"\*\s*\w*", inner):
                continue  # `(*)(params)` / `(*name)(params)`: a function-pointer type's parameter list
            if re.fullmatch(r"(?:const\s+|volatile\s+)*[\w\s\*]+\(\s*\*\s*(?:const\s+|volatile\s+)?\w*\s*\)\s*\(.*\)", inner, re.S):
                continue  # `(R (*)(params))(expr)`: a cast to a function-pointer type, not a call
            if prev[-1] == ")" and "(" not in inner and (
                    (TYPEWORD.match(inner or "x") and (" " in inner or "*" in inner or inner in C_TYPES
                                                       or inner.endswith("_t") or inner.endswith("_fn")))
                    or re.fullmatch(r"[\w\s*]+\*", inner)):
                continue  # a cast `(uint32_t)(expr)`, `(void *volatile *)(table)`
            if kw and kw[1] in ("return", "else", "do", "case", "goto"):
                callee = group
            elif kw and not before.endswith(("->", ".")) and prev[-1] == ")":
                # `f(x)(y)` / a macro call followed by a call: the callee is `f(x)`
                callee = before[kw.start():] + group
            elif prev[-1] == "]":
                m = re.search(r"([A-Za-z_][\w.\->\[\]]*)$", before)
                callee = (m[1] if m else "") + group
            else:
                callee = group
        else:
            m = re.search(r"((?:[A-Za-z_]\w*\s*(?:->|\.)\s*)*[A-Za-z_]\w*)$", prev)
            if not m or m[1] in KEYWORDS or m[1] in ("return", "else", "do", "case"):
                continue
            # a plain name is a direct call (or a macro) unless it is a declared pointer;
            # a member access `x->m(` / `x.m(` is a call through a pointer member
            if not re.search(r"(?:->|\.)", m[1]) and not (pointers and m[1] in pointers):
                continue
            callee = m[1]
        e = _close(stmt, k)
        if e is None:
            continue
        out.append((e, callee, split_args(stmt[k + 1:e])))
    # calls complete in the order their argument lists close: an inner call (a timestamp
    # inside a log call's arguments) runs first, as the instructions do
    return [(c, a) for _e, c, a in sorted(out, key=lambda x: x[0])]


# --- per source ---------------------------------------------------------------------------

ALLOWLIST = HERE / "ptrarity_allowlist.json"
DEPLOY = ROOT / "tools/security/daybreak-review-01/deploy-c-bodies-8e794f13.txt"  # coord-7, #1368
ALLOW_ABOUT = ("Function-pointer calls whose pointer type passes fewer registers than the routine in the slot "
               "reads (ptrarity.py SHORT). Each entry is reviewed and has a reason; ptrarity.py --check (and "
               "tools/test_ptrarity.py) fails on a new SHORT call, a stale entry or a missing reason. Keys: "
               "source|function|slot.")


def key_of(f):
    return f"{f['source']}|{f['function']}|{f['slot']}"


_W = {}  # the loaded world, inherited by forked workers


def analyse(src):
    world, idf, regs_of = _W["world"], _W["idf"], _W["regs_of"]
    out = dict(source=src, calls=[], skipped=[])
    with tempfile.TemporaryDirectory() as tmp:
        text, err = compile_dump(src, tmp)
    if text is None:
        out["error"] = err
        return out
    lines = line_map(text)
    funcs = ra.parse(text, Path(src).name)
    labels = {lb for f in funcs for lb in f.labels}
    for f in funcs:
        f.text_labels, f.jump_tables = labels, {}
    pre, where = preprocess(src)
    pre_types = SourceTypes(text=pre) if pre is not None else None
    stext = {}
    types = {}
    for fn in funcs:
        sites, _ = tl.evaluate(fn)
        tags = entry_tags(fn)
        values = site_values(fn)
        by_line = collections.defaultdict(list)
        for kind, i, _nxt, target in sites:
            slot = tl.slot_of(target)
            loc = lines.get((fn.section, fn.insns[i].off))
            by_line[loc].append((i, slot, target))
        for loc, group in by_line.items():
            if loc is None:
                out["skipped"].append(dict(function=fn.name, why="no line"))
                continue
            path, ln = loc
            if path not in stext:
                try:
                    stext[path] = strip(Path(path).read_text(errors="replace"))
                    types[path] = SourceTypes(path)
                except OSError:
                    stext[path] = None
            if stext[path] is None:
                continue
            key = (os.path.realpath(path), ln)
            if pre is not None and key in where:
                ty, text_used, off = pre_types, pre, where[key]
                end = where.get((key[0], ln + 1))
            else:
                lines_ = stext[path].split("\n")
                ty, text_used, off = types[path], stext[path], sum(len(x) + 1 for x in lines_[:ln - 1])
                end = None
            calls = indirect_calls(text_used, off, set(ty.decls) | set(ty.ptr_decls), end)
            for n, (i, slot, target) in enumerate(group):
                rec = dict(function=fn.name, file=os.path.relpath(path, ROOT), line=ln, slot=tl.fmt(slot) if slot else tl.fmt(target))
                if slot is None:
                    continue  # not a table slot (a callback argument, a computed target)
                callees = world.resolve(slot, None, idf)
                if not callees:
                    continue
                rec["callees"] = {F: s[:160] for F, s in sorted(callees.items())}
                if calls and calls[0][0] == "__asm__":
                    rec["inline_asm"] = True
                    out["calls"].append(rec)
                    continue
                by_slot = [c for c in calls if slot is not None and slot[1] is not None
                           and (index_bytes(c[0]) == slot[1] or member_offset(c[0], slot) == slot[1])]
                if len(calls) == len(group) and not (len(by_slot) == 1 and by_slot[0] != calls[n]):
                    callee_text, args = calls[n]
                elif len(by_slot) == 1:
                    callee_text, args = by_slot[0]
                elif len({len(a) for _c, a in calls}) == 1 and calls:
                    callee_text, args = calls[0]
                else:
                    rec["ambiguous"] = [c for c, _a in calls]
                    # Whichever call it is, can any of them be SHORT? Every candidate's register
                    # count against the routine's registers: none short is a safe answer.
                    info = [regs_of(F) for F in callees]
                    if calls and all(x is not None for x in info):
                        reads = set.intersection(*(set(r["regs"]) for r in info))
                        need = max(reads) + 1 if reads else 0
                        counts = []
                        for c, a in calls:
                            prm, _h = ty.params_of_callee_text(c)
                            counts.append(tl.declared_regs(prm) if prm is not None else len(a))
                        rec["candidate_regs"] = counts
                        rec["any_short"] = any(n is not None and n < need for n in counts)
                    out["calls"].append(rec)
                    continue
                params, how = ty.params_of_callee_text(callee_text)
                n_params = None if params is None else len([x for x in params.split(",") if x.strip() not in ("", "void")])
                # A cast (or a typedef named in the callee expression) is the call's type. A type
                # found by a variable's name can be the wrong declaration when one file declares
                # the name twice: there the argument count wins.
                by_name = bool(how) and "ways)" in how
                if params is not None and ("..." in params or n_params == len(args) or not by_name):
                    n_regs = tl.declared_regs(params)
                    rec.update(pointer=f"{how}: ({' '.join(params.split())})", passed=n_regs)
                else:
                    # no type, or a type the arguments contradict (a name declared twice with
                    # different types in one file): a prototyped call passes one value per argument
                    rec.update(pointer=f"argument count ({len(args)})", passed=len(args))
                rec["call"] = " ".join((callee_text + "(" + ", ".join(args) + ")").split())[:200]
                if rec["passed"] is None:
                    rec["variadic"] = True
                    out["calls"].append(rec)
                    continue
                info = [regs_of(F) for F in callees]
                if any(x is None for x in info):
                    rec["callee_regs"] = None
                    out["calls"].append(rec)
                    continue
                reads = sorted(set.intersection(*(set(r["regs"]) for r in info)))
                declared = [r["declared"] for r in info if r["declared"] is not None]
                rec.update(callee_regs=reads, regs_from=sorted({r["how"] for r in info}),
                           declared=min(declared) if declared else None)
                if reads and max(reads) + 1 > rec["passed"]:
                    rec["finding"] = "SHORT"
                    t = tags.get(i, {})
                    cvals = values.get(i, {})
                    rec["missing"] = {f"a{k}": sorted(t.get(f"a{k}", ())) for k in range(rec["passed"], max(reads) + 1)}
                    rec["c_values"] = {a: cvals.get(a, "?") for a in rec["missing"]}
                    rec["at_call"] = "forwarded" if all(v == [f"E{k}"] for k, v in
                                                          ((int(a[1]), v) for a, v in rec["missing"].items())) else "dropped"
                elif rec["declared"] is not None and rec["passed"] > rec["declared"]:
                    rec["finding"] = "LONG"
                out["calls"].append(rec)
    return out


def triage(findings, world, deploy=None):
    """Per SHORT finding: what the retail body of the same name leaves in the missing registers
    at its call through the same slot, and the shape that gives:
      forwarded-by-accident  both still hold the function's entry a<k> (the C4-3 / C4-4 shape:
                             retail forwards an argument the C's types do not carry);
      result-by-accident     both hold the previous call's a0;
      set-by-retail          retail wrote the register in the body (for any purpose) and it
                             reaches the call.
    and `status` compares the symbolic values each side leaves: latent (same), live (different),
    or unknown.
    Ledger keys of the source are listed, with DEPLOY when the deployment image links them."""
    keys = collections.defaultdict(list)
    for k, v in json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"].items():
        keys[v.get("source", "")].append(k)
    dep = set()
    if deploy:
        for line in Path(deploy).read_text().splitlines():
            if line.strip() and not line.startswith("#"):
                dep.add(line.split("\t")[0])
    for f in findings:
        f["ledger_keys"] = sorted(keys.get(f["source"], ()))
        # The V1/V2 image runs the ROM+IRAM controller; the flash shim is absent, so a
        # btdm_flash:: key there is a name match only (#1433). DEPLOY: a rate_helpers/ source
        # whose (unprefixed) ledger key the image links.
        f["deploy"] = (f["source"].startswith("targets/esp32c3/baseline/main/rate_helpers/")
                       and any(k in dep for k in f["ledger_keys"] if "::" not in k)) if deploy else None
        if f["finding"] != "SHORT":
            continue
        retail, retail_vals = [], []
        for rf in world.by_name.get(f["function"], []):
            sites, _ = world.eval(rf)
            tags = entry_tags(rf)
            vals = site_values(rf)
            for _kind, i, _n, t in sites:
                s = tl.slot_of(t)
                if s and tl.fmt(s) == f["slot"]:
                    retail.append({a: sorted(tags[i].get(a, ())) for a in f["missing"]})
                    retail_vals.append({a: vals[i][a] for a in f["missing"]})
        f["retail_at_call"] = retail
        # Values, not only tags: what each side leaves in each missing register.
        f["retail_values"] = retail_vals
        if not retail:
            f["shape"] = "no retail call through this slot in a body of that name"
        elif all(v == [f"E{a[1]}"] for a, v in f["missing"].items()) and all(r == f["missing"] for r in retail):
            f["shape"] = "forwarded-by-accident"
        elif list(f["missing"]) == ["a0"] and all(r["a0"] == ["X"] for r in retail) and f["missing"]["a0"] == ["X"]:
            f["shape"] = "result-by-accident"
        else:
            f["shape"] = "set-by-retail"
        # Retail passes every missing register (whatever it was set for); the C's type does not.
        # Same symbolic value in the compiled C: latent (matches by accident); otherwise live.
        cv = f.get("c_values", {})
        pairs = [(rv.get(a), cv.get(a)) for rv in retail_vals for a in f["missing"]]
        if pairs and all(r == c and c not in (None, "?") for r, c in pairs):
            f["status"] = "latent: the compiled C leaves the same symbolic value as retail"
        elif any(r not in (None, "?") and c not in (None, "?") and r != c for r, c in pairs):
            f["status"] = "live: the compiled C leaves a different value than retail"
        else:
            f["status"] = "unknown statically: a value on one side is not tracked (see c_values/retail_values)"


def build_world():
    import catalog
    world = tl.World([tl.IDF / rel for rel, _sha in catalog.PINNED_ARCHIVES.values() if (tl.IDF / rel).exists()])
    idf = tl.Idf()
    live = json.loads(tl.LIVE.read_text())
    btdm = json.loads((HERE / "calleeargs_btdm.json").read_text())
    snapshot = json.loads(tl.OUT.read_text()).get("idf_image", {})
    cdefs = tl.c_definitions()
    cdecl = {}
    import extern_arity_audit as eaa
    for d in sorted((ROOT / "targets/esp32c3/baseline/main").glob("*_helpers")):
        for path in sorted(d.glob("*.c")):
            for name, n, is_def, params, body in eaa.prototypes(path):
                if is_def and name == path.stem and n is not None:
                    names = [x for x in eaa.param_names(params) if x]
                    if not (names and all(re.match(r"^a[0-7]$", x) for x in names)):
                        cdecl.setdefault(name, n)
    prefix = {p: tl.SLOT_TABLES[p][0] for p in tl.SLOT_TABLES}
    shim_slot = {F: f"{prefix[p]}{o}" for (p, o), F in world.shim.items()}
    shim_names = set(world.shim.values())

    def regs_of(F):
        """{'regs', 'how', 'declared'} of a routine, or None: as table_links.generate's reads()."""
        declared = cdecl.get(F)
        if re.match(r"^(osi|phyfun)_slot_\d+$", F):
            r, how = live.get(F), "calleeargs_live slot"
        elif re.match(r"^(ip|mod|plf|hli|coex)_slot_\d+$", F):
            r, how = btdm.get(F), "calleeargs_btdm slot"
        elif F in world.func_names or F in shim_names:
            r, how = live.get(F), "calleeargs_live (retail reads)"
            if r is None and F in shim_slot:
                r, how = btdm.get(shim_slot[F]), f"calleeargs_btdm {shim_slot[F]}"
            if r is None and F in cdefs:
                r, how = list(range(cdefs[F])), "declared: C definition's used parameters"
            if r is None and F in world.func_names:
                r, how = [], "calleeargs_live (no register read)"
        else:
            r = snapshot.get("reads", {}).get(F)
            n = tl.idf_decl(idf, F)
            declared = n if n is not None else declared
            how = "IDF routine in the diagnostic image"
            if r is not None and n is not None:
                r = [k for k in r if k < n]
            elif r is None and n is not None:
                r, how = list(range(n)), "declared: IDF prototype"
        if r is None:
            return None
        return dict(regs=r, how=how, declared=declared)
    # precompute for every routine any slot can name, so workers need no archives
    names = set(world.shim.values()) | {F for v in world.stored.values() for F, _s in v}
    table = {F: regs_of(F) for F in names}
    return world, idf, regs_of, table


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out", nargs="?", type=Path, default=None)
    ap.add_argument("--check", action="store_true",
                    help="exit 1 on a SHORT call the allowlist does not name, a stale entry, or an entry with no reason")
    ap.add_argument("--write-allowlist", action="store_true",
                    help="rewrite the allowlist from this run, keeping each kept entry's reason")
    ap.add_argument("-j", "--jobs", type=int, default=int(os.environ.get("TESTQ_JOBS", os.cpu_count() or 1)))
    ap.add_argument("--sources", nargs="*", help="these source paths instead of every ledger source")
    ap.add_argument("--deploy", type=Path, default=DEPLOY,
                    help="ledger keys the deployment image links as our C (tab-separated, key first)")
    args = ap.parse_args()
    srcs = args.sources or sources()
    world, idf, regs_of, _table = build_world()
    import calleeargs_live
    OSI_MEMBERS.update({name: off for off, (name, _r) in calleeargs_live.osi_members().items()})
    PHY_MEMBERS.update(phy_members())
    _W.update(world=world, idf=idf, regs_of=regs_of)
    if args.jobs > 1 and len(srcs) > 4:
        ctx = multiprocessing.get_context("fork")  # workers inherit the loaded world
        with ProcessPoolExecutor(args.jobs, mp_context=ctx) as ex:
            results = list(ex.map(analyse, srcs, chunksize=8))
    else:
        results = [analyse(s) for s in srcs]
    findings = [dict(c, source=r["source"]) for r in results for c in r["calls"] if c.get("finding")]
    triage(findings, world, args.deploy if args.deploy and Path(args.deploy).exists() else None)
    out = dict(sources=len(srcs), compile_errors=[dict(source=r["source"], error=r["error"]) for r in results if "error" in r],
               table_calls=sum(len(r["calls"]) for r in results),
               ambiguous=[dict(c, source=r["source"]) for r in results for c in r["calls"] if "ambiguous" in c],
               unpaired_calls_no_line=sum(len(r["skipped"]) for r in results),
               findings=findings)
    if args.out:
        Path(args.out).write_text(json.dumps(out, indent=1) + "\n")
    c = collections.Counter(f["finding"] for f in findings)
    print(f"{len(srcs)} sources, {out['table_calls']} table calls, {len(out['compile_errors'])} compile errors, "
          f"{len(out['ambiguous'])} ambiguous; findings {dict(c)}")
    short = {key_of(f): f for f in findings if f["finding"] == "SHORT"}
    allow = json.loads(ALLOWLIST.read_text()) if ALLOWLIST.exists() else {"entries": {}}
    if args.write_allowlist:
        entries = {}
        for k, f in sorted(short.items()):
            old = allow["entries"].get(k, {})
            entries[k] = dict(reason=old.get("reason", "TODO: triage"), shape=f.get("shape"), deploy=f.get("deploy"),
                              line=f"{f['file']}:{f['line']}", pointer=f["pointer"], passed=f["passed"],
                              callee=sorted(f["callees"]), callee_regs=f["callee_regs"], regs_from=f["regs_from"])
        ALLOWLIST.write_text(json.dumps(dict(about=allow.get("about", ALLOW_ABOUT), entries=entries), indent=1) + "\n")
        print(f"allowlist: {len(entries)} entries")
    if args.check:
        bad = []
        for k in sorted(set(short) - set(allow["entries"])):
            f = short[k]
            bad.append(f"NEW SHORT {k}: {f['file']}:{f['line']} {f['pointer']} passes {f['passed']}, "
                       f"{sorted(f['callees'])} reads {f['callee_regs']} ({f.get('shape')})")
        for k in sorted(set(allow["entries"]) - set(short)):
            bad.append(f"STALE {k}: no longer SHORT (fixed?): remove it from the allowlist")
        for k, e in allow["entries"].items():
            if not (isinstance(e.get("reason"), str) and len(e["reason"].strip()) > 20 and not e["reason"].startswith("TODO")):
                bad.append(f"NO REASON {k}")
        print("\n".join(bad) if bad else "ptrarity: every SHORT call is allowlisted with a reason")
        return 1 if bad else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
