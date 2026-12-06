#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Classify the surviving mutants of mutation sweeps, proving what can be proven.

For each survivor in local/mutation/sweep-NAME[-strict].json, the mutant is
rebuilt from the ledger source (mutation_sweep.select, the same generator the
sweep used) and compiled next to the unmutated source. Each survivor gets one
class:

  equivalent  The mutant compiles to the same object as the original: section
              contents, section headers, relocations and symbols, compared
              byte for byte (debug and .comment sections excluded), or to the
              same instructions and data up to compiler-local label numbering
              (every instruction aligns, with corresponding branch targets).
  assert_log  Every differing instruction either lies on straight-line code
              that ends in a hang (`j .`) or an abort-family call
              (case_exemptions.ABORTS) with no store or other call on the way,
              or computes values that reach nothing but the argument registers
              of a log call (wifi_log, phy_printf, ets_printf, ...; for
              wifi_assert the file, function and line, never the condition).
  dead        Every differing instruction computes values that are overwritten
              before any read on every path: registers, or stack slots of a
              frame whose address never escapes.
  unknown     Anything else, including every mutant the analysis cannot model.
              These are the real fixture gaps (or arguments for a human).

assert_log and dead come from one taint analysis over the mutant's own code,
aligned instruction by instruction with the original (see analyse_function).
It is deliberately conservative: any branch, store, non-log call, load address
or return value that the change reaches makes the mutant unknown. A mutant is
compiled with the verifier's exact flags (every verifier uses the same -Os
command; btdm-flash and ble-mesh-lc add defines) and, when --build names a
configured firmware build whose compile_commands.json lists the source, also
with the firmware's command. A class other than unknown must hold under every
variant.

  python3 -B tools/survivor_classify.py [NAME ...] [-j 16] [--normal] [--top 40]
      classify every report under local/mutation (or only NAMEs), cache the
      results under local/survivor-classify/, print per-class counts and the
      ranked unknown survivors with their source lines
  python3 -B tools/survivor_classify.py --reports DIR ...   # reports fetched from elsewhere
  python3 -B tools/sweep_survey.py rank --unknown-only      # rank bodies by unknown survivors
  python3 -B tools/survivor_classify.py --reports DIR --sweep-tree TREE --write-stale-map FILE
      decide staleness where the git history is, for testq hosts (which get no .git)
  python3 -B tools/testq.py run --fetch OUT -- python3 -B tools/survivor_classify.py \
      --reports DIR --stale-map FILE --skip-stale --out OUT --shard I/N -j $TESTQ_JOBS
      one shard of a large set (survivor_gap_lists.py then publishes per-archive lists)

A report whose source changed after it was written (its source_sha256, or the
source's last commit time, says so) is classified against the current source
only if every survivor label still regenerates; it is flagged "stale" either
way, and its survivors are not counted in the class totals.
"""
import argparse
import difflib
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TREE = ROOT  # the checkout whose ledger and sources the reports were swept from (--tree)
SWEEP_TREE = None  # the checkout whose git history dates a report's source (--sweep-tree; default TREE)
STALE_MAP = None  # precomputed staleness, report file name -> reason or None (--stale-map)
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "oracle/rv32"))
import mutation_sweep as ms  # noqa: E402
from case_exemptions import ABORTS, plf_assert  # noqa: E402  (the shared assert detection)

VERSION = 10  # 10: an indirect jump with live changed registers may be a tail call
OUT = ROOT / "local" / "survivor-classify"
CLASSES = ("equivalent", "assert_log", "dead", "unknown")
BASE_CC = ["-march=rv32imc", "-mabi=ilp32", "-Os", "-msmall-data-limit=0", "-ffreestanding", "-fno-common",
           "-ffunction-sections", "-fdata-sections"]
# Extra candidate-compile flags of the verifiers that add any (regress.py labels).
VERIFIER_FLAGS = {
    "btdm-flash": ["-DCONFIG_BT_CTRL_RUN_IN_FLASH_ONLY=1", "-I{tree}/targets/esp32c3/baseline/main/rate_helpers"],
    "ble-mesh-lc": ["-DBLE_MESH_LOG_COMPRESSED=1"],
}
IGNORED_SECTIONS = (".debug", ".comment", ".riscv.attributes", ".note")
STR_SECTION = re.compile(r"^\.rodata.*\.str\d")

# Log sinks: calls whose only effect is output. Value = argument registers that
# may carry a changed value (a0 of wifi_assert is its condition: never).
ARGS = tuple(f"a{i}" for i in range(8))
LOG_SINKS = {name: ARGS for name in (
    "wifi_log", "phy_printf", "ets_printf", "esp_rom_printf", "printf", "esp_log", "esp_log_write",
    "esp_log_writev", "net80211_printf", "pp_printf", "coex_printf",
    # the BLE controller's ROM trace log (sources disagree on void/uint32_t: return kept tainted)
    *(f"r_ble_log_internal_x{i}" for i in range(5)))}
LOG_SINKS["wifi_assert"] = ARGS[1:]
VOID_SINKS = {"wifi_log", "wifi_assert", "esp_log_write", "esp_log_writev"}  # as every source declares them
NORETURN = set(ABORTS)  # abort-family exits: their arguments are assert text only
CALLER_SAVED = {"ra", "t0", "t1", "t2", "t3", "t4", "t5", "t6", *ARGS}
CALLEE_SAVED = {"sp", "gp", "tp", "s0", "s1", *(f"s{i}" for i in range(2, 12))}
REG_ALIAS = {"fp": "s0", "x0": "zero"}


def tool(name):
    exe = "riscv32-esp-elf-" + name
    found = shutil.which(exe)
    if found:
        return found
    matches = sorted((Path.home() / ".espressif/tools/riscv32-esp-elf").glob(f"*/riscv32-esp-elf/bin/{exe}"))
    if not matches:
        raise RuntimeError(f"{exe} not found: source ~/esp/esp-idf/export.sh")
    return str(matches[-1])


# ---------------------------------------------------------------- compiling

class CompileError(Exception):
    pass


def firmware_command(build, source):
    """The firmware's compile argv for SOURCE (without -c/-o/dependency flags), or None.
    The build may be configured in another checkout: entries match on the path below
    baseline/."""
    table = build / "compile_commands.json"
    if not table.is_file():
        return None
    rel = source.resolve().relative_to(TREE).as_posix()
    for entry in json.loads(table.read_text()):
        if Path(entry["file"]).as_posix().endswith("/" + rel):
            argv, out, skip = shlex.split(entry["command"]), [], 0
            for arg in argv:
                if skip:
                    skip -= 1
                    continue
                if arg in ("-o", "-MF", "-MT", "-MQ"):
                    skip = 1
                    continue
                if arg in ("-c", "-MD", "-MMD") or Path(arg).name == source.name:
                    continue
                out.append(arg)
            return out
    return None


def variants_for(verifier, source, build=None):
    """[(label, argv-prefix)]: the compiles a class must hold under."""
    out = [("verifier", [tool("gcc"), *BASE_CC, *(f.format(tree=TREE) for f in VERIFIER_FLAGS.get(verifier, []))])]
    fw = firmware_command(build, source) if build else None
    if fw:
        out.append(("firmware", fw))
    return out


def compile_text(text, srcdir, argv_prefix, work):
    """Compile TEXT as candidate.c in WORK (includes resolve from SRCDIR); return the object path."""
    work.mkdir(parents=True, exist_ok=True)
    (work / "candidate.c").write_text(text)
    proc = subprocess.run([argv_prefix[0], f"-I{srcdir}", *argv_prefix[1:], "-c", "candidate.c", "-o", "candidate.o"],
                          cwd=work, capture_output=True, text=True)
    if proc.returncode:
        raise CompileError(proc.stderr.strip()[-400:])
    return work / "candidate.o"


# ---------------------------------------------------------------- object model

def objdump(*args):
    return subprocess.run([tool("objdump"), *map(str, args)], capture_output=True, text=True, check=True).stdout


def raw_identity(obj):
    """Everything about OBJ that could reach the linked image, as text."""
    parts = []
    parts.append("\n".join(f"{name} {header}" for name, _, header in readelf_sections(obj).values()
                           if not name.startswith(IGNORED_SECTIONS)))
    syms = readelf_symbols(obj)
    parts.append("\n".join(f"{n} {v}" for n, v in sorted(syms.items())
                           if not v[0].startswith(IGNORED_SECTIONS) and not n.startswith(IGNORED_SECTIONS)))
    for flag in ("-h", "-s", "-r"):
        lines = objdump(flag, obj).splitlines()[2:]  # drop the file-name header
        keep, out = True, []
        for line in lines:
            if flag == "-s" and (m := re.match(r"^Contents of section (\S+):$", line)):
                keep = not m.group(1).startswith(IGNORED_SECTIONS)
            elif flag == "-r" and (m := re.match(r"^RELOCATION RECORDS FOR \[(\S+)\]:$", line)):
                keep = not m.group(1).startswith(IGNORED_SECTIONS)
            elif flag == "-h" and re.match(r"^\s*\d+\s+\S", line):
                f = line.split()
                keep = not f[1].startswith(IGNORED_SECTIONS)
                if keep:
                    line = " ".join(f[1:5] + f[6:])  # name size vma lma align (file offset dropped)
            elif flag == "-t" and line.rstrip().endswith((".comment", ".riscv.attributes")):
                continue
            elif flag == "-t" and re.search(r"\s\.debug\S*\s", line):
                continue
            if keep:
                out.append(line)
        parts.append("\n".join(out))
    return "\n".join(parts)


SECTION_ROW = re.compile(r"^\s*\[\s*(\d+)\]\s+(\S+)\s+(\S+)\s+([0-9a-f]+)\s+[0-9a-f]+\s+([0-9a-f]+)\s+"
                         r"([0-9a-f]+)\s+([A-Za-z]*)\s+(\d+)\s+(\d+)\s+(\d+)\s*$")


def readelf_sections(path):
    """{index: (name, flags, header)} from readelf -SW: header is everything but the file
    offset (type, address, size, entry size, flags, link, info, alignment); X = code."""
    out = {}
    for line in subprocess.run([tool("readelf"), "-SW", str(path)], capture_output=True, text=True,
                               check=True).stdout.splitlines():
        m = SECTION_ROW.match(line)
        if m:
            out[m.group(1)] = (m.group(2), m.group(7), m.groups()[2:])
        elif (m := re.match(r"^\s*\[\s*(\d+)\]\s+(\S+)", line)):
            out[m.group(1)] = (m.group(2), "", (line,))
    return out


def readelf_symbols(path):
    """{name: (section, value, "TYPE BIND VIS", size)} from readelf, which (unlike
    objdump -t) lists the .LC and other .L labels that relocations name."""
    names = {k: v[0] for k, v in readelf_sections(path).items()}
    out = {}
    for line in subprocess.run([tool("readelf"), "-sW", str(path)], capture_output=True, text=True,
                               check=True).stdout.splitlines():
        f = line.split()
        if len(f) >= 7 and f[0].endswith(":") and f[0][:-1].isdigit():
            name = f[7] if len(f) > 7 else ""
            if f[3] == "SECTION":
                name = names.get(f[6], name)
            if not name or f[3] == "FILE":
                continue
            out[name] = (names.get(f[6], f[6]), int(f[1], 16), " ".join(f[3:6]), int(f[2], 0))
    return out


class Obj:
    """Disassembly, symbols, sections and relocations of one object file."""
    INSN = re.compile(r"^\s+([0-9a-f]+):\s+(\S+)\s*(.*)$")
    RELOC = re.compile(r"^\s+([0-9a-f]+):\s+(R_RISCV_\w+)\s+(\S+)")
    LABEL = re.compile(r"^([0-9a-f]+) <(.+)>:$")

    def __init__(self, path):
        self.symbols = {}  # name -> (section, value, "TYPE BIND VIS", size); .L labels included
        self.sections = {}  # name -> header text
        for name, sym in readelf_symbols(path).items():
            self.symbols[name] = sym
        rows = readelf_sections(path).values()
        self.code = {name for name, flags, _ in rows if "X" in flags}
        self.headers = {name: header for name, _, header in rows}
        for line in objdump("-h", path).splitlines():
            f = line.split()
            if len(f) >= 7 and f[0].isdigit():
                self.sections[f[1]] = " ".join(f[2:5] + f[6:])
        self.contents = {}
        cur = None
        for line in objdump("-s", path).splitlines():
            if (m := re.match(r"^Contents of section (\S+):$", line)):
                cur = m.group(1)
                self.contents[cur] = bytearray()
            elif cur and (m := re.match(r"^ ([0-9a-f]+) ((?:[0-9a-f]+ ?)+)", line)):
                self.contents[cur] += bytes.fromhex("".join(m.group(2).split()[:4]))
        self.relocs = {}  # section -> [(offset, type, symbol text)]
        cur = None
        for line in objdump("-r", path).splitlines():
            if (m := re.match(r"^RELOCATION RECORDS FOR \[(\S+)\]:$", line)):
                cur = m.group(1)
                self.relocs[cur] = []
            elif cur and (m := re.match(r"^([0-9a-f]+) (R_RISCV_\w+)\s+(\S+)", line)):
                self.relocs[cur].append((int(m.group(1), 16), m.group(2), m.group(3)))
        self.functions = {}  # name -> [insn dicts]
        self._disassemble(path)

    def _disassemble(self, path):
        section = func = None
        for line in objdump("-d", "-r", "-M", "no-aliases", "--no-show-raw-insn", path).splitlines():
            if line.startswith("Disassembly of section "):
                section = line[len("Disassembly of section "):].rstrip(":")
                continue
            if (m := self.LABEL.match(line)):
                if not m.group(2).startswith(".L"):
                    func = m.group(2)
                    self.functions[func] = []
                continue
            if func is None:
                continue
            if (m := self.RELOC.match(line)):
                insns = self.functions[func]
                if insns and insns[-1]["addr"] == int(m.group(1), 16):
                    insns[-1]["relocs"].append((m.group(2), m.group(3)))
                continue
            if (m := self.INSN.match(line)):
                ops = re.sub(r"\s+#.*$", "", m.group(3)).strip()
                self.functions[func].append(dict(addr=int(m.group(1), 16), mn=m.group(2), ops=ops,
                                                 section=section, relocs=[]))

    def str_content(self, section, offset):
        data = self.contents.get(section, b"")
        end = data.find(b"\0", offset)
        return bytes(data[offset:end if end >= 0 else len(data)])

    def resolve(self, symtext):
        """(symbol, addend) of a relocation's symbol text."""
        m = re.match(r"^(.*?)([+-]0x[0-9a-f]+)?$", symtext)
        return m.group(1), int(m.group(2), 16) if m.group(2) else 0

    def ref_key(self, symtext):
        """Normalised relocation target: string-literal content for .rodata.*.str*, a text
        location for a local text label (checked against the alignment), else the text."""
        sym, add = self.resolve(symtext)
        where = self.symbols.get(sym)
        if where:
            section, value = where[0], where[1]
            if STR_SECTION.match(section):
                return ("str", self.str_content(section, value + add).hex())
            if sym.startswith(".L") and section in self.code:
                return ("text", section, value + add)
            if sym.startswith(".L"):
                # .LANCHOR and other data labels: by location (sections are compared by name)
                return ("sym", section, value + add)
        elif sym.startswith(".L"):
            # Fail safe: a local label compared by name could hide changed contents.
            raise NotProven(f"unresolved local symbol {sym}")
        return ("sym", symtext)


# ---------------------------------------------------------------- instruction semantics

BRANCHES = {"beq", "bne", "blt", "bge", "bltu", "bgeu"}
R_ALU = {"add", "sub", "sll", "slt", "sltu", "xor", "srl", "sra", "or", "and", "mul", "mulh", "mulhsu",
         "mulhu", "div", "divu", "rem", "remu"}
I_ALU = {"addi", "slti", "sltiu", "xori", "ori", "andi", "slli", "srli", "srai"}
LOADS = {"lb": 1, "lh": 2, "lw": 4, "lbu": 1, "lhu": 2, "c.lw": 4, "c.lwsp": 4}
STORES = {"sb": 1, "sh": 2, "sw": 4, "c.sw": 4, "c.swsp": 4}
C_RD_IMM = {"c.addi", "c.srli", "c.srai", "c.andi", "c.slli"}  # rd = rd op imm
C_RD_RS = {"c.add", "c.sub", "c.xor", "c.or", "c.and"}  # rd = rd op rs
DROP_RELOCS = {"R_RISCV_RELAX", "R_RISCV_ALIGN", "R_RISCV_BRANCH", "R_RISCV_JAL", "R_RISCV_RVC_BRANCH",
               "R_RISCV_RVC_JUMP"}
CALL_RELOCS = {"R_RISCV_CALL", "R_RISCV_CALL_PLT"}


def reg(name):
    name = name.strip()
    return REG_ALIAS.get(name, name)


def mem(op):
    m = re.match(r"^(-?(?:0x)?[0-9a-f]+)\((\w+)\)$", op.strip())
    if not m:
        raise ValueError(op)
    return int(m.group(1), 0), reg(m.group(2))


class Unmodelled(Exception):
    pass


def semantics(ins, prev):
    """Decode INS into a dict: kind, defs, uses, and kind-specific fields. PREV is the
    previous instruction (for auipc+jalr call pairs)."""
    mn, ops = ins["mn"], [o.strip() for o in ins["ops"].split(",")] if ins["ops"] else []
    d = dict(kind="alu", defs=set(), uses=set())

    def target():
        m = re.match(r"^([0-9a-f]+)", ops[-1])
        return int(m.group(1), 16) if m else None

    ext = next((s for t, s in ins["relocs"] if t in ("R_RISCV_JAL", "R_RISCV_RVC_JUMP") and not s.startswith(".L")),
               None)
    if mn in R_ALU:
        d.update(defs={reg(ops[0])}, uses={reg(ops[1]), reg(ops[2])})
    elif mn in I_ALU:
        d.update(defs={reg(ops[0])}, uses={reg(ops[1])})
    elif mn in ("lui", "auipc", "c.li", "c.lui"):
        d.update(defs={reg(ops[0])})
        if mn == "auipc" and any(t in CALL_RELOCS for t, _ in ins["relocs"]):
            d["kind"] = "callhalf"
    elif mn in C_RD_IMM:
        d.update(defs={reg(ops[0])}, uses={reg(ops[0])})
    elif mn in C_RD_RS:
        d.update(defs={reg(ops[0])}, uses={reg(ops[0]), reg(ops[1])})
    elif mn == "c.mv":
        d.update(defs={reg(ops[0])}, uses={reg(ops[1])})
    elif mn == "c.addi16sp":
        d.update(defs={"sp"}, uses={"sp"})
    elif mn == "c.addi4spn":
        d.update(defs={reg(ops[0])}, uses={"sp"})
    elif mn in ("c.nop", "fence", "fence.i"):
        d["kind"] = "nop"
    elif mn in LOADS:
        off, base = mem(ops[1]) if mn != "c.lwsp" else mem(ops[1])
        d.update(kind="load", defs={reg(ops[0])}, uses={base}, base=base, off=off, width=LOADS[mn])
    elif mn in STORES:
        off, base = mem(ops[1])
        d.update(kind="store", uses={reg(ops[0]), base}, value=reg(ops[0]), base=base, off=off,
                 width=STORES[mn])
    elif mn in BRANCHES:
        d.update(kind="branch", uses={reg(ops[0]), reg(ops[1])}, target=target())
    elif mn in ("c.beqz", "c.bnez"):
        d.update(kind="branch", uses={reg(ops[0])}, target=target())
    elif mn in ("jal", "c.j", "c.jal"):
        rd = "zero" if mn == "c.j" else "ra" if mn == "c.jal" else reg(ops[0])
        if rd == "zero" and not ext:
            d.update(kind="jump", target=target())
        elif rd == "zero":
            d.update(kind="tail", callee=ext)
        else:
            d.update(kind="call", defs={rd}, callee=ext)
    elif mn in ("jalr", "c.jr", "c.jalr"):
        if mn == "jalr":
            rd = reg(ops[0])
            off, rs = mem(ops[1])
        else:
            rd, off, rs = ("zero" if mn == "c.jr" else "ra"), 0, reg(ops[0])
        callee = None
        if prev is not None and prev["mn"] == "auipc" and reg(prev["ops"].split(",")[0]) == rs:
            callee = next((s for t, s in prev["relocs"] if t in CALL_RELOCS), None)
        if rd == "zero":
            if callee:
                d.update(kind="tail", callee=callee, uses={rs})
            elif rs == "ra" and off == 0:
                d.update(kind="ret", uses={"ra"})
            else:
                d.update(kind="ijump", uses={rs}, target_reg=rs)
        else:
            d.update(kind="call" if callee else "icall", defs={rd}, callee=callee, uses={rs}, target_reg=rs)
    elif mn in ("ecall", "ebreak", "c.ebreak") or mn.startswith("csr"):
        d["kind"] = "other"
        if mn.startswith("csr"):
            d.update(defs={reg(ops[0])}, uses={reg(o) for o in ops[1:] if re.fullmatch(r"[a-z]+\d*", o)})
    else:
        raise Unmodelled(f"{mn} {ins['ops']}")
    d["defs"].discard("zero")
    d["uses"].discard("zero")
    return d


# ---------------------------------------------------------------- alignment and taint

class NotProven(Exception):
    """The analysis could not prove the mutant harmless; the message says where."""


JUMP_MN = BRANCHES | {"c.beqz", "c.bnez", "jal", "c.j", "c.jal"}


def insn_key(obj, ins):
    """(comparison key, text-label references) of INS. The key has the mnemonic, the
    operands (a branch or jump target abstracted to T: targets are checked against the
    alignment instead) and the relocations, string literals by content; a reference to
    a local text label is a ("text",) marker in the key and is returned separately."""
    relocs = [(t, obj.ref_key(s)) for t, s in ins["relocs"] if t not in DROP_RELOCS]
    ops = ins["ops"]
    if ins["mn"] in JUMP_MN:
        ops = re.sub(r"[0-9a-f]+(?: <[^>]*>)?$", "T", ops)
    key = (ins["mn"], ops, tuple((t, ("text",) if k[0] == "text" else k) for t, k in relocs))
    return key, [k for _, k in relocs if k[0] == "text"]


class Fn:
    def __init__(self, obj, name):
        self.obj, self.name, self.insns = obj, name, obj.functions[name]
        self.index = {ins["addr"]: k for k, ins in enumerate(self.insns)}
        self.sems, self.keys, self.textrefs = [], [], []
        for k, ins in enumerate(self.insns):
            sem = semantics(ins, self.insns[k - 1] if k else None)
            key, refs = insn_key(obj, ins)
            self.sems.append(sem)
            self.keys.append(key)
            self.textrefs.append(refs)
        self.section = self.insns[0]["section"] if self.insns else None
        start = self.insns[0]["addr"] if self.insns else 0
        # Stack-slot tracking is sound only if the frame's address never escapes:
        # sp is read only as a load/store base or by an sp adjustment.
        self.frame_private = all(
            "sp" not in s["uses"] or s["kind"] in ("load", "store") and s.get("value") != "sp"
            or s["defs"] == {"sp"} for s in self.sems)
        self.start = start

    def target_index(self, k):
        t = self.sems[k].get("target")
        return self.index.get(t) if t is not None else None

    def successors(self, k):
        s = self.sems[k]
        kind = s["kind"]
        if kind in ("ret", "tail"):
            return []
        if kind == "ijump":
            return list(range(len(self.insns)))  # jump table: over-approximate with every instruction
        if kind == "jump":
            t = self.target_index(k)
            if t is None:
                raise NotProven(f"jump out of {self.name} at +{self.insns[k]['addr']:#x}")
            return [t]
        out = [k + 1] if k + 1 < len(self.insns) else []
        if kind == "branch":
            t = self.target_index(k)
            if t is None:
                raise NotProven(f"branch out of {self.name} at +{self.insns[k]['addr']:#x}")
            out.append(t)
        return out

    def log_sink(self, k):
        """Allowed changed-argument registers if instruction K calls a log sink, else None."""
        s = self.sems[k]
        if s["kind"] in ("call", "tail") and s.get("callee"):
            callee = self.obj.resolve(s["callee"])[0]
            if callee in LOG_SINKS:
                return LOG_SINKS[callee]
            if callee in NORETURN:
                return ARGS
        if s["kind"] == "icall" and self.plf_assert_call(k):
            return ARGS
        return None

    def plf_assert_call(self, k):
        """libbtdm_app's ROM assert_err/assert_param: an indirect call through
        r_plf_funcs_p slot +8/+12 (case_exemptions.plf_assert) on straight-line code."""
        window, j = [], k
        while j > 0 and len(window) < 12:
            j -= 1
            if self.sems[j]["kind"] not in ("alu", "load", "callhalf", "nop"):
                break
            ins = self.insns[j]
            window.insert(0, dict(mn=ins["mn"], ops=ins["ops"],
                                  syms=[self.obj.resolve(s)[0] for _, s in ins["relocs"]]))
        reg_ = self.sems[k]["target_reg"]
        loaded = any(w["mn"] in ("lw", "c.lw") and w["ops"].replace(" ", "").startswith(reg_ + ",")
                     and re.match(rf"{reg_},(8|12)\({reg_}\)", w["ops"].replace(" ", "")) for w in window[-4:])
        return loaded and plf_assert(window)

    def noreturn(self, k):
        s = self.sems[k]
        return s["kind"] in ("call", "tail") and s.get("callee") and self.obj.resolve(s["callee"])[0] in NORETURN

    def doomed(self, k, limit=48):
        """True if every execution from K reaches a hang or an abort-family call on
        straight-line code, through only ALU, loads, log calls and direct jumps."""
        seen = set()
        while k is not None and k < len(self.insns) and k not in seen and len(seen) < limit:
            seen.add(k)
            s = self.sems[k]
            if s["kind"] == "jump" and self.target_index(k) == k:
                return True
            if self.noreturn(k):
                return True
            if s["kind"] == "jump":
                k = self.target_index(k)
                continue
            if s["kind"] in ("alu", "load", "nop", "callhalf"):
                k += 1
                continue
            if s["kind"] == "call" and self.log_sink(k) is not None:
                k += 1
                continue
            return False
        return False


def opcode_hunks(fo, fm):
    """Aligned (tag, i1, i2, j1, j2) blocks, plus the index map of corresponding
    positions; equal pairs whose branch targets do not correspond become hunks."""
    sm = difflib.SequenceMatcher(None, fo.keys, fm.keys, autojunk=False)
    codes = sm.get_opcodes()
    corr = {}
    for tag, i1, i2, j1, j2 in codes:
        corr[i1] = j1
        if tag == "equal":
            for d in range(i2 - i1):
                corr[i1 + d] = j1 + d
    corr[len(fo.insns)] = len(fm.insns)
    out = []
    for tag, i1, i2, j1, j2 in codes:
        if tag != "equal":
            out.append((tag, i1, i2, j1, j2))
            continue
        run = i1
        for d in range(i2 - i1):
            i, j = i1 + d, j1 + d
            ok = True
            if fo.sems[i].get("target") is not None or fm.sems[j].get("target") is not None:
                ti, tj = fo.target_index(i), fm.target_index(j)
                ok = ti is not None and tj is not None and corr.get(ti) == tj
            for ro, rm in zip(fo.textrefs[i], fm.textrefs[j]):
                oi, mi = fo.index.get(ro[2]), fm.index.get(rm[2])
                ok = ok and ro[1] == fo.section and rm[1] == fm.section and oi is not None \
                    and corr.get(oi) == mi
            if not ok:
                if run < i:
                    out.append(("equal", run, i, j1 + run - i1, j))
                out.append(("retarget", i, i + 1, j, j + 1))
                run = i + 1
        if run < i2:
            out.append(("equal", run, i2, j1 + run - i1, j2))
    return out, corr


def analyse_function(fo, fm, void, notes):
    """Prove that FM (mutant) differs from FO (original) harmlessly, or raise NotProven.
    Adds "assert" or "log" to NOTES when the proof used those allowances.

    Simulation argument: at every aligned pair of positions the two machine states
    differ at most in the tainted registers and stack slots. A non-equal block is
    either doomed on both sides (both executions end in a hang or abort before any
    store or non-log call), or pure (only ALU instructions on both sides): its
    defined registers become tainted. Taint then propagates forward over the
    mutant's control-flow graph; it may die (overwritten), reach a log sink's
    argument registers, or reach doomed code, and anything else is NotProven."""
    if not fo.insns or not fm.insns:
        raise NotProven(f"{fm.name}: empty function")
    blocks, corr = opcode_hunks(fo, fm)
    inject = {}
    for tag, i1, i2, j1, j2 in blocks:
        if tag == "equal":
            continue
        notes.add("changed")
        if fo.doomed(i1) and fm.doomed(j1):
            notes.add("assert")
            continue
        taint = set()
        for f, lo, hi in ((fo, i1, i2), (fm, j1, j2)):
            for k in range(lo, hi):
                s = f.sems[k]
                if s["kind"] not in ("alu", "nop") or s["defs"] & {"sp"}:
                    raise NotProven(f"{f.name}+{f.insns[k]['addr']:#x}: changed {f.insns[k]['mn']} "
                                    f"{f.insns[k]['ops']}")
                taint |= s["defs"]
        if taint:
            inject.setdefault(j2, set()).update(taint)
    # taint propagation: state = (registers, stack slots {(off, width)})
    state = {}
    work = []
    for j, regs in inject.items():
        state[j] = (frozenset(regs), frozenset())
        work.append(j)
    n = len(fm.insns)
    while work:
        k = work.pop()
        regs, slots = state[k]
        if k >= n:
            raise NotProven(f"{fm.name}: changed state falls off the end")
        if not regs and not slots:
            continue
        if fm.doomed(k):
            notes.add("assert")
            continue
        s, ins = fm.sems[k], fm.insns[k]
        where = f"{fm.name}+{ins['addr']:#x} ({ins['mn']} {ins['ops']})"
        hit = s["uses"] & regs
        new_regs, new_slots = set(regs), set(slots)
        kind = s["kind"]
        if kind in ("alu", "callhalf"):
            if s["defs"] & {"sp"}:
                if hit or slots:
                    raise NotProven(f"{where}: frame change with changed state")
            if hit:
                new_regs |= s["defs"]
            else:
                new_regs -= s["defs"]
        elif kind == "nop":
            pass
        elif kind == "load":
            if s["base"] in regs:
                raise NotProven(f"{where}: changed load address")
            tainted = s["base"] == "sp" and any(
                o < s["off"] + s["width"] and s["off"] < o + w for o, w in slots)
            if tainted:
                new_regs |= s["defs"]
            else:
                new_regs -= s["defs"]
        elif kind == "store":
            if s["base"] in regs:
                raise NotProven(f"{where}: changed store address")
            if s["value"] in regs:
                if s["base"] != "sp" or not fm.frame_private:
                    raise NotProven(f"{where}: changed value stored to memory")
                new_slots.add((s["off"], s["width"]))
            elif s["base"] == "sp":
                new_slots.discard((s["off"], s["width"]))
        elif kind == "branch":
            if hit:
                raise NotProven(f"{where}: changed value decides a branch")
        elif kind == "jump":
            pass
        elif kind in ("call", "icall", "tail"):
            allowed = fm.log_sink(k)
            if kind == "icall" and s["target_reg"] in regs:
                raise NotProven(f"{where}: changed call target")
            args = regs & set(ARGS)
            if allowed is None:
                if args or slots:
                    raise NotProven(f"{where}: changed value reaches a call")
            else:
                if args - set(allowed):
                    raise NotProven(f"{where}: changed value reaches a non-log argument")
                if fm.noreturn(k):
                    notes.add("assert")
                    continue
            if kind == "tail" and regs & (CALLEE_SAVED | {"ra"}):
                # the callee returns straight to our caller with these
                raise NotProven(f"{where}: changed {', '.join(sorted(regs & (CALLEE_SAVED | {'ra'})))} "
                                "at tail call")
            callee = fm.obj.resolve(s["callee"])[0] if s.get("callee") else None
            if kind == "icall" or callee not in fm.obj.functions:
                # An external (or indirect) callee follows the standard ABI, so the caller
                # never reads a caller-saved register after it before writing it, except
                # the return value. A callee in this file may not (GCC's IPA-RA lets the
                # caller keep values in registers the callee leaves alone): keep taint.
                new_regs -= CALLER_SAVED
            if allowed is not None and (args or slots):
                notes.add("log")
                if callee not in VOID_SINKS:
                    new_regs.add("a0")  # its return value may differ (every sink returns <= 32 bits)
            if kind == "tail":
                bad = new_regs & (CALLEE_SAVED | ({"a0", "a1"} if not void else set()))
                if bad:
                    raise NotProven(f"{where}: changed {', '.join(sorted(bad))} at tail call")
                continue
            new_regs -= s["defs"]  # the link register holds the return address
        elif kind == "ret":
            bad = regs & (CALLEE_SAVED | {"ra"} | ({"a0", "a1"} if not void else set()))
            if bad:
                raise NotProven(f"{where}: changed {', '.join(sorted(bad))} at return")
            continue
        elif kind == "ijump":
            if hit:
                raise NotProven(f"{where}: changed indirect jump target")
            # A jump table stays in the function (successors cover that), but an indirect jump
            # may also leave it: a tail call through a function pointer (`c.jr a5` after
            # `lw a5, 260(a5)`), with arguments, ra and callee-saved registers live.
            leaving = regs & (set(ARGS) | CALLEE_SAVED | {"ra"})
            if leaving & set(ARGS) and fm.plf_assert_call(k):  # tail call into ROM assert_err/param
                notes.add("log")
                leaving -= set(ARGS)
            if leaving:
                raise NotProven(f"{where}: changed {', '.join(sorted(leaving))} at an indirect jump "
                                "(may be a tail call)")
        else:
            if hit or kind == "other" and regs & set(ARGS):
                raise NotProven(f"{where}: changed value reaches {ins['mn']}")
        out = (frozenset(new_regs), frozenset(new_slots))
        for succ in fm.successors(k):
            old = state.get(succ)
            merged = out if old is None else (old[0] | out[0], old[1] | out[1])
            if merged != old:
                state[succ] = merged
                work.append(succ)


def void_function(text, symbol):
    """True if TEXT defines SYMBOL (or its clone-stripped name) with a void return type."""
    name = ms.SUFFIX.sub("", symbol)
    m = ms._definition(text, name) or ms._definition(text, name.replace(".", "_"))
    if not m:
        return False
    head = m.group(0)[:m.group(0).find(name)]
    head = re.sub(r"__attribute__\s*\(\(.*?\)\)", " ", head)
    return bool(re.search(r"\bvoid\s*$", head))


def address_taken(obj, name):
    """True if any relocation other than a direct call or jump names NAME: its address
    escapes (a callback), so callers outside the file may exist."""
    direct = CALL_RELOCS | {"R_RISCV_JAL", "R_RISCV_RVC_JUMP", "R_RISCV_RELAX"}
    return any(t not in direct and obj.resolve(sym)[0] == name
               for relocs in obj.relocs.values() for _, t, sym in relocs)


def compare_objects(oo, om, text_m):
    """Prove OM (mutant object) differs from OO only harmlessly, or raise NotProven.
    Returns the allowances the proof used ("assert", "log"; none means dead code)."""
    notes = set()
    if set(oo.functions) != set(om.functions):
        raise NotProven("the set of functions changed: "
                        + ", ".join(sorted(set(oo.functions) ^ set(om.functions))))
    tables = []
    for sec in set(oo.headers) | set(om.headers):
        if sec.startswith(IGNORED_SECTIONS):
            continue
        ho, hm = oo.headers.get(sec), om.headers.get(sec)
        if ho is None or hm is None:
            raise NotProven(f"section {sec} added or removed")
        if sec in oo.code or STR_SECTION.match(sec):
            ho, hm = ho[:2] + ho[3:], hm[:2] + hm[3:]  # sizes follow code and strings, compared there
        if ho != hm:
            raise NotProven(f"section header of {sec} changed (type, entry size, flags or alignment)")
    data = [s for s in set(oo.sections) | set(om.sections)
            if not s.startswith(IGNORED_SECTIONS) and not STR_SECTION.match(s)
            and s not in oo.code | om.code]
    for sec in sorted(data):
        if oo.sections.get(sec) != om.sections.get(sec) or oo.contents.get(sec) != om.contents.get(sec):
            raise NotProven(f"data section {sec} changed")
        ro = [(off, t, oo.ref_key(s)) for off, t, s in oo.relocs.get(sec, [])]
        rm = [(off, t, om.ref_key(s)) for off, t, s in om.relocs.get(sec, [])]
        if len(ro) != len(rm):
            raise NotProven(f"relocations of {sec} changed")
        for (o1, t1, k1), (o2, t2, k2) in zip(ro, rm):
            if (o1, t1) != (o2, t2) or (k1[0] == "text") != (k2[0] == "text") or k1[0] != "text" and k1 != k2:
                raise NotProven(f"relocations of {sec} changed")
            if k1[0] == "text":
                tables.append((sec, k1, k2))  # a jump-table entry: checked against the alignment
    def visible(obj):
        # A function's size follows its code, which is compared instruction by instruction.
        return {n: (v[0], v[2], None if v[0] in obj.code else v[3])
                for n, v in obj.symbols.items()
                if not n.startswith(".L") and not v[0].startswith(IGNORED_SECTIONS) and not STR_SECTION.match(v[0])}
    if visible(oo) != visible(om):
        raise NotProven("the symbol table changed")
    fns, corrs = {}, {}
    for name in sorted(oo.functions):
        fo, fm = Fn(oo, name), Fn(om, name)
        fns[name] = (fo, fm)
        same = fo.keys == fm.keys and all(
            fo.target_index(k) == fm.target_index(k) and fo.textrefs[k] == fm.textrefs[k]
            for k in range(len(fo.keys)))
        if same:
            corrs[name] = {k: k for k in range(len(fo.keys) + 1)}
            continue
        # A void C prototype frees a0/a1 at return only for a file-local function, whose
        # callers are all in this file. A global body keeps the retail ABI: retail callers
        # may read a0 (sources set it deliberately with asm to match the original).
        local = "LOCAL" in om.symbols.get(name, ("", 0, ""))[2] and not address_taken(om, name)
        analyse_function(fo, fm, local and void_function(text_m, name), notes)
        corrs[name] = opcode_hunks(fo, fm)[1]
    for sec, ko, km in tables:
        def locate(side, key):
            for name, pair in fns.items():
                f = pair[side]
                if f.section == key[1] and key[2] in f.index:
                    return name, f.index[key[2]]
            return None, None
        no, io = locate(0, ko)
        nm, im = locate(1, km)
        if no is None or no != nm or corrs[no].get(io) != im:
            raise NotProven(f"jump table {sec} entry no longer corresponds")
    return notes


# ---------------------------------------------------------------- classifying one mutant

class Original:
    """The unmutated source compiled once under one variant."""

    def __init__(self, label, argv, text, srcdir, work):
        self.label, self.argv = label, argv
        self.path = compile_text(text, srcdir, argv, work)
        self.identity = raw_identity(self.path)
        self.obj = Obj(self.path)


def compile_originals(original, srcdir, variants, work):
    return [Original(label, argv, original, srcdir, work / f"orig-{label}") for label, argv in variants]


def classify_mutant(originals, mutated, srcdir, work):
    """(class, reason) for MUTATED against the precompiled ORIGINALS (every variant)."""
    proven = []
    for orig in originals:
        try:
            om = compile_text(mutated, srcdir, orig.argv, work / orig.label)
        except CompileError as exc:
            return "unknown", f"{orig.label}: the mutant does not compile: {exc.args[0][-200:]}"
        if raw_identity(om) == orig.identity:
            proven.append("equivalent")
            continue
        try:
            notes = compare_objects(orig.obj, Obj(om), mutated)
        except NotProven as exc:
            return "unknown", f"{orig.label}: {exc}"
        except (Unmodelled, ValueError) as exc:
            return "unknown", f"{orig.label}: unmodelled instruction {exc}"
        used = sorted(notes & {"assert", "log"})
        if "changed" not in notes:
            # every instruction aligns (and every data byte matched): the same code up to
            # compiler-local label numbering
            proven.append("equivalent[labels]")
            continue
        proven.append(f"assert_log[{','.join(used)}]" if used else "dead")
    detail = ", ".join(f"{o.label}={p}" for o, p in zip(originals, proven))
    proven = [p.split("[")[0] for p in proven]
    for cls in ("assert_log", "dead", "equivalent"):
        if cls in proven:
            return cls, detail


def classify_texts(original, mutated, srcdir, variants, work):
    """(class, reason) for one MUTATED text against ORIGINAL (tests and one-offs)."""
    originals = compile_originals(original, srcdir, variants, work)
    return classify_mutant(originals, mutated, srcdir, work / "mutant")


def site(original, mutated):
    """(line number, source line) of the first character MUTATED changes."""
    k = next((i for i, (a, b) in enumerate(zip(original, mutated)) if a != b), min(len(original), len(mutated)))
    line = original.count("\n", 0, k) + 1
    return line, original.splitlines()[line - 1].strip() if original else ""


# ---------------------------------------------------------------- reports

_JOBS = None
_MODULES = {}


def tree_module(name):
    """TREE's own copy of tools/NAME.py (the generator and planner that made its reports)."""
    if name not in _MODULES:
        import importlib.util
        spec = importlib.util.spec_from_file_location(f"{name}_tree", TREE / "tools" / f"{name}.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _MODULES[name] = module
    return _MODULES[name]


def jobs_for(names):
    global _JOBS
    if _JOBS is None:
        regress = tree_module("regress")  # its ROOT is TREE
        ledger = json.loads((TREE / "ledger/esp32c3.json").read_text())
        entries = {n: ledger["entries"][n] for n in names if n in ledger["entries"]}
        jobs, _ = regress.plan(entries, default_sha=ledger["archive"]["sha256"])
        _JOBS = {j["key"]: j for j in jobs}
    return _JOBS


def sha256(data):
    return hashlib.sha256(data if isinstance(data, bytes) else data.encode()).hexdigest()


def stale(report, report_path, source_rel, original):
    """Why the report may not describe the current source, or None. Reports carry
    source_sha256 since this tool; for older ones, the source as committed on main
    when the report was written must equal the current file."""
    recorded = report.get("source_sha256")
    if recorded:
        return None if recorded == sha256(original) else "source changed since the sweep (source_sha256)"
    if STALE_MAP is not None:  # computed where the git history is (hosts get no .git)
        if report_path.name not in STALE_MAP:
            return "no staleness record for this report (--stale-map)"
        return STALE_MAP[report_path.name]
    history = SWEEP_TREE or TREE
    if subprocess.run(["git", "status", "--porcelain", "--", source_rel], cwd=history,
                      capture_output=True, text=True).stdout.strip():
        return "source has uncommitted changes"
    when = int(report_path.stat().st_mtime)
    commit = subprocess.run(["git", "rev-list", "-1", f"--before={when}", "HEAD", "--", source_rel], cwd=history,
                            capture_output=True, text=True).stdout.strip()
    if not commit:
        return "source did not exist on main when the report was written"
    then = subprocess.run(["git", "show", f"{commit}:{source_rel}"], cwd=history, capture_output=True).stdout
    if then != original.encode():
        return f"source changed after the report was written (was {commit[:10]})"
    return None


def out_path(out, report_path):
    return out / report_path.name


def staleness(report_path):
    """The report's stale() reason from TREE's ledger and the sweep tree's history (for --write-stale-map)."""
    report = json.loads(report_path.read_bytes())
    job = jobs_for([report["function"]]).get(report["function"])
    if job is None:
        return "no host verifier job for this name"
    return stale(report, report_path, job["source"], (TREE / job["source"]).read_text())


def classify_report(report_path, out, build=None, force=False, pool=None, skip_stale=False):
    report_bytes = report_path.read_bytes()
    report = json.loads(report_bytes)
    name = report["function"]
    dest = out_path(out, report_path)
    if not force and dest.is_file():
        cached = json.loads(dest.read_text())
        if cached.get("report_sha256") == sha256(report_bytes) and cached.get("version") == VERSION:
            return cached
    result = dict(function=name, report=str(report_path), report_sha256=sha256(report_bytes), version=VERSION,
                  mode=report.get("mode"), survivors=[], counts={c: 0 for c in CLASSES})
    survivors = report.get("survivors", [])
    job = jobs_for([name]).get(name) if survivors else None
    if survivors and job is None:
        result["error"] = "no host verifier job for this name"
    elif survivors:
        path = TREE / job["source"]
        original = path.read_text()
        result.update(source=job["source"], source_sha256=sha256(original), verifier=job["verifier"])
        why = stale(report, report_path, job["source"], original)
        if why:
            result["stale"] = why
        try:
            selected, _ = tree_module("mutation_sweep").select(original, name, report.get("semantic_only", False),
                                    aliases=(job["target"], path.stem))
        except Exception as exc:  # noqa: BLE001  (an unsweepable source now: say so)
            selected, result["error"] = [], f"mutants do not regenerate: {exc}"
        texts = dict(selected)
        if selected and len(selected) != report.get("mutants"):
            result["stale"] = (result.get("stale", "") + "; " if result.get("stale") else "") + \
                f"{len(selected)} mutants regenerate, the report graded {report.get('mutants')}"
        if skip_stale and result.get("stale"):  # listed to re-sweep, not classified
            result["survivors"] = [dict(label=label, **{"class": "unknown"}, reason="stale report: not classified")
                                   for label in survivors]
            result["skipped"] = True
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(json.dumps(result, indent=1) + "\n")
            return result
        variants = variants_for(job["verifier"], path, build)
        result["variants"] = [v[0] for v in variants]
        holder = tempfile.TemporaryDirectory(prefix="survivor-orig-")
        try:
            originals = compile_originals(original, path.parent, variants, Path(holder.name))
        except CompileError as exc:
            originals, result["error"] = None, f"the original does not compile here: {exc}"

        def one(label):
            mutated = texts.get(label)
            if mutated is None:
                return dict(label=label, cls="unknown", reason="label does not regenerate from the current source")
            line, code = site(original, mutated)
            with tempfile.TemporaryDirectory(prefix="survivor-") as work:
                cls, reason = classify_mutant(originals, mutated, path.parent, Path(work))
            return dict(label=label, cls=cls, reason=reason, line=line, code=code)

        rows = list((pool.map if pool else map)(one, survivors)) if originals else [
            dict(label=label, cls="unknown", reason=result["error"]) for label in survivors]
        holder.cleanup()
        for row in rows:
            row["class"] = row.pop("cls")
            result["counts"][row["class"]] += 1
        result["survivors"] = rows
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, indent=1) + "\n")
    return result


def shard(reports, index, count):
    """Shard INDEX of COUNT of REPORTS [(path, report)]: the reports are dealt out largest first,
    each to the shard with the fewest survivors so far, so every shard has about the same work."""
    load, owner = [0] * count, {}
    for q, r in sorted(reports, key=lambda item: (-len(item[1]["survivors"]), str(item[0]))):
        k = min(range(count), key=lambda i: (load[i], i))
        load[k] += len(r["survivors"])
        owner[q] = k
    return [(q, r) for q, r in reports if owner[q] == index]


def load_classification(report_path, out=OUT):
    """The cached classification of REPORT_PATH if it is current, else None (for sweep_survey)."""
    dest = out_path(out, report_path)
    if not dest.is_file():
        return None
    cached = json.loads(dest.read_text())
    if cached.get("report_sha256") != sha256(report_path.read_bytes()) or cached.get("version") != VERSION:
        return None
    return cached


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("names", nargs="*", help="functions to classify (default: every report)")
    p.add_argument("--tree", type=Path, default=ROOT,
                   help="checkout the reports were swept from (ledger, sources, git history); default this one")
    p.add_argument("--reports", type=Path, help="report directory (default TREE/local/mutation)")
    p.add_argument("--out", type=Path, default=OUT)
    p.add_argument("--normal", action="store_true", help="normal-mode reports instead of strict")
    p.add_argument("-j", "--jobs", type=int, default=os.cpu_count())
    p.add_argument("--build", type=Path, help="configured firmware build: also require its compile to agree")
    p.add_argument("--force", action="store_true", help="ignore cached classifications")
    p.add_argument("--top", type=int, default=40, help="bodies to list in the unknown ranking")
    p.add_argument("--shard", metavar="I/N", help="classify only shard I of N (0-based) of the reports with "
                   "survivors, balanced by survivor count; the summary is written as summary[-strict]-shard-I-of-N.json")
    p.add_argument("--sweep-tree", type=Path, help="checkout whose git history dates each report's source "
                   "(default TREE); the current source is still TREE's")
    p.add_argument("--write-stale-map", type=Path, metavar="FILE",
                   help="write each selected report's staleness (file name -> reason or null) to FILE and exit")
    p.add_argument("--stale-map", type=Path, metavar="FILE",
                   help="read staleness from FILE instead of git (for testq hosts, which get no .git)")
    p.add_argument("--skip-stale", action="store_true", help="list stale reports without classifying them")
    a = p.parse_args()
    global TREE, SWEEP_TREE, STALE_MAP
    TREE = a.tree.resolve()
    SWEEP_TREE = a.sweep_tree.resolve() if a.sweep_tree else None
    STALE_MAP = json.loads(a.stale_map.read_text()) if a.stale_map else None
    a.reports = a.reports or TREE / "local/mutation"
    suffix = "" if a.normal else "-strict"
    paths = sorted(a.reports.glob(f"sweep-*{suffix}.json"))
    if a.normal:
        paths = [q for q in paths if not q.stem.endswith("-strict")]
    if a.names:
        wanted = set(a.names)
        paths = [q for q in paths if q.stem[len("sweep-"):len(q.stem) - len(suffix)] in wanted]
    reports = [(q, json.loads(q.read_text())) for q in paths]
    reports = [(q, r) for q, r in reports if r.get("survivors")]
    if a.shard:
        index, count = (int(x) for x in a.shard.split("/"))
        if not 0 <= index < count:
            p.error("--shard I/N needs 0 <= I < N")
        reports = shard(reports, index, count)
        suffix_out = f"{suffix}-shard-{index}-of-{count}"
    else:
        suffix_out = suffix
    jobs_for([r["function"] for _, r in reports])
    if a.write_stale_map:
        with ThreadPoolExecutor(a.jobs) as pool:
            reasons = dict(zip([q.name for q, _ in reports], pool.map(lambda item: staleness(item[0]), reports)))
        a.write_stale_map.parent.mkdir(parents=True, exist_ok=True)
        a.write_stale_map.write_text(json.dumps(reasons, indent=1, sort_keys=True) + "\n")
        print(f"{len(reasons)} reports, {sum(1 for v in reasons.values() if v)} stale -> {a.write_stale_map}")
        return
    with ThreadPoolExecutor(a.jobs) as pool, ThreadPoolExecutor(max(2, a.jobs // 2)) as outer:
        # reports in parallel (most have one or two survivors), survivors of each on POOL
        results = list(outer.map(lambda item: classify_report(item[0], a.out, a.build, a.force, pool, a.skip_stale),
                                 reports))
    totals = {c: 0 for c in CLASSES}
    stale_n = 0
    for r in results:
        if r.get("stale") or r.get("error"):
            stale_n += len(r["survivors"]) or 0
            continue
        for c in CLASSES:
            totals[c] += r["counts"][c]
    graded = sum(totals.values())
    print(f"{len(results)} reports with survivors; {graded} survivors classified "
          f"(+{stale_n} in stale or failed reports, not counted)")
    for c in CLASSES:
        print(f"  {c:11s} {totals[c]:6d}  {100 * totals[c] / graded if graded else 0:5.1f}%")
    ranked = sorted((r for r in results if not r.get("error") and not r.get("stale")),
                    key=lambda r: (-r["counts"]["unknown"], r["function"]))
    print("ranked unknown survivors (fixture gaps):")
    for r in ranked[:a.top]:
        if not r["counts"]["unknown"]:
            break
        others = ", ".join(f"{c}={r['counts'][c]}" for c in CLASSES[:3] if r["counts"][c])
        print(f"{r['counts']['unknown']:5d} {r['function']}  [{r.get('source')}]"
              + (f"  ({others})" if others else ""))
        for s in sorted((s for s in r["survivors"] if s["class"] == "unknown"), key=lambda s: s.get("line", 0))[:8]:
            print(f"        {s['label']:28s} line {s.get('line', '?'):>5}: {s.get('code', '')[:70]}")
    stale = sorted((r for r in results if r.get("stale") or r.get("error")), key=lambda r: -len(r["survivors"]))
    if stale:
        print(f"{len(stale)} reports to re-sweep (stale or not classifiable), by survivors:")
        for r in stale:
            print(f"{len(r['survivors']):5d} {r['function']}: {r.get('stale') or r.get('error')}")
    summary = dict(version=VERSION, totals=totals, stale_survivors=stale_n,
                   bodies={r["function"]: r["counts"] for r in results})
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / f"summary{suffix_out}.json").write_text(json.dumps(summary, indent=1) + "\n")


if __name__ == "__main__":
    main()
