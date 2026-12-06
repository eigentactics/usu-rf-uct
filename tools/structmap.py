#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Recover data-structure field maps from RV32 object code.

For every function in a set of RV32 objects (by default the pinned retail
libnet80211.a), track registers that hold the address of a global object, or a
pointer loaded from one, and record each load/store as a field access:

    g_ic+0x10           lw   (read by 31 functions)  -> pointer
    *(g_ic+0x10)+0x1c   lbu  (read by 4, written by 1)

Output is JSON keyed by access path ("g_ic", "g_ic.0x10" for the object that
g_ic+0x10 points to, ...). Run it on the retail archive to get the ground-truth
layout, and on compiled reconstructions to check that refactored C still makes
exactly the same accesses.

    python3 -B tools/structmap.py --output local/structmap/retail.json
    python3 -B tools/structmap.py --objects build/.../rate_helpers/*.obj --output local/structmap/source.json

The tracking is intra-procedural and conservative: unknown values clear a
register, calls clobber caller-saved registers, and block labels keep only
callee-saved registers. It finds fields, not every access.
"""
import argparse
import hashlib
import json
import re
import subprocess
import tempfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = sorted(Path.home().glob(".espressif/tools/riscv32-esp-elf/*/riscv32-esp-elf/bin"))
DEFAULT_ARCHIVE = Path.home() / "esp/esp-idf/components/esp_wifi/lib/esp32c3/libnet80211.a"
PINNED = "ce1d11b74e544258c206275be6176366a24528e53190dd8fa310f78436791290"

INSN = re.compile(r"^\s+([0-9a-f]+):\t(\S+)(?:\t(.*?))?(?:\s+#.*)?$")
RELOC = re.compile(r"^\s+([0-9a-f]+): (R_RISCV_\w+)\t(.+)$")
LABEL = re.compile(r"^[0-9a-f]+ <(.+)>:$")
SECTION = re.compile(r"^Disassembly of section (\S+):$")
MEM = re.compile(r"^(-?\w+)\((\w+)\)$")
LOADS = {"lb": (1, True), "lbu": (1, False), "lh": (2, True), "lhu": (2, False), "lw": (4, None)}
STORES = {"sb": 1, "sh": 2, "sw": 4}
CALLEE_SAVED = {"sp", "gp", "tp", "s0", "s1"} | {f"s{i}" for i in range(2, 12)}
NO_DEST = {"j", "jr", "ret", "nop", "ebreak", "ecall", "fence", "beq", "bne", "blt", "bge", "bltu", "bgeu",
           "beqz", "bnez", "blez", "bgez", "bltz", "bgtz", "bgt", "ble", "bgtu", "bleu", "csrw", "csrs", "csrc"}
MAX_DEPTH = 3
SUFFIX = re.compile(r"(\.(constprop|isra|part)\.\d+)+$")


def tool(name):
    return str(TOOLS[-1] / f"riscv32-esp-elf-{name}")


def parse_int(text):
    return int(text, 0)


class SymbolTable:
    """Resolve relocation targets (globals or local anchors) to (object, offset)."""

    def __init__(self, obj):
        self.locals = {}          # name -> (section, value)
        self.objects = defaultdict(list)  # section -> [(value, size, name)]
        sections = {}
        for line in subprocess.run([tool("readelf"), "-SW", str(obj)], capture_output=True, text=True,
                                   check=True).stdout.splitlines():
            m = re.match(r"\s*\[\s*(\d+)\]\s+(\S+)", line)
            if m:
                sections[m.group(1)] = m.group(2)
        for line in subprocess.run([tool("readelf"), "-sW", str(obj)], capture_output=True, text=True,
                                   check=True).stdout.splitlines():
            parts = line.split()
            if len(parts) < 8 or not parts[0].endswith(":") or parts[6] not in sections:
                continue
            value, size, kind, name = int(parts[1], 16), int(parts[2], 0), parts[3], parts[7]
            section = sections[parts[6]]
            if section.startswith((".text", ".iram", ".wifi")) and kind != "OBJECT":
                continue
            self.locals[name] = (section, value)
            if kind == "OBJECT":
                self.objects[section].append((value, size, name))

    def resolve(self, target):
        match = re.fullmatch(r"(.+?)(?:([+-])0x([0-9a-f]+))?", target)
        name, sign, addend = match.group(1), match.group(2), int(match.group(3) or "0", 16)
        addend = -addend if sign == "-" else addend
        if name not in self.locals:
            return name, addend  # external global, e.g. g_ic from another member
        section, value = self.locals[name]
        where = value + addend
        best = None
        for start, size, obj in self.objects.get(section, ()):
            if start <= where < start + max(size, 1) and not obj.startswith(".L"):
                best = (obj, where - start)
        if best:
            return best
        return f"{section}+0x{value:x}", addend


class Fields:
    def __init__(self):
        self.map = defaultdict(lambda: defaultdict(lambda: dict(widths=set(), signed=set(), reads=set(),
                                                                 writes=set(), pointer=False)))

    def record(self, path, offset, width, signed, function, write):
        field = self.map[path][offset]
        field["widths"].add(width)
        if signed is not None:
            field["signed"].add(signed)
        (field["writes"] if write else field["reads"]).add(function)

    def mark_pointer(self, path, offset):
        self.map[path][offset]["pointer"] = True

    def as_json(self):
        out = {}
        for path in sorted(self.map):
            out[path] = {f"0x{off:x}": dict(widths=sorted(f["widths"]), signed=sorted(f["signed"]),
                                            pointer=f["pointer"], reads=sorted(f["reads"]), writes=sorted(f["writes"]))
                         for off, f in sorted(self.map[path].items())}
        return out


def path_name(path):
    return path[0] + "".join(f".0x{p:x}" for p in path[1:])


BRANCH_RELOCS = ("R_RISCV_BRANCH", "R_RISCV_JAL", "R_RISCV_RVC_BRANCH", "R_RISCV_RVC_JUMP")
CALL_RELOCS = ("R_RISCV_CALL", "R_RISCV_CALL_PLT")


def scan_object(obj, member, fields, only_objects=None, owner=None):
    symbols = SymbolTable(obj)
    out = subprocess.run([tool("objdump"), "-dr", "--no-show-raw-insn", str(obj)],
                         capture_output=True, text=True, check=True).stdout
    lines = out.splitlines()
    relocs = defaultdict(list)
    labels = defaultdict(dict)       # section -> label -> address
    targets = defaultdict(set)       # section -> branch-target addresses
    section = None
    for line in lines:
        if (s := SECTION.match(line)):
            section = s.group(1)
        elif (m := RELOC.match(line)):
            relocs[(section, int(m.group(1), 16))].append((m.group(2), m.group(3)))
        elif (label := re.match(r"^([0-9a-f]+) <(.+)>:$", line)):
            labels[section][label.group(2)] = int(label.group(1), 16)
    for (sec, _), entries in relocs.items():
        for kind, target in entries:
            if kind in BRANCH_RELOCS and target in labels[sec]:
                targets[sec].add(labels[sec][target])
    summaries = {}
    for record in (False, True):  # first pass learns what each function returns
        returns = defaultdict(set)
        _walk(lines, relocs, targets, symbols, fields, only_objects, summaries, returns, record, owner)
        summaries = {fn: next(iter(states)) for fn, states in returns.items()
                     if len(states) == 1 and None not in states}
    # Pointer fields: any path whose prefix is a loaded word.
    for path in list(fields.map):
        parts = path.split(".0x")
        for depth in range(1, len(parts)):
            parent = ".0x".join(parts[:depth])
            fields.mark_pointer(parent, int(parts[depth], 16))


def _walk(lines, relocs, targets, symbols, fields, only_objects, summaries, returns, record, owner=None):
    regs, stack, function, section, pending = {}, {}, None, None, None
    for line in lines:
        if (s := SECTION.match(line)):
            section, function, regs, stack = s.group(1), None, {}, {}
            continue
        if (label := LABEL.match(line)):
            if function is None and not label.group(1).startswith(".L"):
                function = SUFFIX.sub("", label.group(1))  # first symbol in the section names the function
            continue
        m = INSN.match(line)
        if not m or function is None:
            continue
        addr, op, args = int(m.group(1), 16), m.group(2), (m.group(3) or "").replace(" ", "")
        if addr in targets[section]:
            regs = {r: v for r, v in regs.items() if r in CALLEE_SAVED}
        ops = args.split(",") if args else []
        rel = relocs.get((section, addr), [])
        hi = next((t for k, t in rel if k == "R_RISCV_HI20"), None)
        lo = next((t for k, t in rel if k in ("R_RISCV_LO12_I", "R_RISCV_LO12_S")), None)
        call = next((t for k, t in rel if k in CALL_RELOCS), None)

        if op == "lui" and hi:
            regs[ops[0]] = ("hi",) + symbols.resolve(hi)
            continue
        if op in ("addi", "mv") and lo:
            obj_name, off = symbols.resolve(lo)
            regs[ops[0]] = ((obj_name,), off)
            continue
        if op in LOADS or op in STORES:
            mem = MEM.match(ops[1]) if len(ops) == 2 else None
            if not mem:
                regs.pop(ops[0], None)
                continue
            imm, base = parse_int(mem.group(1)), mem.group(2)
            if base == "sp" and not lo:
                if op == "lw":
                    if imm in stack:
                        regs[ops[0]] = stack[imm]
                    else:
                        regs.pop(ops[0], None)
                elif op == "sw":
                    if ops[0] in regs and regs[ops[0]][0] != "hi":
                        stack[imm] = regs[ops[0]]
                    else:
                        stack.pop(imm, None)
                elif op in LOADS:
                    regs.pop(ops[0], None)
                continue
            if lo:
                obj_name, off = symbols.resolve(lo)
                path, offset = (obj_name,), off
            else:
                state = regs.get(base)
                if not state or state[0] == "hi":
                    if op in LOADS:
                        regs.pop(ops[0], None)
                    continue
                path, offset = state[0], state[1] + imm
            if only_objects and path[0] not in only_objects:
                if op in LOADS:
                    regs.pop(ops[0], None)
                continue
            name = path_name(path)
            if op in LOADS:
                width, signed = LOADS[op]
                if record:
                    fields.record(name, offset, width, signed, owner or function, False)
                if op == "lw" and len(path) < MAX_DEPTH:
                    regs[ops[0]] = (path + (offset,), 0)
                else:
                    regs.pop(ops[0], None)
            elif record:
                fields.record(name, offset, STORES[op], None, owner or function, True)
            continue
        if op == "addi" and len(ops) == 3:
            state = regs.get(ops[1])
            try:
                imm = parse_int(ops[2])
            except ValueError:
                state = None
            if state and state[0] != "hi":
                regs[ops[0]] = (state[0], state[1] + imm)
            else:
                regs.pop(ops[0], None)
            continue
        if op == "mv" and len(ops) == 2:
            if ops[1] in regs:
                regs[ops[0]] = regs[ops[1]]
            else:
                regs.pop(ops[0], None)
            continue
        if op in ("ret",) or (op == "jr" and ops == ["ra"]):
            returns[function].add(regs.get("a0"))
            continue
        if call and op == "auipc":  # auipc+jalr pair: apply the callee's summary after the jalr
            pending = summaries.get(SUFFIX.sub("", call))
            continue
        if call or op in ("jal", "jalr", "call", "tail"):
            regs = {r: v for r, v in regs.items() if r in CALLEE_SAVED}
            summary = summaries.get(SUFFIX.sub("", call)) if call else pending
            if summary:
                regs["a0"] = summary
            pending = None
            continue
        if op not in NO_DEST and ops:
            regs.pop(ops[0], None)


def per_function(data, roots):
    """{function: {(path, offset, width, 'r'|'w')}} restricted to named root objects."""
    out = defaultdict(set)
    for path, entries in data.items():
        if path.split(".0x")[0] not in roots:
            continue
        for off, field in entries.items():
            for width in field["widths"]:
                for fn in field["reads"]:
                    out[fn].add((path, off, width, "r"))
                for fn in field["writes"]:
                    out[fn].add((path, off, width, "w"))
    return out


def compare(retail_path, source_path, output):
    retail, source = (json.loads(Path(p).read_text()) for p in (retail_path, source_path))
    named = lambda data: {p.split(".0x")[0] for p in data if not p.startswith(".")}
    roots = named(retail) & named(source)
    a, b = per_function(retail, roots), per_function(source, roots)
    rows = []
    for fn in sorted(set(a) & set(b)):
        if a[fn] != b[fn]:
            rows.append(dict(function=fn, retail_only=sorted(map(list, a[fn] - b[fn])),
                             source_only=sorted(map(list, b[fn] - a[fn]))))
    same = len(set(a) & set(b)) - len(rows)
    report = dict(roots=sorted(roots), compared=len(set(a) & set(b)), identical=same, differing=rows,
                  retail_only_functions=sorted(set(a) - set(b)), source_only_functions=sorted(set(b) - set(a)))
    Path(output).parent.mkdir(parents=True, exist_ok=True)
    Path(output).write_text(json.dumps(report, indent=1) + "\n")
    print(f"{report['compared']} functions touch shared globals in both: {same} identical, {len(rows)} differ -> {output}")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--compare", nargs=2, metavar=("RETAIL_JSON", "SOURCE_JSON"),
                        help="diff per-function global accesses of two maps and write --output")
    parser.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE)
    parser.add_argument("--objects", type=Path, nargs="*", help="scan these objects instead of the archive")
    parser.add_argument("--by-object", action="store_true",
                        help="attribute accesses to the object's file stem (one reconstructed function per file)")
    parser.add_argument("--only", nargs="*", help="restrict to these root objects (e.g. g_ic g_wifi_nvs)")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.compare:
        compare(*args.compare, args.output)
        return
    fields = Fields()
    with tempfile.TemporaryDirectory() as work:
        if args.objects:
            objects = [(p, p.name) for p in args.objects]
        else:
            digest = hashlib.sha256(args.archive.read_bytes()).hexdigest()
            if args.archive == DEFAULT_ARCHIVE and digest != PINNED:
                raise SystemExit(f"archive digest {digest} does not match the pinned libnet80211.a")
            members = subprocess.run(["ar", "t", str(args.archive)], capture_output=True, text=True, check=True).stdout.split()
            subprocess.run(["ar", "x", str(args.archive)], cwd=work, check=True)
            objects = [(Path(work) / m, m) for m in members if m.endswith(".o")]
        for obj, member in objects:
            owner = SUFFIX.sub("", member.split(".c")[0].replace("_part_0", "")) if args.by_object else None
            scan_object(obj, member, fields, set(args.only) if args.only else None, owner)
    data = fields.as_json()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, indent=1) + "\n")
    roots = defaultdict(int)
    for path, entries in data.items():
        roots[path.split(".0x")[0]] += len(entries)
    top = sorted(roots.items(), key=lambda kv: -kv[1])[:15]
    print(f"{len(data)} access paths, {sum(len(v) for v in data.values())} fields -> {args.output}")
    for root, count in top:
        print(f"  {root}: {count} fields")


if __name__ == "__main__":
    main()
