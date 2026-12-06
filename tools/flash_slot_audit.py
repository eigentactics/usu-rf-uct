#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Find flash-build C bodies that call through a ROM function-table slot where retail calls
something else (bugs #45 and #46).

Most libbtdm_app_flash.a bodies are graded and built from a C file shared with
libbtdm_app.a (targets/esp32c3/baseline/main/rate_helpers/NAME.c). The IRAM retail object calls controller
functions through ROM tables (r_ip_funcs_p, r_modules_funcs_p, r_plf_funcs_p, ...), and the
shared C does the same. The flash retail object calls them directly instead, and at some call
sites the direct callee is a patched function (r_llc_con_upd_param_in_range_hack) rather than
the one the slot holds (r_llc_con_upd_param_in_range). The oracle resolves a slot with the
wave59_callbacks slot map, so the C passes until a case makes the callee's identity visible.

The flash build compiles btdm_flash_helpers/NAME.c when it exists, else rate_helpers/NAME.c
(integration.cmake's C3_BTDM_SRC_DIR; extern_arity_audit.py follows the same rule). For every
libbtdm_app_flash.a ledger body this audit compiles that source as verify_btdm_flash.py does
(-DCONFIG_BT_CTRL_RUN_IN_FLASH_ONLY=1, so rate_helpers/btdm/variant.h selects the flash code),
disassembles it, and finds each load of a slot of a *_funcs_p table. It then disassembles the
retail flash body (objdump -dr on the pinned archive, following calls into the member's local
functions) and checks each slot:

  same-slot     retail loads the same slot                                    (fine)
  direct        retail calls the slot's function directly by name             (fine)
  variant       retail calls NAME_hack / NAME_eco / ... and not NAME          HIT
  other-slot    retail loads a different slot of the table and not this one   HIT
  absent        retail neither calls the slot's function nor loads the slot   HIT (triage)

The slot's function is the oracle's name (wave59_callbacks IP/MOD/PLF_MAP); tables without a
map (r_osi_funcs_p, r_hli_funcs_p, ...) compare by slot. "board" gives what the flash firmware's
shim table (btdm_flash_rom_tables.c) puts in the slot. Separately, every btdm_flash_helpers/NAME.c
must be listed as ${C3_BTDM_SRC_DIR}/NAME.c in integration.cmake, or the firmware links the shared
copy the oracle no longer grades ("unselected"). With --direct, a C direct call to NAME
where retail calls only a NAME_* variant is reported as well (kind direct-variant).

    source ~/esp/esp-idf/export.sh
    python3 -B tools/flash_slot_audit.py [--json OUT] [--direct] [FN ...]

Exit status 1 when a hit is found.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
HELPERS = ROOT / "targets/esp32c3/baseline/main"
ARCHIVE = Path(os.environ.get("IDF_PATH", Path.home() / "esp/esp-idf")) / \
    "components/bt/controller/lib_esp32c3_family/esp32c3/libbtdm_app_flash.a"
SHIM = HELPERS / "btdm_flash_rom_tables.c"
CMAKE = ROOT / "tools/leaf-campaign/integration.cmake"
CFLAGS = ["-march=rv32imc", "-mabi=ilp32", "-Os", "-msmall-data-limit=0", "-ffreestanding", "-fno-common",
          "-ffunction-sections", "-fdata-sections", "-DCONFIG_BT_CTRL_RUN_IN_FLASH_ONLY=1"]
MAPS = {"r_ip_funcs_p": "IP_MAP", "r_modules_funcs_p": "MOD_MAP", "r_plf_funcs_p": "PLF_MAP"}
SHIM_ARRAYS = {"r_ip_funcs_p": "ip_funcs", "r_modules_funcs_p": "modules_funcs", "r_plf_funcs_p": "plf_funcs"}
TABLE = re.compile(r"^\w+_funcs_p$")
# Hits triaged as firmware-equivalent (evidence/flash-slot-audit/README.md). Reported,
# but not counted in the exit status.
TRIAGED = {
    ("r_lld_adv_start_hook", "r_ip_funcs_p", 2324): "retail inlines r_ble_ll_qa_config_get (lld_adv.o, "
        "returns .LANCHOR0, the struct retail reads); the flash shim's slot 581 holds that function",
    ("r_lld_adv_ext_pkt_prepare_set_hack", "r_ip_funcs_p", 2324): "retail inlines r_ble_ll_qa_config_get "
        "(same member, same .LANCHOR0); the flash shim's slot 581 holds that function",
}
VARIANT = re.compile(r"_(hack|eco|new|esp|patch|fixed)\d*$")

HEADER = re.compile(r"^[0-9a-f]+ <([^>]+)>:$")
MEMBER = re.compile(r"^(\S+\.o):\s+file format")
INSN = re.compile(r"^\s*([0-9a-f]+):\s+(?:[0-9a-f]{4,8}\s+)+\s*(\S+)\s*(.*)$")
RELOC = re.compile(r"^\s*([0-9a-f]+):\s+(R_RISCV_\w+)\s+(\S+)")
MEMOP = re.compile(r"^(\w+),(-?\d+)\((\w+)\)")
REGS = re.compile(r"^(\w+)(?:,(\w+))?")


def tool(name):
    return shutil.which(f"riscv32-esp-elf-{name}") or f"riscv32-esp-elf-{name}"


def parse(text):
    """{(member, function): [(offset, mnemonic, operands, {reloc type: symbol})]} from objdump -dr."""
    out, member, fn, last = {}, "", None, None
    for line in text.splitlines():
        if m := MEMBER.match(line):
            member, fn = m[1], None
            continue
        if m := HEADER.match(line):
            if not m[1].startswith(".L"):
                fn = out.setdefault((member, m[1]), [])
            continue
        if fn is None:
            continue
        if m := RELOC.match(line):
            if last is not None and m[2] != "R_RISCV_RELAX":
                last[3][m[2]] = m[3]
            continue
        if m := INSN.match(line):
            last = (int(m[1], 16), m[2], m[3].split("#")[0].strip(), {})
            fn.append(last)
    return out


def norm(name):
    """GCC's split or specialised copies (NAME.part.0, NAME.isra.0, NAME.constprop.0) are NAME."""
    return re.sub(r"(\.(part|isra|constprop|cold)\.\d+)+$", "", name)


def events(insns):
    """[(offset, kind, value)]: ("call", name) for direct calls and tail calls, ("ref", name) for an
    address taken with lui/addi, ("slot", (table, byte
    offset)) for each load from a ROM function table. Table pointers are followed through registers
    and stack spills within the function."""
    addr, base, stack, out = {}, {}, {}, []
    for off, op, ops, rel in insns:
        sym = next(iter(rel.values()), None)
        call = rel.get("R_RISCV_CALL") or rel.get("R_RISCV_CALL_PLT") or rel.get("R_RISCV_JAL")
        if call:
            out.append((off, "call", call))
        elif sym and op in ("lui", "addi", "auipc") and not TABLE.match(sym) and not sym.startswith((".", "*")):
            out.append((off, "ref", sym))  # a function's address (callback registration)
        mem = MEMOP.match(ops)
        regs = REGS.match(ops)
        rd = regs[1] if regs else None
        if op == "lui" and sym and TABLE.match(sym):
            addr[rd] = sym
            base.pop(rd, None)
            continue
        if op == "addi" and sym and TABLE.match(sym) and "R_RISCV_LO12_I" in rel:
            addr[rd] = sym
            base.pop(rd, None)
            continue
        if op in ("lw", "c.lw", "c.lwsp", "lwsp") and mem:
            rd, disp, rs = mem[1], int(mem[2]), mem[3]
            if sym and TABLE.match(sym) and "R_RISCV_LO12_I" in rel:
                table = sym
            elif rs in addr and disp == 0 and not rel:
                table = addr[rs]
            else:
                table = None
            if rs in base and not rel:
                out.append((off, "slot", (base[rs][0], base[rs][1] + disp)))
                table = None
            elif rs == "sp" and disp in stack:
                table = stack[disp]
            addr.pop(rd, None)
            base.pop(rd, None)
            if table:
                base[rd] = (table, 0)
            continue
        if op in ("addi", "c.addi") and not rel and regs and regs[2] in base:
            # A slot past 2047 bytes: addi rX, base, 2047; lw rY, disp(rX).
            m = re.match(r"^\w+,\w+,(-?\d+)$", ops)
            if m:
                t, delta = base[regs[2]]
                addr.pop(rd, None)
                base[rd] = (t, delta + int(m[1]))
                continue
        if op in ("sw", "c.sw", "c.swsp", "swsp") and mem:
            if mem[3] == "sp":
                if mem[1] in base:
                    stack[int(mem[2])] = base[mem[1]]
                else:
                    stack.pop(int(mem[2]), None)
            continue
        if op in ("mv", "c.mv") and regs and regs[2]:
            for d in (addr, base):
                d.pop(rd, None)
                if regs[2] in d:
                    d[rd] = d[regs[2]]
            continue
        if op.startswith(("b", "j", "s", "c.b", "c.j", "c.s", "fence", "ecall", "ebreak")) and op not in (
                "sll", "slli", "srl", "srli", "sra", "srai", "slt", "slti", "sltu", "sltiu", "sub", "c.slli",
                "c.srli", "c.srai", "c.sub"):
            if op in ("jal", "jalr", "c.jal", "c.jalr"):
                for r in ("ra", "a0", "a1", "a2", "a3", "a4", "a5", "a6", "a7", "t0", "t1", "t2", "t3", "t4",
                          "t5", "t6"):
                    addr.pop(r, None)
                    base.pop(r, None)
            continue
        if rd:
            addr.pop(rd, None)
            base.pop(rd, None)
    return out


def closure(bodies, member, fn, local):
    """Events of FN and of the member's local functions it calls (C statics may be inlined)."""
    seen, todo, out = set(), [fn], []
    while todo:
        f = todo.pop()
        if f in seen or (member, f) not in bodies:
            continue
        seen.add(f)
        for ev in events(bodies[(member, f)]):
            out.append((f, *ev))
            if ev[1] == "call" and ev[2] in local:
                todo.append(ev[2])
    return out


def local_functions(objdump_t):
    """{member: {local text symbols}} from objdump -t."""
    out, member = {}, ""
    for line in objdump_t.splitlines():
        if m := MEMBER.match(line):
            member = m[1]
        parts = line.split()
        if len(parts) >= 6 and parts[1] == "l" and "F" in parts[2:4]:
            out.setdefault(member, set()).add(parts[-1])
    return out


def slot_maps():
    sys.path.insert(0, str(ROOT / "oracle/rv32"))
    import wave59_callbacks as w59
    maps = {t: getattr(w59, m) for t, m in MAPS.items()}
    board = {}
    if SHIM.is_file():
        text = SHIM.read_text()
        for t, array in SHIM_ARRAYS.items():
            body = re.search(rf"static void \*{array}\[\d+\] = \{{(.*?)\n\}};", text, re.S)
            board[t] = {int(i): n for i, n in re.findall(r"\[(\d+)\] = \(void \*\)(\w+)", body[1])} if body else {}
    return maps, board


def slot_name(maps, table, disp):
    if table in maps and disp % 4 == 0:
        return maps[table].get(disp // 4)
    return None


def flash_bodies(ledger=None):
    """[(function, member, source path)] for every libbtdm_app_flash.a ledger body, with the
    source the flash build compiles: btdm_flash_helpers/NAME.c, else rate_helpers/NAME.c."""
    ledger = ledger or json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"]
    out = []
    for key, e in sorted(ledger.items()):
        if Path(e.get("archive", "")).name != "libbtdm_app_flash.a":
            continue
        fn = key.split("::", 1)[-1]
        stem = Path(e.get("source") or f"{fn}.c").stem
        src = HELPERS / "btdm_flash_helpers" / f"{stem}.c"
        if not src.is_file():
            src = HELPERS / "rate_helpers" / f"{stem}.c"
        out.append((fn, e.get("member"), src))
    return out


def unselected(cmake=CMAKE, helpers=HELPERS):
    """btdm_flash_helpers/NAME.c files the firmware build does not compile: integration.cmake
    lists NAME.c under ${C3_RATE_SOURCE_DIR} (or not at all), so the flash build links the shared
    rate_helpers/ body although the oracle grades the flash copy."""
    text = cmake.read_text()
    return sorted(p.name for p in (helpers / "btdm_flash_helpers").glob("*.c")
                  if f'"${{C3_BTDM_SRC_DIR}}/{p.name}"' not in text and p.name != "w59_link_aliases.c"
                  and f"/{p.name}" in text)


def compile_events(src, tmp):
    obj = Path(tmp) / (src.stem + ("_flash" if src.parent.name == "btdm_flash_helpers" else "") + ".o")
    r = subprocess.run([tool("gcc"), *CFLAGS, f"-I{src.parent}", f"-I{HELPERS / 'rate_helpers'}", "-c", str(src),
                        "-o", str(obj)], capture_output=True, text=True)
    if r.returncode:
        return None, r.stderr.strip()[:300]
    dis = subprocess.run([tool("objdump"), "-dr", str(obj)], capture_output=True, text=True, check=True).stdout
    evs = [(f, *ev) for (_m, f), insns in parse(dis).items() for ev in events(insns)]
    return evs, ""


def check(fn, member, src, c_events, retail_events, maps, board, direct=False):
    """Findings for one body: list of dicts (kind, slot, oracle name, board name, retail callees)."""
    r_calls = {norm(v) for _f, _o, k, v in retail_events if k in ("call", "ref")} - {fn}
    r_slots = {v for _f, _o, k, v in retail_events if k == "slot"}
    c_calls = {norm(v) for _f, _o, k, v in c_events if k in ("call", "ref")} - {fn}
    c_slots = {v for _f, _o, k, v in c_events if k == "slot"}
    c_names = c_calls | {slot_name(maps, *s) for s in c_slots}
    extra = sorted(n for n in r_calls - c_names if not n.startswith((".L", "memcpy", "memset", "memcmp")))
    found, seen = [], set()
    for _f, off, kind, value in c_events:
        if kind != "slot" or value in seen:
            continue
        seen.add(value)
        table, disp = value
        name = slot_name(maps, table, disp)
        if value in r_slots or (name and name in r_calls):
            continue
        variants = sorted(n for n in r_calls if name and n.startswith(name + "_") and VARIANT.search(n))
        other = sorted(s for s in r_slots - c_slots if s[0] == table)
        verdict = "variant" if variants else "other-slot" if other else "absent"
        if (fn, table, disp) in TRIAGED:
            verdict = "triaged"
        found.append({"function": fn, "member": member, "source": str(src.relative_to(ROOT)), "kind": verdict,
                      "table": table, "offset": disp, "c_offset": off, "oracle": name,
                      "board": board.get(table, {}).get(disp // 4) if disp % 4 == 0 else None,
                      "retail": variants or [f"{t}[{d}]" for t, d in other] or extra})
    if direct:
        for name in sorted(c_calls - r_calls):
            variants = sorted(n for n in r_calls if n.startswith(name + "_") and VARIANT.search(n))
            if variants and not any(slot_name(maps, *s) == name for s in r_slots):
                found.append({"function": fn, "member": member, "source": str(src.relative_to(ROOT)),
                              "kind": "direct-variant", "table": None, "offset": None, "c_offset": None,
                              "oracle": name, "board": None, "retail": variants})
    return found


def audit(bodies, archive=ARCHIVE, direct=False, jobs=os.cpu_count()):
    maps, board = slot_maps()
    text = subprocess.run([tool("objdump"), "-dr", str(archive)], capture_output=True, text=True, check=True).stdout
    retail = parse(text)
    local = local_functions(subprocess.run([tool("objdump"), "-t", str(archive)], capture_output=True, text=True,
                                           check=True).stdout)
    hits, errors, checked = [], [], 0
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(jobs) as ex:
        compiled = dict(zip(bodies, ex.map(lambda b: compile_events(b[2], tmp), bodies)))
    for fn, member, src in bodies:
        c_events, err = compiled[(fn, member, src)]
        if c_events is None:
            errors.append({"function": fn, "source": str(src), "error": err})
            continue
        if (member, fn) not in retail:
            errors.append({"function": fn, "source": str(src), "error": f"no retail body in {member}"})
            continue
        checked += 1
        hits += check(fn, member, src, c_events, closure(retail, member, fn, local.get(member, set())), maps,
                      board, direct)
    return {"archive": str(archive), "checked": checked, "hits": hits, "errors": errors, "unselected": unselected()}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("functions", nargs="*", help="limit to these ledger bodies")
    ap.add_argument("--json", help="write the full report here")
    ap.add_argument("--direct", action="store_true", help="also report direct calls retail makes to a variant")
    ap.add_argument("--archive", default=str(ARCHIVE))
    args = ap.parse_args()
    bodies = flash_bodies()
    if args.functions:
        bodies = [b for b in bodies if b[0] in args.functions]
    report = audit(bodies, Path(args.archive), args.direct)
    if args.json:
        Path(args.json).write_text(json.dumps(report, indent=1) + "\n")
    for h in report["hits"]:
        slot = f"{h['table']}[{h['offset']}]" if h["table"] else "direct"
        print(f"{h['kind']:<14} {h['function']}  C {slot} -> {h['oracle']} (board {h['board']}); "
              f"retail {', '.join(h['retail'][:6]) or '-'}  [{h['source']}]")
    for e in report["errors"]:
        print(f"error          {e['function']}: {e['error']}", file=sys.stderr)
    for name in report["unselected"]:
        print(f"unselected     btdm_flash_helpers/{name}: integration.cmake builds the rate_helpers/ copy")
    open_hits = [h for h in report["hits"] if h["kind"] != "triaged"]
    print(f"{report['checked']} bodies checked, {len(open_hits)} hits ({len(report['hits']) - len(open_hits)} triaged), "
          f"{len(report['unselected'])} unselected, "
          f"{len(report['errors'])} errors")
    return 1 if any(h["kind"] != "triaged" for h in report["hits"]) or report["unselected"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
