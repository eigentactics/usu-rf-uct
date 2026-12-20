#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Argument registers each libmesh fixture callback really receives.

The wave50/wave51 stubs record a callback's argument registers so retail and
candidate calls can be compared. They used to record a0 and a1 for every
callee, which compares a dead a1 for one-argument callees (whatever the caller
last left there) and never compares a2..a7 of wider ones.

This derives the argument registers from retail object code instead of from
the reconstructed C prototypes (which were never checked against callers):

* a direct callee in the pinned Wi-Fi archives (libmesh, libnet80211, libpp,
  libcore, libespnow, libsmartconfig, libwapi): the a0..a7 registers live at
  its entry, by backward liveness over its retail disassembly (calls use the
  callee's own live-in set, iterated to a fixpoint; returns use nothing, so a
  value passed straight back is not counted);
* an OS adapter slot osi_slot_<offset>: the parameter count of that member of
  struct wifi_osi_funcs (net80211/osi_funcs.h, ESP-IDF wifi_os_adapter.h);
* a few C library routines with fixed standard signatures.

Anything else keeps the old two-register default. Writes mesh_live_args.json.

  python3 oracle/rv32/mesh_live_args.py
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
LIBS = ["libmesh.a", "libnet80211.a", "libpp.a", "libcore.a", "libespnow.a", "libsmartconfig.a", "libwapi.a"]
LIBC = {"memcpy": 3, "memset": 3, "memcmp": 3, "memmove": 3, "strlen": 1, "strcmp": 2, "strncmp": 3,
        "strncpy": 3, "strcpy": 2, "strchr": 2, "strstr": 2, "free": 1, "malloc": 1, "calloc": 2, "abs": 1,
        "strnlen": 2}
# Fixture callees defined outside the pinned archives, from their real prototypes
EXTERNAL = {
    "esp_wifi_connect": [],                # esp_err_t esp_wifi_connect(void): esp_wifi.h
    "esp_wifi_disconnect": [],             # esp_err_t esp_wifi_disconnect(void): esp_wifi.h
    "esp_mesh_send_event_internal": [0, 1, 2],   # (int32_t, void *, size_t): components/esp_wifi/src/mesh_event.c
    "crc32_le": [0, 1, 2],                 # uint32_t crc32_le(uint32_t, uint8_t const *, uint32_t): ROM esp_rom_crc.h
}
# libgcc helpers (RISC-V ilp32 soft float: a float in one register, a double or 64-bit integer in two)
LIBGCC = {**{n: 1 for n in ("__extendsfdf2", "__floatunsisf", "__floatsisf", "__fixsfsi", "__fixunssfsi", "__ctzsi2",
                            "__clzsi2", "__floatsidf", "__floatunsidf", "__popcountsi2")},
          **{n: 2 for n in ("__divsf3", "__mulsf3", "__subsf3", "__addsf3", "__ltsf2", "__lesf2", "__gtsf2", "__gesf2",
                            "__eqsf2", "__nesf2", "__truncdfsf2", "__floatundisf", "__floatdisf", "__fixdfsi",
                            "__fixunsdfsi", "__mulsi3", "__divsi3", "__udivsi3", "__modsi3", "__umodsi3",
                            "__extenddftf2", "__unordsf2")},
          **{n: 3 for n in ("__ashldi3", "__lshrdi3", "__ashrdi3")},
          **{n: 4 for n in ("__divdi3", "__udivdi3", "__moddi3", "__umoddi3", "__muldi3", "__muldf3", "__divdf3",
                            "__adddf3", "__subdf3", "__ltdf2", "__ledf2", "__gtdf2", "__gedf2", "__eqdf2", "__nedf2")}}
ARGS = [f"a{i}" for i in range(8)]
CALL_CLOBBER = set(ARGS) | {f"t{i}" for i in range(7)} | {"ra"}
REG = re.compile(r"\b(zero|ra|sp|gp|tp|t[0-6]|s[0-9]|s1[01]|a[0-7]|fp)\b")
SECTION = re.compile(r"^Disassembly of section \.(?:text|iram1|wifi\w*iram|wifirxiram|wifislprxiram|wifislpiram)\.(\S+):")
# A function's own label. Numbered IRAM sections (.wifislprxiram.2: pm_is_waked) are named after the
# function they hold only through it, not through the section name.
LABEL = re.compile(r"^[0-9a-f]+ <([^.>][^>]*)>:$")
SYM_RELOC = re.compile(r"^\s*([0-9a-f]+):\s+R_RISCV_(?:HI20|LO12_I|LO12_S|PCREL_HI20|PCREL_LO12_I)\s+(\S+)")
OSI_TABLE = "g_osi_funcs_p"                        # the OS adapter table: calls through it are osi_slot_<offset>
LOCAL = re.compile(r"^[0-9a-f]+ <\.[^>]+>:$")      # a local label: a branch or switch-table target
INSN = re.compile(r"^\s*([0-9a-f]+):\s+([0-9a-f]+)\s+(\S+)\s*(.*)$")
RELOC = re.compile(r"^\s*([0-9a-f]+):\s+R_RISCV_(CALL|CALL_PLT|JAL|RVC_JUMP)\s+(\S+)")
STORES = {"sb", "sh", "sw", "c.sw", "c.swsp", "fsw", "c.fsw", "c.fswsp"}
BRANCHES = {"beq", "bne", "blt", "bge", "bltu", "bgeu", "c.beqz", "c.bnez"}
RD_READ = {"c.add", "c.addi", "c.slli", "c.srli", "c.srai", "c.andi", "c.sub", "c.xor", "c.or", "c.and",
           "c.addi16sp"}


def regs(text):
    return [("s0" if r == "fp" else r) for r in REG.findall(text.split("#")[0])]


def parse(objdump):
    funcs = {}
    current, labelled = None, False
    for line in objdump.splitlines():
        m = SECTION.match(line)
        if m:
            current = funcs.setdefault(m.group(1), [])
            continue
        if current is None:
            continue
        m = LABEL.match(line)
        if m:
            current = funcs.setdefault(m.group(1), [])
            continue
        if LOCAL.match(line):
            labelled = True
            continue
        m = RELOC.match(line)
        if m and current:
            target = m.group(3).split("+")[0]
            current[-1]["reloc"] = target
            continue
        m = SYM_RELOC.match(line)
        if m and current:
            current[-1]["sym"] = m.group(2).split("+")[0]                     # HI20/LO12 of a data symbol
            continue
        m = INSN.match(line)
        if m:
            ops = m.group(4).split("#")[0].split("<")[0].strip()
            current.append(dict(addr=int(m.group(1), 16), mn=m.group(3), ops=ops, reloc=None, label=labelled))
            labelled = False
    return funcs


def cfg(insns):
    """Per instruction: (uses, defs, successors, call_target or None, is_call)."""
    index = {ins["addr"]: i for i, ins in enumerate(insns)}
    out = []
    pending_call = None
    # What a register holds, along straight-line code (reset at a label and by a call): ("sym", name) the
    # address of a data symbol, ("osi_tab",) the OS adapter table, ("osi", offset) one of its slots,
    # ("table", name) an address into a local (switch) table, ("switch",) a value loaded from one.
    held = {}
    for i, ins in enumerate(insns):
        mn, ops = ins["mn"], ins["ops"]
        if ins.get("label"):
            held = {}
        o = [x.strip() for x in ops.split(",")] if ops else []
        sym = ins.get("sym")
        if mn in ("lui", "auipc") and sym and o:
            held[o[0]] = ("sym", sym)
        elif mn in ("addi", "c.addi") and o and len(o) >= 2 and held.get(o[1] if len(o) == 3 else o[0], (None,))[0] == "sym":
            held[o[0]] = held[o[1] if len(o) == 3 else o[0]]
        elif mn in ("lw", "c.lw", "c.lwsp") and len(o) == 2:
            mm = re.match(r"(-?\d+)\((\w+)\)", o[1])
            base = held.get(mm.group(2)) if mm else None
            if base and base[0] == "sym" and base[1] == OSI_TABLE:
                held[o[0]] = ("osi_tab",)
            elif base and base[0] == "osi_tab":
                held[o[0]] = ("osi", int(mm.group(1)))
            elif base and base[0] == "table":
                held[o[0]] = ("switch",)
            else:
                held.pop(o[0], None)
        elif mn in ("add", "c.add") and o:
            srcs = [held.get(x) for x in (o[1:] if mn == "add" else o)]
            tab = next((x for x in srcs if x and x[0] in ("sym", "table") and not x[1].startswith(OSI_TABLE)), None)
            held[o[0]] = ("table", tab[1]) if tab else None
            if held[o[0]] is None:
                held.pop(o[0])
        elif o and mn not in STORES and mn not in BRANCHES and mn not in ("jal", "c.j", "c.jal", "jalr", "c.jr", "c.jalr"):
            held.pop(o[0], None)
        # A branch or jump target is a hex address ("a6" would read as a register).
        rs = regs(ops.rsplit(",", 1)[0] if mn in BRANCHES and "," in ops else
                  ("" if mn in ("c.j", "c.jal") else (ops.split(",")[0] if mn == "jal" else ops)))
        nxt = [i + 1] if i + 1 < len(insns) else []
        target = None
        m = re.search(r"(?:^|,)\s*([0-9a-f]+)\s*$", ops)
        if m and (mn in BRANCHES or mn in ("jal", "c.j", "c.jal")):
            target = index.get(int(m.group(1), 16))
        uses, defs, succ, callee, call = set(), set(), nxt, None, False
        if mn == "auipc" and ins["reloc"]:
            pending_call = ins["reloc"]
            defs = {rs[0]}
            out.append((uses, defs, succ, None, False))
            continue
        if mn in STORES or mn in BRANCHES:
            uses = set(rs)
            if mn in BRANCHES:
                succ = nxt + ([target] if target is not None else [])
        elif mn in ("jal", "c.j", "c.jal"):
            rd = "ra" if mn == "c.jal" else ("zero" if mn == "c.j" else (rs[0] if rs else "ra"))
            if rd == "ra":
                call, callee = True, ins["reloc"]
            else:
                succ = [target] if target is not None else []
        elif mn in ("jalr", "c.jr", "c.jalr"):
            if mn == "jalr":
                rd, base = rs[0], rs[-1]
            else:
                rd, base = ("ra" if mn == "c.jalr" else "zero"), rs[0]
            uses = {base}
            slot = held.get(base)
            target_name = pending_call or (f"osi_slot_{slot[1]}" if slot and slot[0] == "osi" else None)
            if rd == "ra":
                call, callee = True, target_name
            elif base == "ra":
                succ = []  # return
            elif slot and slot[0] == "switch":
                # a switch dispatch (review 49): its targets are the function's local labels (a superset
                # of the table's entries)
                succ = [k for k, x in enumerate(insns) if x.get("label")]
            else:
                call, callee, succ = True, target_name, []  # tail call (target_name None: unknown)
        elif mn == "c.mv":
            defs, uses = {rs[0]}, {rs[1]}
        elif mn in RD_READ:
            defs, uses = {rs[0]}, set(rs)
        elif mn in ("c.li", "c.lui", "lui", "auipc"):
            defs = {rs[0]} if rs else set()
        elif rs:
            defs, uses = {rs[0]}, set(rs[1:])
        if call:
            defs = defs | CALL_CLOBBER
            held = {r: v for r, v in held.items() if r not in CALL_CLOBBER}
        pending_call = None if mn != "auipc" else pending_call
        out.append((uses - {"zero"}, defs - {"zero"}, succ, callee, call))
    return out


def live_in(graph, known, unknown=(), ret_uses=()):
    live = live_sets(graph, known, unknown, ret_uses)
    return live[0] if live else set()


def live_sets(graph, known, unknown=(), ret_uses=()):
    """The live-in set of every instruction of GRAPH. KNOWN: callee -> the registers it reads; a call to a
    callee KNOWN lacks (or an indirect call) reads UNKNOWN; a return reads RET_USES. The defaults (both
    empty) are the original dataflow, which btdm_live_args.py keeps; mesh_live_args uses the conservative
    one (review 49: an unknown or indirect call reads a0..a7, a return reads a0)."""
    unknown, ret_uses = set(unknown), set(ret_uses)
    live = [set() for _ in graph]
    changed = True
    while changed:
        changed = False
        for i in range(len(graph) - 1, -1, -1):
            uses, defs, succ, callee, call = graph[i]
            after = set().union(*(live[s] for s in succ)) if succ else set()
            extra = (set(known[callee]) if callee in known else set(unknown)) if call else set()
            if not succ and not call and "ra" in uses:
                extra = set(ret_uses)                                         # a return
            new = (uses | extra) | (after - defs)
            if new != live[i]:
                live[i] = new
                changed = True
    return live


def abi_variadic(insns):
    """A prologue that saves a5, a6 and a7 at frame-12, frame-8 and frame-4 (the va_list save area)."""
    if not insns or insns[0]["mn"] not in ("c.addi16sp", "addi") or "sp" not in insns[0]["ops"]:
        return False
    try:
        frame = -int(insns[0]["ops"].split(",")[-1], 0)
    except ValueError:
        return False
    saved = {}
    for i in insns[1:40]:
        m = re.match(r"(a[5-7]),(\d+)\(sp\)$", i["ops"].replace(" ", "")) if i["mn"] in ("sw", "c.swsp") else None
        if m:
            saved.setdefault(m.group(1), int(m.group(2)))
    return saved.get("a7") == frame - 4 and saved.get("a6") == frame - 8 and saved.get("a5") == frame - 12


HEADER_DIRS = ("components/esp_wifi", "components/wpa_supplicant", "components/esp_rom", "components/esp_event",
               "components/esp_hw_support/include", "components/log")


def header_prototypes(names):
    """{name: (variadic?, parameter count)} for each of NAMES declared in an ESP-IDF header under HEADER_DIRS."""
    import os
    idf = Path(os.environ.get("IDF_PATH", Path.home() / "esp/esp-idf"))
    found = {}

    def count(params):
        params = params.strip()
        if params in ("", "void"):
            return 0
        depth, n = 0, 1
        for ch in params:
            depth += ch == "("
            depth -= ch == ")"
            n += ch == "," and depth == 0
        return n
    proto = re.compile(r"\b([A-Za-z_]\w*)\s*\(([^;{}()]*(?:\([^()]*\)[^;{}()]*)*)\)\s*(?:__attribute__\s*\(\(.*?\)\)\s*)?;", re.S)
    for d in HEADER_DIRS:
        for h in (idf / d).rglob("*.h"):
            text = re.sub(r"/\*.*?\*/|//[^\n]*", "", h.read_text(errors="replace"), flags=re.S)
            for m in proto.finditer(text):
                if m.group(1) in names:
                    found.setdefault(m.group(1), ("..." in m.group(2), count(m.group(2))))
    return found


ANY_RELOC = re.compile(r"^[0-9a-f]+\s+R_RISCV_(\w+)\s+(\S+)")


def idf_identifiers():
    """Every identifier in ESP-IDF's C sources and headers (components/): a function named there may be
    called from code outside the pinned archives."""
    import os
    idf = Path(os.environ.get("IDF_PATH", Path.home() / "esp/esp-idf")) / "components"
    words = set()
    for path in idf.rglob("*"):
        if path.suffix in (".c", ".h") and path.is_file():
            words |= set(re.findall(r"\b[A-Za-z_]\w*\b", path.read_text(errors="replace")))
    return words


def ret_unused(graphs, known, address_taken, outside):
    """Review 47 R-B (coordinator ruling): a body's a0 at `ret` is a use only when some caller reads it.
    Returns the functions whose result no caller reads (mesh_ret_unused.json): at least one direct call site in
    the pinned archives, a0 dead after every one of them (tail calls pass the caller's own use on), no
    address taken by a non-call relocation (a callback), and a name no ESP-IDF source or header mentions
    (no caller outside the archives)."""
    sites, used, tails = {}, set(), {}
    for name, g in graphs.items():
        live = live_sets(g, known, ARGS, ("a0",))
        for i, (uses, defs, succ, callee, call) in enumerate(g):
            if not (call and callee):
                continue
            if not succ:
                tails.setdefault(callee, set()).add(name)
                continue
            sites[callee] = sites.get(callee, 0) + 1
            if "a0" in set().union(*(live[k] for k in succ)):
                used.add(callee)
    changed = True
    while changed:
        changed = False
        for callee, callers in tails.items():
            if callee not in used and any(c in used or c not in sites for c in callers):
                used.add(callee)
                changed = True
    unused = sorted(n for n in graphs if (sites.get(n) or tails.get(n)) and n not in used
                    and n not in address_taken and n not in outside)
    print(len(unused), "functions whose result no caller reads")
    return unused


def fixpoint(graphs, static, ret_of, unknown=ARGS):
    """Every function's live argument registers, iterated to a fixpoint. Returns ({name: [indexes]}, the
    callee table used: STATIC prototypes plus the computed sets, as register names)."""
    known, prev = dict(static), None
    for _ in range(40):
        new = {name: sorted(int(r[1]) for r in live_in(g, known, unknown, ret_of(name)) if r in ARGS)
               for name, g in graphs.items()}
        if new == prev:
            break
        prev = new
        known = {**static, **{k: [f"a{i}" for i in v] for k, v in new.items()}}
    else:
        raise RuntimeError("argument live sets did not converge")
    return prev, known


def wide_results(graphs, known, unused):
    """Callees whose a1 some caller reads after the call (a 64-bit result: review 49, WIDE_STUBS)."""
    wide = set()
    for name, g in graphs.items():
        live = live_sets(g, known, ARGS, () if name in unused else ("a0",))
        for uses, defs, succ, callee, call in g:
            if call and callee and succ and "a1" in set().union(*(live[k] for k in succ)):
                wide.add(callee)
    print(len(wide), "callees whose a1 a caller reads")
    return sorted(wide)


def ld_identifiers():
    """Every identifier in ESP-IDF's linker scripts (ROM tables name functions the ROM calls)."""
    import os
    idf = Path(os.environ.get("IDF_PATH", Path.home() / "esp/esp-idf")) / "components"
    words = set()
    for path in idf.rglob("*.ld"):
        words |= set(re.findall(r"\b[A-Za-z_]\w*\b", path.read_text(errors="replace")))
    return words


def osi_slots():
    text = (ROOT / "targets/esp32c3/baseline/main/rate_helpers/net80211/osi_funcs.h").read_text()
    slots = {}
    for m in re.finditer(r"\(\*_\w+\)\(([^;]*)\);\s*/\*\s*\+0x([0-9a-f]+)", text):
        params = m.group(1).rsplit(")", 1)[0].strip()
        if "..." in params:
            continue
        n = 0 if params in ("", "void") else params.count(",") + 1
        slots[f"osi_slot_{int(m.group(2), 16)}"] = list(range(n))
    return slots


def main(out=None):
    """Write the tables to OUT (default: this directory; `--out DIR` on the command line)."""
    out = Path(out) if out else HERE
    sys.path.insert(0, str(HERE.parents[1] / "tools" / "leaf-campaign"))
    objdump = "riscv32-esp-elf-objdump"
    lib_dir = Path.home() / "esp/esp-idf/components/esp_wifi/lib/esp32c3"
    graphs, raw, address_taken = {}, {}, set()
    with tempfile.TemporaryDirectory() as work:
        for lib in LIBS:
            members = subprocess.check_output(["ar", "t", lib_dir / lib], text=True).split()
            for member in members:
                data = subprocess.check_output(["ar", "p", lib_dir / lib, member])
                path = Path(work) / member
                path.write_bytes(data)
                dump = subprocess.check_output([objdump, "-d", "-r", "-M", "no-aliases", path], text=True)
                for line in subprocess.check_output([objdump, "-r", path], text=True).splitlines():
                    m = ANY_RELOC.match(line)
                    if m and m.group(1) not in ("CALL", "CALL_PLT", "JAL", "RVC_JUMP", "RELAX", "BRANCH",
                                                "RVC_BRANCH"):
                        address_taken.add(m.group(2).split("+")[0])
                for name, insns in parse(dump).items():
                    if insns and name not in graphs:
                        graphs[name] = cfg(insns)
                        raw[name] = insns
    # Variadic callees spill a1..a7 in their prologue; their live-in set says nothing
    # about what a caller passes, so they are neither propagated nor reported.
    # Variadic: the ESP-IDF/ROM header's prototype says so (`...`); with no header, the RISC-V ABI's
    # register save area: the unnamed a5..a7 (at least) are spilled at the very top of the frame
    # (a7 at frame-4, a6 at frame-8, a5 at frame-12), where a fixed-argument function keeps ra/s0.
    # esp_wifi_set_sta_key_internal (9 named parameters) spills a5..a7 elsewhere and is not variadic.
    headers = header_prototypes(set(raw))
    abi = {name for name, insns in raw.items() if abi_variadic(insns)}
    variadic = {name for name in raw if name in headers and headers[name][0]} | {name for name in abi if name not in headers}
    print("variadic by header:", sorted(n for n in variadic if n in headers))
    print("variadic by the ABI save-area fallback (no header):", sorted(n for n in variadic if n not in headers))
    for name in variadic:
        graphs.pop(name, None)
    # Review 49: an unknown or indirect call reads a0..a7, and a return reads a0 (call -> epilogue -> ret
    # passes the callee's result on). First the return-use set, with every return reading a0; then the
    # argument live sets, where a return reads a0 unless no caller reads the function's result.
    # Callees outside the archives: the OS adapter slots, the C library, libgcc, the prototypes above, and
    # any other function an ESP-IDF header declares (non-variadic); the rest read a0..a7 (unknown).
    outside_callees = {c for g in graphs.values() for *_, c, call in g if call and c and c not in graphs}
    decl = {n: v for n, v in header_prototypes(outside_callees).items() if not v[0]}
    static_idx = {**{n: list(range(k)) for n, (_, k) in decl.items()}, **{n: list(range(k)) for n, k in LIBGCC.items()},
                  **osi_slots(), **{k: list(range(n)) for k, n in LIBC.items()}, **EXTERNAL}
    static = {k: [f"a{i}" for i in v] for k, v in static_idx.items()}
    unresolved = sorted(c for c in outside_callees if c not in static and c not in variadic)
    print(len(outside_callees), "outside callees;", len(unresolved), "unresolved (read a0..a7):", unresolved[:30])
    _, known = fixpoint(graphs, static, lambda name: ("a0",))
    unused = ret_unused(graphs, known, address_taken, idf_identifiers() | ld_identifiers())
    unused_set = set(unused)
    known_idx, known = fixpoint(graphs, static, lambda name: () if name in unused_set else ("a0",))
    wide = wide_results(graphs, known, unused_set)
    # Two argument tables (review 49 items 2 and 6): mesh_live_args_conservative.json, the dataflow above,
    # says which registers a callee may read, for the label realization and screen (ii), where reading too
    # many only labels more. mesh_live_args.json keeps the original dataflow (returns and calls the tables do
    # not know read nothing): the fixture records and grades exactly those registers, and recording a
    # register retail never reads would compare a dead value (a false behaviour failure).
    conservative = {**{k: v for k, v in known_idx.items()}, **static_idx}
    precise_idx, _ = fixpoint(graphs, {}, lambda name: (), unknown=())
    result = {k: v for k, v in precise_idx.items()}
    print("variadic:", sorted(variadic))
    result.update(osi_slots())
    result.update(EXTERNAL)
    result.update({k: list(range(n)) for k, n in LIBC.items()})
    (out / "mesh_live_args.json").write_text(json.dumps(dict(sorted(result.items())), separators=(",", ":")) + "\n")
    (out / "mesh_live_args_conservative.json").write_text(json.dumps(dict(sorted(conservative.items())),
                                                                     separators=(",", ":")) + "\n")
    (out / "mesh_ret_unused.json").write_text(json.dumps(unused, indent=0) + "\n")
    (out / "mesh_wide_results.json").write_text(json.dumps(wide, indent=0) + "\n")
    print(len(result), "callees;", sum(1 for v in result.values() if len(v) != 2 or v != [0, 1]), "differ from a0/a1")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None)
