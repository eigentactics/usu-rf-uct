#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.32", "unicorn==2.1.4"]
# ///
"""Differential RV32IMC verifier for libble_mesh.a and log_compressed/libble_mesh.a (Waves 60/61)."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path = [p for p in sys.path if Path(p or ".").resolve() != HERE]
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import os
import re
import shutil
from struct import pack
import subprocess
import tempfile

from elftools.elf.elffile import ELFFile
import unicorn as uc
from unicorn import riscv_const as rv

sys.path.append(str(HERE))
import wave60_callbacks as w60
import altfill
import domain_label
from ret_width import pair_return

# Bodies whose result is a0:a1 though neither the catalog nor the ledger's C says so.
# Empty: ret_width.pair_return() reads the type from catalog.py and the ledger's C.
PAIR_RETURN = set()


def _hx(v):
    """hex() of a result word, or of both words of an (a0, a1) pair."""
    return "(" + ", ".join(hex(x) for x in v) + ")" if isinstance(v, tuple) else hex(v)

tool = lambda name: f"riscv32-esp-elf-{name}"
CODE = 0x10000
STOP = 0x2fff0
CB_BASE = w60.CALLBACK_BASE
STACK = 0x800000
INITIAL_SP = STACK + 0x3000
ARENA = 0x400000
ARENA_BYTES = 0x4000
PRESERVED = (2, 3, 4, 8, 9, *range(18, 28))
ARCH_STD = Path.home() / "esp/esp-idf/components/bt/esp_ble_mesh/lib/lib/esp32c3/libble_mesh.a"
ARCH_LC = Path.home() / "esp/esp-idf/components/bt/esp_ble_mesh/lib/lib/esp32c3/log_compressed/libble_mesh.a"
LOG_SYMS = {
    "esp_log_write", "esp_log_writev", "esp_log", "ets_printf", "printf", "puts",
    "ble_mesh_lib_compressed_out", "ble_mesh_lib_compressed_buf_out", "bt_mesh_log_buffer_hex_internal",
    "bt_mesh_lib_log_debug", "bt_mesh_lib_log_error", "bt_mesh_lib_log_info", "bt_mesh_lib_log_warn", "bt_hex",
}
EXT_FUNC_BASE = CB_BASE + 0x8000
EXT_FUNC_COUNT = 186
EXTRA_CB_BASE = CB_BASE + 0x6000
BRANCH = re.compile(r"^\s*([0-9a-f]+):\s+[0-9a-f]+\s+b(?:eq|ne|lt|ge|gt|le)(?:u|z)?\s", re.M)
# C3_MESH_BRANCHES=1 makes the fixture policy used by the other verifiers
# binding: every retail conditional branch must be seen both ways.
ENFORCE_BRANCHES = __import__("os").environ.get("C3_MESH_BRANCHES") == "1"

# Varied-fill second pass (altfill.py; verifier-audit-01 class F). It reruns only
# cases the primary pass accepted, records no branch coverage, and can only add a
# failure. Opt-out only: body key -> written reason. Empty by design.
ALTFILL_EXEMPT = {}


def altfill_exempt(key):
    reason = ALTFILL_EXEMPT.get(key)
    if reason is not None and not (isinstance(reason, str) and len(reason.strip()) >= 20):
        raise ValueError(f"ALTFILL_EXEMPT[{key!r}] needs a written reason")
    return reason


def branch_verdict(key, rm, base_msg, domain=None):
    # A site whose missing outcome only beyond-domain cases reached (domain_label.py)
    # stays one-way in the receipt but does not make the fixture weak.
    one_sided = sorted(pc - rm.entry for pc, t in rm.edges.items()
                       if len(t) != 2 and not (domain is not None and domain.completes(pc, rm.edges)))
    msg = f"{base_msg} branches={len(rm.edges)} one_sided={len(one_sided)}"
    if one_sided and ENFORCE_BRANCHES:
        return key, "weak_fixture", msg + " at " + ",".join(hex(x) for x in one_sided[:12])
    return key, "accepted", msg


# C3_STRICT_LOGS=1: compare every mesh log call (see strict_log_view).
#
# Standard build: bt_mesh_lib_log_{error,warn,info,debug}(fmt, ...) (ext.c)
# take the printf format in a0; each call is compared as (level, format text,
# decoded values). bt_hex(buf, len) is emulated (hex text of the first 64
# bytes in one of four rotating buffers), so a %s of its result compares the
# buffer contents.
#
# Log-compressed build: the retail objects carry no format text. They call
# ble_mesh_lib_compressed_out(level, index, argc, size_type[argc], arg[argc])
# and, for each bt_hex argument, ble_mesh_lib_compressed_buf_out(level, index,
# buf_idx, buf, len) (ble_log_compress.py: __func__ and bt_hex tokens are
# removed from the argument list). The C sources are shared with the standard
# build and log through bt_mesh_lib_log_*, so the comparable record is
# (level, argument values without __func__, hex buffers). The log index has no
# counterpart in the C and is not compared.
#
# A buffer the emulator cannot read (bt_hex or compressed_buf_out of an
# unmapped pointer) is recorded as ("unmapped", address, length) on both
# sides, so the pointer and the length are compared.
#
# Which %s argument is a hex buffer follows ble_log_compress.py: only an
# argument that is itself a two-argument bt_hex(...) call (HEX_FUNCTIONS) is
# passed through compressed_buf_out; any other expression, e.g.
# `uuid ? bt_hex(uuid, 16) : "Not Present"` (rpr_srv.c.o +0x8c..+0xaa,
# size type 1), is a string argument. In the log_compressed build the
# candidate's %s arguments are classified by that rule from the C call site
# (CallSiteHex); the retail object's classification is its own
# compressed_out / compressed_buf_out calls. The standard build has no
# compression and both sides keep the runtime rule (a bt_hex result is a hex
# value wherever it is passed).
STRICT = os.environ.get("C3_STRICT_LOGS") == "1"
LOG_LEVELS = {"bt_mesh_lib_log_error": 1, "bt_mesh_lib_log_warn": 2,
              "bt_mesh_lib_log_info": 3, "bt_mesh_lib_log_debug": 4}
STRICT_LOG_CBS = {*LOG_LEVELS, "bt_hex", "ble_mesh_lib_compressed_out", "ble_mesh_lib_compressed_buf_out"}
HEX_SLOTS = CB_BASE + 0xe000  # 4 x 0x100 bytes of bt_hex output (mapped, unused by stubs)
LOG_SPEC = re.compile(r"%[-+ #0]*\d*(?:\.\d+)?(hh|h|ll|l|z|j|t)?([diouxXcspfgeEG%])")


def _norm_value(v):
    return "CODE" if isinstance(v, int) and 0x10000 <= v < 0x30000 else v


def func_names(member, arch_path):
    """__func__ strings and function names of a member (dropped from compressed records)."""
    data = subprocess.check_output(["ar", "p", str(ARCH_STD), member])
    import io
    elf = ELFFile(io.BytesIO(data))
    names = set()
    for sec in elf.iter_sections():
        if sec.name.startswith(".rodata.__func__"):
            names.add(sec.data().split(b"\0", 1)[0].decode(errors="replace"))
    st = elf.get_section_by_name(".symtab")
    names |= {sym.name.split(".")[0] for sym in st.iter_symbols() if sym["st_info"]["type"] == "STT_FUNC"}
    return names


def strict_log_view(machine, compressed, names):
    """The comparable log records of one run (see STRICT above)."""
    out = []
    for rec in machine.logs:
        if rec[0] == "log":
            _, level, fmt, values = rec
            # restore_mesh_logs.py --mark tags C formats with "\x02<id>\x02" to
            # find the call; the tag is not part of the text.
            fmt = re.sub(r"^\x02\d+\x02", "", fmt)
            if not compressed:
                out.append((level, fmt, tuple((c, v[0] if c == "hex" else v) for c, v in values)))
                continue
            vals, hexes = [], []
            for conv, v in values:
                if conv == "hex":
                    hexes.append(v[1])
                elif conv == "s" and v in names:
                    continue
                else:
                    vals.append(v)
            out.append((level, tuple(vals), tuple(hexes)))
        elif rec[0] == "clog":
            out.append((rec[1], tuple(rec[3]), tuple(rec[4])))
    return out


BT_HEX_CALL = re.compile(r"bt_hex\s*\(")


def _split_call_args(text, paren):
    """Top-level argument texts of the call whose '(' is text[paren], and the index of its ')'."""
    depth, i, start, args = 0, paren, paren + 1, []
    while i < len(text):
        ch = text[i]
        if ch in "\"'":
            i += 1
            while text[i] != ch:
                i += 2 if text[i] == "\\" else 1
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
            if depth == 0:
                args.append(text[start:i])
                return args, i
        elif ch == "," and depth == 1:
            args.append(text[start:i])
            start = i + 1
        i += 1
    raise ValueError("unbalanced call")


def direct_bt_hex(arg):
    """ble_log_compress.py's hex rule: the argument is itself a two-argument bt_hex() call."""
    arg = arg.strip()
    m = BT_HEX_CALL.match(arg)
    if not m:
        return False
    inner, end = _split_call_args(arg, m.end() - 1)
    return end == len(arg) - 1 and len(inner) == 2


LOG_CALL = re.compile(r"\bbt_mesh_lib_log_(?:error|warn|info|debug)\s*\(")
C_LITERAL = re.compile(r'^\s*((?:"(?:[^"\\]|\\.)*"\s*)+)$')
MARK = re.compile(r"^\x02\d+\x02")  # restore_mesh_logs.py --mark tag


def c_log_formats(text):
    """{format text: {(direct bt_hex flag per argument after the format), ...}} of a C source."""
    out = {}
    for m in LOG_CALL.finditer(text):
        try:
            args, _ = _split_call_args(text, m.end() - 1)
        except (ValueError, IndexError):
            continue
        lit = C_LITERAL.match(args[0])
        if not lit:
            continue  # a declaration, or a format the rule cannot key (none has a bt_hex argument)
        fmt = "".join(bytes(p, "utf-8").decode("unicode_escape")
                      for p in re.findall(r'"((?:[^"\\]|\\.)*)"', lit.group(1)))
        out.setdefault(MARK.sub("", fmt), set()).add(tuple(direct_bt_hex(a) for a in args[1:]))
    return out


class CallSiteHex:
    """The log_compressed hex rule for the candidate's log calls, keyed by format text.

    -Os merges log calls with the same argument shape into one call
    instruction (rpr_link_open.c's "InvNppiUidSet:%02x:%s" and "InvNppi:%d:%d"
    share one), so the return address does not identify the C call; the
    format string loaded into a0 does. Two C calls with the same format that
    the rule classifies differently at some argument cannot be told apart that
    way: the constructor raises ValueError (fail closed) instead of picking one."""

    def __init__(self, source):
        self.formats = c_log_formats(Path(source).read_text(errors="replace"))
        for fmt, shapes in self.formats.items():
            for arg in range(max(map(len, shapes), default=0)):
                if len({f[arg] for f in shapes if arg < len(f)}) > 1:
                    raise ValueError(f"log format {fmt!r}: argument {arg} is a bt_hex() buffer at one C call "
                                     "and not at another; the hex rule cannot be keyed by format text")

    def is_hex(self, fmt, arg):
        """True/False for argument `arg` of the call with this format, None if not one C call shape."""
        flags = {f[arg] for f in self.formats.get(MARK.sub("", fmt), ()) if arg < len(f)}
        return flags.pop() if len(flags) == 1 else None


def log_detail(rm, cm, compressed, names, cand_elf, source_name):
    """Receipt fields in the shape fix_logs_from_traces.py / log_context.py read."""
    def as_json(m):
        rows, levels = [], []
        for rec in m.logs:
            if rec[0] == "log":
                rows.append([rec[2], [v[0] if c == "hex" else v if isinstance(v, (str, int)) else str(v) for c, v in rec[3]]])
                levels.append(rec[1])
            elif rec[0] == "clog":
                rows.append([f"<compressed {rec[2]}>", [v if isinstance(v, (str, int)) else str(v) for v in rec[3]] + list(rec[4])])
                levels.append(rec[1])
        return rows, levels
    r_rows, r_lv = as_json(rm)
    c_rows, c_lv = as_json(cm)
    return {"retail_logs": r_rows, "candidate_logs": c_rows,
            "retail_log_levels": r_lv, "candidate_log_levels": c_lv,
            "retail_view": [list(map(str, x)) for x in strict_log_view(rm, compressed, names)],
            "candidate_view": [list(map(str, x)) for x in strict_log_view(cm, compressed, names)],
            "candidate_log_sites": [x.replace("candidate.c:", source_name + ":") for x in log_sites(cand_elf, cm.log_sites)]}


def log_sites(elf, return_addresses):
    """file:line of each candidate log call (strict mode compiles with -g)."""
    if not return_addresses:
        return []
    out = subprocess.run([tool("addr2line"), "-e", str(elf), *(hex(ra - 4) for ra in return_addresses)],
                         capture_output=True, text=True).stdout.splitlines()
    sites = []
    for line in out:
        location = line.split(" (", 1)[0]
        file, _, number = location.rpartition(":")
        sites.append(f"{Path(file).name}:{number}" if file else location)
    return sites


CC = [tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-Os", "-msmall-data-limit=0",
      "-ffreestanding", "-fno-common", "-ffunction-sections", "-fdata-sections", "-c"]


def local_c_names(member: str):
    """Retail local function -> C name for one member (firmware lfns map).

    The firmware build renames each replaced static helper to its C name
    (e.g. sar_cli.c.o `send_msg_with_none` -> `w60_sar_cli_send_msg_with_none`),
    so the C sources use those names for the body and for its callers."""
    return {lfn: cn for lfn, _, cn in w60.W60_LINK_META["lfns"].get(member, ())}


def undefined_symbols(obj: Path):
    with obj.open("rb") as f:
        st = ELFFile(f).get_section_by_name(".symtab")
        return {s.name for s in st.iter_symbols() if s.name and s["st_shndx"] == "SHN_UNDEF"}


def build_pair(directory: Path, fn: str, member: str, cand_path: Path, arch_path: Path):
    """Link retail and candidate images; return (status, message, candidate entry name)."""
    lfn_c = local_c_names(member)
    c_to_retail = {cn: lfn for lfn, cn in lfn_c.items()}
    cand_fn = lfn_c.get(fn, fn)
    shutil.copyfile(cand_path, directory / "candidate.c")
    # BLE_MESH_LOG_COMPRESSED: the log_compressed build, whose retail inlines differently (a
    # source unaware of it compiles identically: the macro is otherwise unused).
    lc = ["-DBLE_MESH_LOG_COMPRESSED=1"] if Path(arch_path).resolve() == ARCH_LC.resolve() else []
    r_cc = subprocess.run([*CC, *(["-g"] if STRICT else []), *lc, f"-I{Path(cand_path).resolve().parent}", "candidate.c", "-o", "candidate.o"],
                          cwd=directory, capture_output=True, text=True)
    if r_cc.returncode:
        return "compile_failure", r_cc.stderr.strip()[:300], cand_fn

    # The C __func__ arrays land in .rodata.__func__.N, the same names as
    # the retail sections the layout below places at fixed arena slots
    # (and refills from the retail image before each run), which would
    # replace the candidate's function name with retail bytes.
    with (directory / "candidate.o").open("rb") as cf:
        func_secs = [sec.name for sec in ELFFile(cf).iter_sections() if sec.name.startswith(".rodata.__func__")]
    if func_secs:
        subprocess.run([tool("objcopy"), *(a for n in func_secs for a in ("--rename-section", f"{n}=.rodata.cand{n[7:]}")),
                        str(directory / "candidate.o")], check=True)
    cand_undef = undefined_symbols(directory / "candidate.o")
    # Same-member retail bodies are stubbed only where the candidate calls them
    # (by retail or C name). A body the candidate does not call runs as retail
    # code, so the candidate must reproduce its externally visible effects
    # inline. This matters where the two builds fold code differently: the
    # standard build tail-calls `bt_mesh_directed_control_get` from several
    # getters (identical-code folding), the log-compressed build keeps
    # separate bodies that tail-call `send_msg_with_le16`.
    cand_refs = {c_to_retail.get(s, s) for s in cand_undef}

    retail_o = directory / "retail.o"
    image = bytearray(subprocess.check_output(["ar", "p", str(arch_path), member]))
    retail_o.write_bytes(image)
    MEM_FUNCS = {"memcpy", "memset", "memcmp", "memmove", "strlen", "strcpy", "strncmp"}
    selected = set(w60.CALLBACKS) - {fn} - MEM_FUNCS
    glob_args = ["--globalize-symbol", fn]
    with retail_o.open("rb") as rf:
        relf = ELFFile(rf)
        symtab = relf.get_section_by_name(".symtab")
        # Retail bodies the firmware keeps and the C calls directly (e.g.
        # send_opcodes_aggregator_status.constprop.0, globalized by the
        # archive builder) are stubbed in both images like the callbacks.
        extra = sorted({s.name for s in symtab.iter_symbols()
                        if s.name in cand_refs and s.name not in w60.ADDR_MAP and s.name != fn
                        and s.name not in MEM_FUNCS and s["st_info"]["type"] == "STT_FUNC"
                        and s["st_shndx"] != "SHN_UNDEF"})
        for i, s in enumerate(symtab.iter_symbols()):
            if (((s.name in selected and s.name in cand_refs) or s.name in extra)
                    and s["st_info"]["type"] == "STT_FUNC" and s["st_shndx"] != "SHN_UNDEF"):
                entry = s.entry.copy()
                entry["st_shndx"] = "SHN_UNDEF"
                entry["st_size"] = 0
                entry["st_value"] = 0
                start = symtab["sh_offset"] + i * symtab["sh_entsize"]
                image[start:start + symtab["sh_entsize"]] = relf.structs.Elf_Sym.build(entry)
                if s["st_info"]["bind"] == "STB_LOCAL":
                    glob_args.extend(["--globalize-symbol", s.name])
    retail_o.write_bytes(image)
    subprocess.run([tool("objcopy"), *glob_args, str(retail_o)], check=True)
    extra_asm = "".join(f'.globl "{n}"\n"{n}":\n    nop\n    ret\n' for n in extra)
    (directory / "stubs.S").write_text(w60.stub_asm(selected)
                                       + '.section .mesh_extra_callbacks, "ax", @progbits\n' + extra_asm)

    cc = CC
    subprocess.run([*cc, "stubs.S", "-o", "stubs.o"], cwd=directory, check=True)
    subprocess.run([*cc, str(HERE / "support.S"), "-o", "support.o"], cwd=directory, check=True)
    subprocess.run([*cc, str(HERE.parents[1] / "tools" / "leaf-campaign/support.S"), "-o", "support2.o"], cwd=directory, check=True)

    lines = [
        f".text {CODE:#x} : {{ *(.text .text.* .iram1 .iram1.*) }}",
        ".rodata : { *(.rodata .rodata.* .srodata .srodata.*) }",
        f".wave60_callbacks {CB_BASE:#x} : {{ KEEP(*(.wave60_callbacks)) }}",
        f".mesh_extra_callbacks {EXTRA_CB_BASE:#x} : {{ KEEP(*(.mesh_extra_callbacks)) }}",
    ]
    for sym, (secs, off, sz) in w60.LAYOUT.items():
        if sym == fn:
            continue
        owner = w60.SYM_OWNER.get(sym)
        if secs and (owner is None or owner == member):
            sec_glob = " ".join(f"*({s})" for s in secs)
            lines.append(f".w60_{sym.replace('.', '_')} {ARENA + off:#x} : {{ {sec_glob} }}")
        lines.append(f"PROVIDE({sym} = {ARENA + off:#x});")
    lines.append(".data 0x432000 : { *(.data .data.* .sdata .sdata.* .dram1 .dram1.*) }")
    lines.append(".bss : { *(.bss .bss.* .sbss .sbss.* COMMON) }")
    (directory / "link.ld").write_text("SECTIONS {\n" + "\n".join("  " + l for l in lines) + "\n}\n")

    ld_base = [tool("ld"), "-melf32lriscv", "--no-relax", "--gc-sections", "-T", "link.ld", "--allow-multiple-definition"]
    ld = [*ld_base, "--require-defined", fn, "-e", fn]
    r_rld = subprocess.run([*ld, "retail.o", "stubs.o", "support.o", "support2.o", "-o", "retail.elf"], cwd=directory, capture_output=True, text=True)
    if r_rld.returncode:
        return "retail_link_failure", r_rld.stderr.strip()[:300], cand_fn

    extra_defs = []
    with (directory / "retail.elf").open("rb") as ref:
        re_elf = ELFFile(ref)
        st = re_elf.get_section_by_name(".symtab")
        if st:
            for s in st.iter_symbols():
                if s.name and s["st_shndx"] != "SHN_UNDEF" and (s.name.startswith(".LANCHOR") or s.name.startswith(".LC")):
                    extra_defs.extend(["--defsym", f"{s.name}={s['st_value']:#x}"])
                # A data object the retail image defines itself (e.g. prb.c.o's weak
                # __meshlib_var_BLE_MESH_ADV_BEACON, which the firmware's strong ext.c
                # copy overrides) is the same storage for the candidate.
                if (s.name in cand_undef and s["st_info"]["type"] == "STT_OBJECT"
                        and s["st_info"]["bind"] in ("STB_GLOBAL", "STB_WEAK") and s["st_shndx"] != "SHN_UNDEF"):
                    extra_defs.extend(["--defsym", f"{s.name}={s['st_value']:#x}"])
            # Firmware anchor aliases (.LCn -> w60_<member>_LCn) point at the same retail bytes.
            for orig_s, c_s in w60.W60_LINK_META["anchors"].get(member, ()):
                hit = st.get_symbol_by_name(orig_s) if st else None
                if hit and c_s in cand_undef:
                    extra_defs.extend(["--defsym", f"{c_s}={hit[0]['st_value']:#x}"])
    # A call to another replaced helper of this member, by its C name, reaches the
    # same stub as the retail call to the local name.
    for lfn, cn in lfn_c.items():
        if cn != lfn and lfn != fn and lfn in selected and cn in cand_undef:
            extra_defs.extend(["--defsym", f"{cn}={w60.ADDR_MAP[lfn]:#x}"])
    ld = [*ld_base, "--require-defined", cand_fn, "-e", cand_fn]
    r_cld = subprocess.run([*ld, *extra_defs, "candidate.o", "stubs.o", "support.o", "support2.o", "-o", "candidate.elf"], cwd=directory, capture_output=True, text=True)
    if r_cld.returncode:
        undefs = set(re.findall(r"undefined reference to `([^']+)'", r_cld.stderr))
        if undefs:
            for u in sorted(undefs):
                if ".part." in u or ".isra." in u or u == "abort":
                    extra_defs.extend(["--defsym", f"{u}={w60.ADDR_MAP['bm_slot_fallback']:#x}"])
                else:
                    extra_defs.extend(["--defsym", f"{u}={ARENA + 0x1000:#x}"])
            r_cld = subprocess.run([*ld, *extra_defs, "candidate.o", "stubs.o", "support.o", "support2.o", "-o", "candidate.elf"], cwd=directory, capture_output=True, text=True)
    if r_cld.returncode:
        return "link_failure", r_cld.stderr.strip()[:300], cand_fn
    return "ok", "", cand_fn


class MeshMachine:
    def __init__(self, elf_path: Path, fn: str, altfill_mode=False):
        self.fn = fn
        self.altfill = altfill_mode
        self.call_deref = CALL_DEREF.get(fn, {})
        self.cpu = uc.Uc(uc.UC_ARCH_RISCV, uc.UC_MODE_RISCV32)
        self.cpu.mem_map(CODE, 0x20000, uc.UC_PROT_READ | uc.UC_PROT_EXEC)
        self.cpu.mem_map(CB_BASE, 0x10000, uc.UC_PROT_READ | uc.UC_PROT_EXEC)
        self.cpu.mem_map(STACK, 0x4000, uc.UC_PROT_READ | uc.UC_PROT_WRITE)
        self.cpu.mem_map(ARENA, 0x60000, uc.UC_PROT_READ | uc.UC_PROT_WRITE)
        self.band_calls = []
        self.init_secs = []
        with elf_path.open("rb") as f:
            elf = ELFFile(f)
            for sec in elf.iter_sections():
                if (sec["sh_flags"] & 2) and sec.data_size and sec["sh_type"] != "SHT_NOBITS":
                    addr = sec["sh_addr"]
                    if addr:
                        raw = sec.data()
                        self.cpu.mem_write(addr, raw)
                        if ARENA <= addr < 0x440000:
                            self.init_secs.append((addr, raw))
            symtab = elf.get_section_by_name(".symtab")
            syms = symtab.get_symbol_by_name(fn)
            if not syms:
                raise ValueError(f"missing {fn}")
            self.entry = syms[0]["st_value"]
            self.extra_cbs = {s["st_value"]: s.name for s in symtab.iter_symbols()
                              if s.name and EXTRA_CB_BASE <= s["st_value"] < EXTRA_CB_BASE + 0x1000
                              and s["st_info"]["type"] != "STT_SECTION"}
            self.size = syms[0]["st_size"]
        self.edges = {}
        self.pending = None
        self.logs = []
        self.log_sites = []
        self.hex_next = 0
        self.hex_lc = {}  # hex slot -> the buffer as compressed_buf_out would read it
        self.hex_src = {}  # hex slot -> ("unmapped", address, length) when bt_hex could not read
        self.hex_sites = None  # CallSiteHex: the candidate in the log_compressed build
        self.cpu.mem_write(EXT_FUNC_BASE, b"\x01\x00\x82\x80" * EXT_FUNC_COUNT)
        self.cpu.hook_add(uc.UC_HOOK_CODE, self._cb_hook, begin=CB_BASE, end=CB_BASE + len(w60.CALLBACKS) * w60.STUB_STRIDE)
        if self.extra_cbs:
            self.cpu.hook_add(uc.UC_HOOK_CODE, self._extra_hook, begin=EXTRA_CB_BASE, end=EXTRA_CB_BASE + 0x1000)
        self.cpu.hook_add(uc.UC_HOOK_CODE, self._ext_hook, begin=EXT_FUNC_BASE, end=EXT_FUNC_BASE + EXT_FUNC_COUNT * 4)

    def track_branches(self, elf_path: Path):
        """Record the outcomes of each conditional branch in the target body."""
        dump = subprocess.check_output([tool("objdump"), "-d", f"--disassemble={self.fn}", str(elf_path)], text=True)
        self.edges = {int(pc, 16): set() for pc in BRANCH.findall(dump)}
        if self.edges and self.size:
            self.cpu.hook_add(uc.UC_HOOK_CODE, self._branch_hook, begin=self.entry, end=self.entry + self.size - 1)

    def edge_receipt(self):
        return {hex(pc - self.entry): sorted(hex(t - self.entry) for t in targets)
                for pc, targets in sorted(self.edges.items())}

    def _branch_hook(self, cpu, address, size, user_data):
        if self.pending is not None:
            self.edges[self.pending].add(address)
        self.pending = address if address in self.edges else None

    def _extra_hook(self, cpu, address, size, user_data):
        name = self.extra_cbs.get(address)
        if name is not None:
            w60.observe(self, name, ARENA, cpu, rv)

    def _cb_hook(self, cpu, address, size, user_data):
        cb = w60.BY_ADDR.get(address)
        if cb is not None:
            if STRICT and cb in STRICT_LOG_CBS:
                self._strict_log(cb, cpu)
                return
            w60.observe(self, cb, ARENA, cpu, rv)

    def c_string(self, address, limit=256):
        try:
            data = bytes(self.cpu.mem_read(address, limit))
        except uc.UcError:
            return f"<unmapped {address:#x}>"
        return data.split(b"\0", 1)[0].decode(errors="replace")

    def _buffer(self, address, n, length):
        """Hex text of n bytes, or ("unmapped", address, length) if they cannot be read."""
        try:
            return bytes(self.cpu.mem_read(address, n)).hex()
        except uc.UcError:
            return ("unmapped", address, length)

    def _str_arg(self, ptr):
        """A string argument: the text, or a bt_hex result's unmapped record."""
        return self.hex_src.get(ptr) or self.c_string(ptr)

    def _strict_log(self, cb, cpu):
        regs = [cpu.reg_read(rv.UC_RISCV_REG_A0 + i) for i in range(8)]
        sp = cpu.reg_read(rv.UC_RISCV_REG_SP)
        slot = 0

        def word():
            nonlocal slot
            v = regs[slot] if slot < 8 else int.from_bytes(cpu.mem_read(sp + 4 * (slot - 8), 4), "little")
            slot += 1
            return v

        self.band_calls.append((cb,))  # filtered out of the call comparison like before
        if cb == "bt_hex":
            n = min(regs[1], 64)
            text = self._buffer(regs[0], n, regs[1])
            addr = HEX_SLOTS + (self.hex_next & 3) * 0x100
            self.hex_next += 1
            if isinstance(text, tuple):
                self.hex_src[addr] = text
                text = f"<unmapped {regs[0]:#x}>"
            else:
                self.hex_src.pop(addr, None)
            cpu.mem_write(addr, text.encode()[:0xff] + b"\0")
            # compressed_buf_out takes a uint8_t length (retail: lbu): the
            # log_compressed comparison reads the buffer as it would.
            self.hex_lc[addr] = self._buffer(regs[0], min(regs[1] & 0xff, 64), regs[1] & 0xff)
            cpu.reg_write(rv.UC_RISCV_REG_A0, addr)
            return
        if cb in LOG_LEVELS:
            slot = 1
            fmt = self.c_string(regs[0], 512)
            values = []
            arg = -1
            for m in LOG_SPEC.finditer(fmt):
                length, conv = m.group(1) or "", m.group(2)
                if conv == "%":
                    continue
                arg += 1
                if length == "ll" or conv in "fgeEG":
                    slot += slot & 1
                    lo, hi = word(), word()
                    values.append((conv, lo | hi << 32))
                elif conv == "s":
                    ptr = word()
                    in_slot = HEX_SLOTS <= ptr < HEX_SLOTS + 0x400
                    if self.hex_sites is not None and in_slot:
                        in_slot = self.hex_sites.is_hex(fmt, arg)
                        if in_slot is None:
                            # no single C call shape for this format: never compares equal
                            values.append(("s", ("unclassified C log format", fmt)))
                            continue
                    if in_slot:
                        values.append(("hex", (self._str_arg(ptr), self.hex_lc.get(ptr, ""))))
                    else:
                        values.append(("s", self._str_arg(ptr)))
                else:
                    values.append((conv, _norm_value(word())))
            self.logs.append(("log", LOG_LEVELS[cb], fmt, values))
        elif cb == "ble_mesh_lib_compressed_out":
            level, index, argc = regs[0] & 0xff, regs[1], regs[2]
            slot = 3
            sizes = [word() for _ in range(min(argc, 16))]
            values = []
            for size in sizes:
                if size in (2, 4, 6):  # U64 kinds
                    slot += slot & 1
                    lo, hi = word(), word()
                    values.append(lo | hi << 32)
                elif size == 1:
                    values.append(self._str_arg(word()))
                else:
                    values.append(_norm_value(word()))
            self.logs.append(("clog", level, index, values, []))
        elif cb == "ble_mesh_lib_compressed_buf_out":
            level, index, buf, n = regs[0] & 0xff, regs[1], regs[3], regs[4] & 0xff
            text = self._buffer(buf, min(n, 64), n)
            last = self.logs[-1] if self.logs else None
            if last is not None and last[0] == "clog" and last[2] == index:
                last[4].append(text)
            else:
                self.logs.append(("clog", level, index, [], [text]))
        self.log_sites.append(cpu.reg_read(rv.UC_RISCV_REG_RA))
        cpu.reg_write(rv.UC_RISCV_REG_A0, 0)

    def _ext_hook(self, cpu, address, size, user_data):
        if (address - EXT_FUNC_BASE) % 4 == 0:
            slot = (address - EXT_FUNC_BASE) // 4
            spec = self.ext_args.get(slot)
            if spec:
                # n, or [n, p, l]: also the l-register count of bytes at register p
                n, deref = (spec, None) if isinstance(spec, int) else (spec[0], spec[1:3])
                regs = [cpu.reg_read(rv.UC_RISCV_REG_A0 + i) for i in range(n)]
                extra = []
                if deref:
                    try:
                        extra = [bytes(cpu.mem_read(regs[deref[0]], min(regs[deref[1]], 256))).hex()]
                    except uc.UcError:
                        extra = [f"<unmapped {regs[deref[0]]:#x}>"]
                self.band_calls.append(("mesh_ext_func", slot, *map(w60.norm_arg, regs), *extra))
            else:
                self.band_calls.append(("mesh_ext_func", slot))
            for reg, raw in self.ext_writes.get(slot, ()):
                # an output argument the callee fills (e.g. the adv type slot 71 returns)
                cpu.mem_write(cpu.reg_read(rv.UC_RISCV_REG_A0 + reg), bytes.fromhex(raw))
            if self.ext_ret and slot in self.ext_ret:
                v = self.ext_ret[slot]
                if isinstance(v, dict):
                    # {"by": r, "values": [...]}: a pure getter indexed by a<r>
                    # (e.g. the friend's LPN subscription list entry i).
                    i = cpu.reg_read(rv.UC_RISCV_REG_A0 + v["by"])
                    v = v["values"][min(i, len(v["values"]) - 1)]
                elif isinstance(v, (list, tuple)):
                    idx = self._ext_idx.get(slot, 0)
                    self._ext_idx[slot] = idx + 1
                    v = v[idx] if idx < len(v) else v[-1]
                cpu.reg_write(rv.UC_RISCV_REG_A0, v & 0xffffffff)
                return
            ret_v = int.from_bytes(cpu.mem_read(w60.RET_SLOT, 4), "little")
            cpu.reg_write(rv.UC_RISCV_REG_A0, ret_v)

    def run(self, args, mem_init: bytes, zero_41: bool = False, ret_seq=None, env_patches=None, ext_ret=None,
            buf_model=False, ext_args=None, call_args=None, ext_writes=None, call_writes=None):
        # buf_model: the case's "buf_model" flag (wave60_callbacks.BUF_MODEL).
        # ext_args: the case's {slot: n or [n, p, l]}: calls through those ext
        # function table slots also record their first n argument registers
        # (and the a<l> bytes that a<p> points to).
        # call_args: the case's {callback: n}: those callbacks record their
        # first n argument registers (instead of the default one or two).
        self.buf_model = buf_model
        self.call_args = call_args or {}
        # ext_writes / call_writes: the case's {slot or callback: [[reg, hex], ...]}:
        # on each call, write those bytes where argument register a<reg> points
        # (outputs the stubbed callee would fill).
        self.ext_writes = ext_writes or {}
        self.call_writes = call_writes or {}
        self.ext_args = ext_args or {}
        self.band_calls.clear()
        self.logs.clear()
        self.log_sites.clear()
        self.hex_next = 0
        self.hex_lc.clear()
        self.hex_src.clear()
        self.pending = None
        before = self.before = {pc: set(t) for pc, t in self.edges.items()}
        self.ret_seq = list(ret_seq) if ret_seq else None
        self.ext_ret = ext_ret
        self._ext_idx = {}
        self.cpu.mem_write(STACK, b"\x00" * 0x4000)
        self.cpu.mem_write(ARENA, mem_init)
        self.cpu.mem_write(0x410000, (b"\x00" * 0x20000) if zero_41 else (w60.ENV_BUF.to_bytes(4, "little") * (0x20000 // 4)))
        ext_tbl = b"".join((EXT_FUNC_BASE + i * 4).to_bytes(4, "little") for i in range(EXT_FUNC_COUNT))
        self.cpu.mem_write(ARENA + 65792, ext_tbl)
        self.cpu.mem_write(0x430000, b"\x00" * 0x20000)
        self.cpu.mem_write(w60.ENV_BUF, (w60.ENV_BUF + 0x400).to_bytes(4, "little") * 0x100)
        self.cpu.mem_write(w60.ENV_BUF + 0x400, (w60.ENV_BUF + 0x800).to_bytes(4, "little") * 0x100)
        self.cpu.mem_write(w60.ENV_BUF + 0x800, (b"\x00" * 0x1000) if zero_41 else bytes([0, 1, 0, 0] * 0x400))
        for addr, raw in self.init_secs:
            self.cpu.mem_write(addr, raw)
        if env_patches:
            for addr, raw in env_patches.items():
                self.cpu.mem_write(addr, raw)
        for reg in range(1, 32):
            self.cpu.reg_write(rv.UC_RISCV_REG_X0 + reg, 0)
        self.cpu.reg_write(rv.UC_RISCV_REG_RA, STOP)
        self.cpu.reg_write(rv.UC_RISCV_REG_SP, INITIAL_SP)
        for i, v in enumerate(args[:8]):
            self.cpu.reg_write(rv.UC_RISCV_REG_A0 + i, v & 0xffffffff)
        for r in PRESERVED:
            if r != 2:
                self.cpu.reg_write(rv.UC_RISCV_REG_X0 + r, 0x55aa0000 + r)
        if self.altfill:
            altfill.arm(self.cpu)
        try:
            self.cpu.emu_start(self.entry, STOP, count=2000000)
        except Exception:
            self.edges = before  # a faulting case is not compared, so its edges do not count
            raise
        if self.cpu.reg_read(rv.UC_RISCV_REG_PC) != STOP:
            self.edges = before
            # The instruction budget ran out inside the body; the state is
            # mid-function and not a result.
            raise RuntimeError("did not return within the instruction budget")
        ret = self.cpu.reg_read(rv.UC_RISCV_REG_A0)
        ret_str = None
        if 0x10000 <= ret < 0x30000:
            raw = bytes(self.cpu.mem_read(ret, 64))
            ret_str = raw.split(b"\x00", 1)[0]
        if pair_return(self.fn, PAIR_RETURN):
            # A two-register result (uint64_t, ...): a1 is the high word.
            ret = (ret, self.cpu.reg_read(rv.UC_RISCV_REG_A1))
        pres = tuple(self.cpu.reg_read(rv.UC_RISCV_REG_X0 + r) for r in PRESERVED)
        arena_out = bytes(self.cpu.mem_read(ARENA, ARENA_BYTES))
        self.env_out = bytes(self.cpu.mem_read(w60.ENV_BUF, 0x1000))
        self.hi_out = bytes(self.cpu.mem_read(0x430000, 0x20000))
        return ret, pres, arena_out, list(self.band_calls), ret_str


# Opt-in call-time dereference: {body: {stubbed callee: (n, ((p, len), ...))}}.
# While BODY runs (retail and candidate alike), each call of CALLEE records its
# first n argument registers (the case's call_args count instead, when the case
# sets one for CALLEE), then the len bytes argument register a<p> points to, as
# hex (None for a NULL pointer). This is for a struct the body builds on its
# stack and hands over by pointer: the pointer itself is recorded only as "SP",
# so a wrong field would pass. The bytes are read at call time, which is what
# the callee receives. Each len is the extent the callee's retail code reads
# (evidence/blemesh-deref-01/README.md has the offsets). Bodies not
# listed record exactly what they did before. Both libble_mesh builds use it.
CALL_DEREF = {
    # df.c.o. add_discovery_table_entry(param) reads param[0..23] (struct
    # disc_table_param, +0xbe..+0x192); add_forwarding_table_entry(disc,
    # orig_uar, dst_uar, fixed) reads the two optional 3-byte UARs
    # (bt_mesh_uar_valid, +0x52/+0x60, +0x382/+0x668) and fixed[0..3]
    # (+0x32..+0x1f8); send_dep_node_update(sub, info) reads info[0..6]
    # (+0x16..+0x5a: add, orig, then the UAR at +4). n is the count the
    # ctl_recv cases already set.
    "bt_mesh_directed_forwarding_ctl_recv": {
        "add_discovery_table_entry": (1, ((0, 24),)),
        "add_forwarding_table_entry": (4, ((1, 3), (2, 3), (3, 4))),
        "send_dep_node_update": (2, ((1, 7),)),
    },
    # df_srv.c.o: find_path_entry(sub, filter) reads filter[0..8]: bytes 0, 1,
    # 4 and halfwords 2, 6 itself (+0xa..+0xee), and byte 8 through
    # path_dst_match(entry, filter) (+0x1c). Byte 5 is never read; the C
    # callers zero it and retail agrees in every case.
    **{body: {"find_path_entry": (2, ((1, 9),))}
       for body in ("forwarding_table_add", "forwarding_table_deps_add",
                    "forwarding_table_deps_del", "forwarding_table_deps_get")},
    # Client status sinks (model, ctx, status, len) that hand the parsed status
    # on the stack: brc/prb/sar_client_recv wrap status[0..len-1] in a buffer
    # (bt_mesh_ext_buf_simple_init_with_data) and pass it and len to the
    # application callback. len is the constant each retail body passes in a3.
    **{body: {sink: (4, ((2, ln),))} for body, sink, ln in (
        ("bridged_subnets_list", "brc_client_recv", 8),
        ("bridging_table_list", "brc_client_recv", 16),
        ("bridging_table_size_status", "brc_client_recv", 2),
        ("bridging_table_status", "brc_client_recv", 10),
        ("private_beacon_status", "prb_client_recv", 2),
        ("private_gatt_proxy_status", "prb_client_recv", 1),
        ("private_node_identity_status", "prb_client_recv", 6),
        ("sar_receiver_status", "sar_client_recv", 3),
        ("sar_transmitter_status", "sar_client_recv", 4))},
}

TARGET_CASES = {
    # Fixtures for bodies that fault on every generic case. Each case is
    # (args, arena patches {offset: bytes}, callback return sequence). The
    # environment buffer (ENV_BUF..+0x1000, where calloc'd storage lands) is
    # compared as well as the arena.
    #
    # cbp.c.o: records_list (arena 9100) -> list at 0x3000 {flags, base_uri}.
    # Two callocs (record, then data of `length` bytes), memcpy(data, uri,
    # length), then flags |= 1 and the 8-bit count at bit 19 increments.
    "bt_mesh_node_load_base_uri_into_records_list": [
        ((ARENA + 0x2800, 7), {9100: pack("<I", ARENA + 0x3000), 0x3000: pack("<II", 0x00080000, 0),
                               0x3100: b"\x55" * 12},
         [ARENA + 0x3100, ARENA + 0x3200]),
        # count 0xff wraps to 0 without carrying into bit 27; bits outside
        # 19..26 survive.
        ((ARENA + 0x2800, 16), {9100: pack("<I", ARENA + 0x3000), 0x3000: pack("<II", 0xf7fffff2, 0),
                                0x3100: b"\xaa" * 12},
         [ARENA + 0x3100, w60.ENV_BUF + 0x200]),
        ((ARENA + 0x2800, 3), {9100: pack("<I", ARENA + 0x3000), 0x3000: pack("<II", 0x07f80000, 0)},
         [ARENA + 0x3100, ARENA + 0x3200]),
        ((ARENA + 0x2800, 0), {9100: pack("<I", ARENA + 0x3000), 0x3000: pack("<II", 0x1a345678, 0)},
         [ARENA + 0x3100, ARENA + 0x3200]),
        # first calloc fails: assert at line 196
        ((ARENA + 0x2800, 4), {9100: pack("<I", ARENA + 0x3000), 0x3000: pack("<II", 0, 0)}, [0]),
        # first calloc returns the list itself, so record->data overwrites
        # list->base_uri; a failed data calloc then trips the line-199 assert
        ((ARENA + 0x2800, 4), {9100: pack("<I", ARENA + 0x3000), 0x3000: pack("<II", 0, 0)},
         [ARENA + 0x3000, 0]),
    ],
    # proxy_solic.c.o: (sub, enc_key, privacy_key, pdu, len, rx, buf).
    # buf at 0x3000 = {data = 0x3100, ...}; pdu at 0x2800. Callback order:
    # sub_get_net_idx, buf_simple_reset, buf_simple_add (-> copy target),
    # net_obfuscate, get_be16, net_rx_set_addr, net_rx_get_addr, net_decrypt.
    "solic_net_decrypt": [
        ((ARENA + 0x2c00, ARENA + 0x2d00, ARENA + 0x2e00, ARENA + 0x2800, 9, ARENA + 0x2f00, ARENA + 0x3000),
         {0x3000: pack("<IHH", ARENA + 0x3100, 0, 32)}, [5, 0, ARENA + 0x3100, 1]),
        ((ARENA + 0x2c00, ARENA + 0x2d00, ARENA + 0x2e00, ARENA + 0x2800, 9, ARENA + 0x2f00, ARENA + 0x3000),
         {0x3000: pack("<IHH", ARENA + 0x3100, 0, 32)}, [5, 0, ARENA + 0x3100, 0, 0x1234, 0, 0]),
        ((ARENA + 0x2c00, ARENA + 0x2d00, ARENA + 0x2e00, ARENA + 0x2800, 9, ARENA + 0x2f00, ARENA + 0x3000),
         {0x3000: pack("<IHH", ARENA + 0x3100, 0, 32)}, [5, 0, ARENA + 0x3100, 0, 0x1234, 0, 0x18001]),
        ((ARENA + 0x2c00, ARENA + 0x2d00, ARENA + 0x2e00, ARENA + 0x2800, 9, ARENA + 0x2f00, ARENA + 0x3000),
         {0x3000: pack("<IHH", ARENA + 0x3100, 0, 32)}, [5, 0, ARENA + 0x3100, 0, 0x1234, 0, 0x7fff, 0x33]),
        ((ARENA + 0x2c00, ARENA + 0x2d00, ARENA + 0x2e00, ARENA + 0x2800, 3, ARENA + 0x2f00, ARENA + 0x3000),
         {0x3000: pack("<IHH", ARENA + 0x3100, 0, 32)}, [7, 0, ARENA + 0x3180, 0, 0x0001, 0, 0x10001, 0]),
        ((ARENA + 0x2c00, ARENA + 0x2d00, ARENA + 0x2e00, ARENA + 0x2880, 9, ARENA + 0x2f00, ARENA + 0x3000),
         {0x3000: pack("<IHH", ARENA + 0x3100, 0, 32)}, [5, 0, ARENA + 0x3100, 0, 0x8000, 0, 0x8000]),
    ],
}


def _empty_body_control(elf_path: Path, fn: str, rm: MeshMachine, compared, is_void: bool):
    """First compared case that distinguishes retail from an empty body (`c.ret`), or None."""
    if not compared:
        return None
    mutant = MeshMachine(elf_path, fn)
    mutant.init_secs = rm.init_secs
    mutant.cpu.mem_write(mutant.entry, b"\x82\x80")
    mutant.cpu.ctl_remove_cache(mutant.entry, mutant.entry + max(mutant.size, 4))
    for idx, args, mem_b, z41, seq, rr, r_env, r_hi, env_p in compared:
        try:
            mr = mutant.run(args, mem_b, z41, seq, env_patches=env_p)
        except Exception:
            return idx
        rc = [c for c in rr[3] if c[0] not in LOG_SYMS]
        mc = [c for c in mr[3] if c[0] not in LOG_SYMS]
        if rc != mc:
            return idx
        if not is_void and rr[0] != mr[0]:
            if not (rr[4] is not None and mr[4] is not None and rr[4] == mr[4]):
                return idx
        if rr[2] != mr[2] or r_hi != mutant.hi_out:
            return idx
        if r_env is not None and r_env != mutant.env_out:
            return idx
    return None


def _altfill_mesh_case(label, rm, cm, run_args, run_kwargs, is_void, record, logcmp,
                       compare_env):
    """Run one additive varied-fill comparison. None passes/skips; a string is failure."""
    try:
        rr = rm.run(*run_args, **run_kwargs)
    except altfill.Unchanged:
        record["unchanged"] += 1
        return None
    except altfill.Skip as exc:
        record["skipped"].append([label, str(exc)[:200]])
        return None
    except Exception as exc:
        record["skipped"].append([label, f"retail: {str(exc)[:200]}"])
        return None
    if len(rr[3]) > 2000 or any(c[0] == "__assert_func" for c in rr[3]):
        record["skipped"].append([label, "retail: excessive calls or assertion under varied fill"])
        return None
    r_env, r_hi = rm.env_out if compare_env else None, rm.hi_out
    try:
        cr = cm.run(*run_args, **run_kwargs)
    except altfill.Unchanged:
        return "varied fill changed retail memory but not candidate memory"
    except Exception as exc:
        return f"candidate faulted under varied fill ({exc})"
    rc = [c for c in rr[3] if c[0] not in LOG_SYMS]
    cc = [c for c in cr[3] if c[0] not in LOG_SYMS]
    if rc != cc:
        return f"calls R={rc[:3]} vs C={cc[:3]}"
    if not is_void and rr[0] != cr[0] and not (
            rr[4] is not None and cr[4] is not None and rr[4] == cr[4]):
        return f"ret R={_hx(rr[0])} vs C={_hx(cr[0])}"
    if rr[1] != cr[1]:
        return "preserved registers differ"
    if rr[2] != cr[2] or r_hi != cm.hi_out or (r_env is not None and r_env != cm.env_out):
        return "memory/data/environment differ"
    bad = logcmp(f"altfill {label}", rm, cm) if logcmp is not None else None
    if bad:
        return f"strict logs differ: {bad}"
    record["cases"] += 1
    return None


def run_target_cases(key, rm, cm, cases, is_void, logcmp=None, elf_path=None, fn=None,
                     evidence=None, alt_pair=None, alt_record=None):
    ok = 0
    compared = []
    for idx, (args, patches, seq) in enumerate(cases):
        mem = bytearray(bytes(((j * 7 + idx) & 0xff) for j in range(0x2800)) + bytes(ARENA_BYTES - 0x2800))
        mem[0x2800:0x2a00] = bytes(((j * 13 + 3) & 0xff) for j in range(0x200))
        for off, raw in patches.items():
            mem[off:off + len(raw)] = raw
        mem_b = bytes(mem)
        try:
            rr = rm.run(args, mem_b, False, seq)
        except Exception as e:
            return key, "infrastructure_failure", f"target case {idx}: retail faulted ({e})"
        r_env, r_hi = rm.env_out, rm.hi_out
        try:
            cr = cm.run(args, mem_b, False, seq)
        except Exception as e:
            return key, "behavior_failure", f"target case {idx}: cand faulted ({e})"
        rc = [c for c in rr[3] if c[0] not in LOG_SYMS]
        cc = [c for c in cr[3] if c[0] not in LOG_SYMS]
        if rc != cc:
            return key, "behavior_failure", f"target case {idx}: calls R={rc[:4]} vs C={cc[:4]}"
        asserted = any(c[0] == "__assert_func" for c in rr[3])
        # __assert_func does not return; the stub ends the run there, so the
        # return register and callee-saved registers carry no result.
        if not asserted and not is_void and rr[0] != cr[0]:
            return key, "behavior_failure", f"target case {idx}: ret R={_hx(rr[0])} vs C={_hx(cr[0])}"
        if not asserted and rr[1] != cr[1]:
            return key, "behavior_failure", f"target case {idx}: preserved registers differ"
        if rr[2] != cr[2] or r_env != cm.env_out or r_hi != cm.hi_out:
            return key, "behavior_failure", f"target case {idx}: memory diff"
        if logcmp is not None:
            bad = logcmp(f"target case {idx}")
            if bad:
                return key, "behavior_failure", bad
        if alt_pair is not None:
            bad = _altfill_mesh_case(f"target case {idx}", *alt_pair,
                                     (args, mem_b, False, seq), {}, is_void,
                                     alt_record, logcmp, True)
            if bad:
                if evidence is not None:
                    evidence["altfill_failure"] = True
                return key, "behavior_failure", f"altfill target case {idx}: {bad}"
        compared.append((idx, args, mem_b, False, seq, rr, r_env, r_hi, None))
        ok += 1
    if evidence is not None:
        evidence["cases"] = ok
        evidence["conditional_branch_edges"] = rm.edge_receipt()
        if elf_path is not None and fn is not None:
            evidence["negative_control_case"] = _empty_body_control(elf_path, fn, rm, compared, is_void)
    return branch_verdict(key, rm, f"target_cases={ok}")


def verify_one(key: str, fn: str, member: str, cand_path: Path, arch_path: Path, norm_log: bool = False, evidence=None):
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        st, msg, cand_fn = build_pair(d, fn, member, cand_path, arch_path)
        if st != "ok":
            return key, st, msg
        try:
            rm = MeshMachine(d / "retail.elf", fn)
            rm.track_branches(d / "retail.elf")
            cm = MeshMachine(d / "candidate.elf", cand_fn)
            cm.init_secs = list(rm.init_secs) + list(cm.init_secs)
            alt_pair = None
            reason = altfill_exempt(key)
            if reason is None:
                rm_alt = MeshMachine(d / "retail.elf", fn, altfill_mode=True)
                cm_alt = MeshMachine(d / "candidate.elf", cand_fn, altfill_mode=True)
                cm_alt.init_secs = list(rm_alt.init_secs) + list(cm_alt.init_secs)
                alt_pair = (rm_alt, cm_alt)
        except Exception as e:
            return key, "infrastructure_failure", str(e)
        alt_record = ({"cases": 0, "unchanged": 0, "skipped": []}
                      if alt_pair is not None else {"exempt": reason})
        if evidence is not None:
            evidence["altfill"] = alt_record
        cand_text = cand_path.read_text(errors="ignore")
        names = func_names(member, arch_path) | {cand_fn, fn} if STRICT else set()
        if STRICT and norm_log:
            try:
                sites = CallSiteHex(d / "candidate.c")
                cm.hex_sites = sites
                if alt_pair is not None:
                    alt_pair[1].hex_sites = sites
            except ValueError as e:
                return key, "infrastructure_failure", f"strict log hex rule: {e}"

        def logcmp(label, rside=rm, cside=cm):
            if not STRICT:
                return None
            if strict_log_view(rside, norm_log, names) == strict_log_view(cside, norm_log, names):
                return None
            detail = log_detail(rside, cside, norm_log, names, d / "candidate.elf", cand_path.name)
            detail["message"] = f"{label}: log calls differ ({'compressed' if norm_log else 'standard'} build)"
            return detail
        is_void = bool(re.search(rf"(?m)^\s*(?:static\s+)?void\s+{re.escape(cand_fn)}\s*\(", cand_text))
        if fn in TARGET_CASES:
            return run_target_cases(key, rm, cm, TARGET_CASES[fn], is_void, logcmp,
                                    elf_path=d / "retail.elf", fn=fn, evidence=evidence,
                                    alt_pair=alt_pair, alt_record=alt_record)
        bufs = [ARENA + 0x2800 + i * 0x180 for i in range(6)]
        cases = [
            ((bufs[0], bufs[1], bufs[2], bufs[3], bufs[4], bufs[5]), 0, False, False, False),
            ((bufs[0], bufs[1], bufs[2], bufs[3], bufs[4], bufs[5]), 1, False, True, False),
            ((bufs[0], bufs[1], bufs[2], bufs[3], bufs[4], bufs[5]), 0, True, False, False),
            ((bufs[0], bufs[1], bufs[2], bufs[3], bufs[4], bufs[5]), w60.ENV_BUF + 0x800, False, False, True),
            ((bufs[0], bufs[1], bufs[2], bufs[3], bufs[4], bufs[5]), w60.ENV_BUF + 0x800, True, False, True),
            ((bufs[0], bufs[1], 1, 0, bufs[4], bufs[5]), 1, False, False, False),
            ((0, bufs[1], bufs[2], 2, bufs[4], bufs[5]), 0, False, False, False),
            ((0, 0, 0, 0, 0, 0), 0, True, False, False),
            ((bufs[0], bufs[1], 0, 0, 0, 0), 0, True, True, False),
            ((1, 1, 1, 1, 1, 1), 1, False, False, False),
        ]
        # Callback return sequences: one return value for every callback
        # cannot reach a path that needs, say, a non-NULL lookup followed by a
        # zero status. These cases vary the values call by call (both images
        # see the same sequence, and any divergence in call order fails).
        P = w60.ENV_BUF + 0x800
        seqs = [
            [P, 0] * 32,
            [0, P] * 32,
            [P, P, 0] * 22,
            [P, 0, 0] * 22,
            [P, 1, 0, 2] * 16,
            [1, P, P, 0] * 16,
        ]
        for s in seqs:
            cases.append(((bufs[0], bufs[1], bufs[2], bufs[3], bufs[4], bufs[5]), 0, False, False, False, s))
            cases.append(((bufs[0], 1, 2, bufs[3], 3, bufs[5]), 0, False, True, False, s))
        ok_cases = 0
        compared = []
        base_mems = {}
        run_queue = []
        beyond = {}  # run_queue label -> beyond-domain reason (searched cases' "beyond_domain")
        domain = domain_label.Accounting()
        # Only a case that sets "buf_model", "ext_args", "call_args", "ext_writes" or
        # "call_writes" passes them, so every other
        # case's run() call is the same as before.
        for idx, case in enumerate(cases):
            args, ret_v, z41, ptr_bufs, ptr_globals = case[:5]
            seq = case[5] if len(case) > 5 else None
            mem = bytearray((pack("<I", (w60.ENV_BUF + 0x800) if z41 else (w60.ENV_BUF + 0x400)) * (ARENA_BYTES // 4)) if ptr_globals else ARENA_BYTES)
            mem[0x980:0x984] = pack("<I", (w60.ENV_BUF + 0x800 + (idx & 3) * 0x100) if (idx & 1) else ret_v)
            for b in bufs:
                off = b - ARENA
                if ptr_globals:
                    mem[off:off+0x160] = b"\x00" * 0x160
                else:
                    mem[off:off+0x160] = (pack("<I", w60.ENV_BUF) * (0x160 // 4)) if ptr_bufs else bytes(((j + idx) & 3) for j in range(0x160))
            mem_b = bytes(mem)
            base_mems[idx] = mem_b
            run_queue.append((idx, f"case {idx}", args, mem_b, z41, seq, None, None, {}))
        searched_path = Path(__file__).resolve().parent / "ble_mesh_cases" / f"{fn}.json"
        if searched_path.exists():
            try:
                sdata = json.loads(searched_path.read_text())
                # Generic cases this body's case file labels beyond its domain
                # (domain_label.py): {"generic_beyond_domain": {"<case index>": "<reason>"}}.
                # They run and compare as before; only their branch accounting changes.
                for gi, reason in sdata.get("generic_beyond_domain", {}).items():
                    if int(gi) not in base_mems or not reason:
                        raise ValueError(f"generic_beyond_domain {gi!r}: no such generic case or no reason")
                    beyond[int(gi)] = reason
                for si, sc in enumerate(sdata.get("cases", [])):
                    bi = sc.get("base", 0)
                    if bi not in base_mems:
                        continue
                    if sc.get("member", member) != member:
                        # A case for one member's copy of a file-local name
                        # (timeout_handler is in every *_cli.c.o).
                        continue
                    mem = bytearray(base_mems[bi])
                    for k, v in sc.get("patches", {}).items():
                        off = int(k, 16)
                        raw = bytes.fromhex(v)
                        mem[off:off + len(raw)] = raw
                    env_p = {int(k, 16): bytes.fromhex(v) for k, v in sc.get("env_patches", {}).items()} or None
                    ext_r = {int(k): v for k, v in sc.get("ext_ret", {}).items()} or None
                    if domain_label.reason_of(sc):
                        beyond[f"s{si}"] = domain_label.reason_of(sc)
                    run_queue.append((f"s{si}", f"searched case {si}", tuple(sc["args"]), bytes(mem),
                                      bool(sc.get("z41", False)), sc.get("ret_seq") or None, env_p, ext_r,
                                      {**({"buf_model": True} if sc.get("buf_model") else {}),
                                       **({"ext_args": {int(k): v for k, v in sc["ext_args"].items()}}
                                          if sc.get("ext_args") else {}),
                                       **({"call_args": sc["call_args"]} if sc.get("call_args") else {}),
                                       **({"ext_writes": {int(k): v for k, v in sc["ext_writes"].items()}}
                                          if sc.get("ext_writes") else {}),
                                       **({"call_writes": sc["call_writes"]} if sc.get("call_writes") else {})}))
            except Exception as e:
                return key, "infrastructure_failure", f"bad searched cases ({searched_path.name}): {e}"
        for idx, label, args, mem_b, z41, seq, env_p, ext_r, kw in run_queue:
            try:
                rr = rm.run(args, mem_b, z41, seq, env_patches=env_p, ext_ret=ext_r, **kw)
            except Exception:
                continue
            r_hi = rm.hi_out
            r_env = rm.env_out if env_p else None
            try:
                cr = cm.run(args, mem_b, z41, seq, env_patches=env_p, ext_ret=ext_r, **kw)
            except Exception as e:
                return key, "behavior_failure", f"{label}: cand faulted ({e})"
            if len(rr[3]) > 2000:
                rm.edges = rm.before
                continue
            rc = [c for c in rr[3] if c[0] not in LOG_SYMS]
            cc = [c for c in cr[3] if c[0] not in LOG_SYMS]
            if rc != cc:
                return key, "behavior_failure", f"{label}: calls R={rc[:3]} vs C={cc[:3]}"
            if not is_void and rr[0] != cr[0]:
                if not (rr[4] is not None and cr[4] is not None and rr[4] == cr[4]):
                    return key, "behavior_failure", f"{label}: ret R={_hx(rr[0])} vs C={_hx(cr[0])}"
            if rr[2] != cr[2]:
                return key, "behavior_failure", f"{label}: arena diff"
            asserted = any(c[0] == "__assert_func" for c in rr[3])
            if not asserted and rr[1] != cr[1]:
                return key, "behavior_failure", f"{label}: preserved registers differ"
            # .data (0x432000) and the environment buffers (ENV_BUF) as well as the arena.
            if r_hi != cm.hi_out or (r_env is not None and r_env != cm.env_out):
                return key, "behavior_failure", f"{label}: data/environment diff"
            bad = logcmp(label)
            if bad:
                return key, "behavior_failure", bad
            if alt_pair is not None:
                run_args = (args, mem_b, z41, seq)
                run_kwargs = {"env_patches": env_p, "ext_ret": ext_r, **kw}
                bad = _altfill_mesh_case(label, *alt_pair, run_args, run_kwargs, is_void,
                                         alt_record, logcmp, env_p is not None)
                if bad:
                    if evidence is not None:
                        evidence["altfill_failure"] = True
                    return key, "behavior_failure", f"altfill {label}: {bad}"
            ok_cases += 1
            if idx in beyond:
                # Compared like any case; its branch outcomes are rolled back and it is
                # never the negative control.
                rm.edges = domain.after(idx, beyond[idx], rm.edges, rm.before)
                continue
            compared.append((idx, args, mem_b, z41, seq, rr, r_env, r_hi, env_p))
        if ok_cases == 0:
            return key, "infrastructure_failure", "all generic cases faulted in retail"
        if evidence is not None:
            evidence["cases"] = ok_cases
            evidence["conditional_branch_edges"] = rm.edge_receipt()
            evidence["negative_control_case"] = _empty_body_control(d / "retail.elf", fn, rm, compared, is_void)
            evidence.update(domain.receipt(rm.entry, rm.edges))
        return branch_verdict(key, rm, f"ok_cases={ok_cases}", domain)


def oracle_identity(fn, candidate):
    """The files this grade read, as verify.py's receipts record them (C3 reproducibility, 2026-12-07): this
    verifier, its assembly support, the repo modules it loaded, and the searched case pool it replayed;
    plus the candidate's bytes."""
    import hashlib
    repo = HERE.parents[1]
    files = {HERE / "verify_ble_mesh.py", HERE / "support.S", HERE / "ble_mesh_cases" / f"{fn}.json"}
    for module in list(sys.modules.values()):
        path = getattr(module, "__file__", None)
        if path and Path(path).resolve().is_relative_to(repo) and "site-packages" not in path:
            files.add(Path(path).resolve())
    return {"oracle_files": {str(f.relative_to(repo)): hashlib.sha256(f.read_bytes()).hexdigest()
                             for f in sorted(files) if f.is_file()},
            "source_sha256": hashlib.sha256(candidate.read_bytes()).hexdigest()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--compressed", action="store_true")
    ap.add_argument("--fn", help="single function symbol")
    ap.add_argument("--member", help="archive member (skips /tmp/w60_meta.json)")
    ap.add_argument("--cand", help="candidate path")
    ap.add_argument("--receipt", help="optional JSON receipt path for regress.py")
    ap.add_argument("--out", default="/tmp/w60_verify.json")
    ap.add_argument("--cand-dir", default="local/w62_candidates")
    ap.add_argument("--keys", nargs="*", help="Optional subset of keys to verify")
    args = ap.parse_args()
    arch = ARCH_LC if args.compressed else ARCH_STD
    if args.fn and args.member and args.cand:
        evidence = {}
        k, st, msg = verify_one(args.fn, args.fn, args.member, Path(args.cand), arch, args.compressed, evidence=evidence)
        if args.receipt:
            Path(args.receipt).write_text(json.dumps({"target": k, "outcome": st, "diagnostic": msg, **evidence,
                                                      **oracle_identity(args.fn, Path(args.cand))}, indent=2) + "\n")
            raise SystemExit(0 if st == "accepted" else 1)
        print(json.dumps([k, st, msg], indent=2))
        return
    meta = json.load(open("/tmp/w60_meta.json"))
    key_filter = set(args.keys) if args.keys else None
    cand_dir = Path(args.cand_dir)
    jobs = []
    for key, info in sorted(meta.items()):
        if key_filter is not None and key not in key_filter:
            continue
        for cand in (
            cand_dir / f"{key}.c",
            Path(f"local/gemini-trial-01/w60_r2_{key}/candidate.c"),
            Path(f"local/gemini-trial-01/w60_{key}/candidate.c"),
        ):
            if cand.exists():
                jobs.append((key, info["name"], info["member"], cand))
                break
    results = {}
    with ProcessPoolExecutor(max_workers=min(16, max(1, len(jobs)))) as ex:
        futs = [ex.submit(verify_one, k, fn, m, c, arch, args.compressed) for k, fn, m, c in jobs]
        for fut in as_completed(futs):
            k, st, msg = fut.result()
            results[k] = [st, msg]
    Path(args.out).write_text(json.dumps(results, indent=2))
    from collections import Counter
    print(f"Verify ({'log_compressed' if args.compressed else 'std'}, {len(jobs)} fns):", Counter(v[0] for v in results.values()))
    if key_filter is not None:
        for k in sorted(results):
            if results[k][0] != "accepted":
                print(f"  FAIL {k}: {results[k][0]}: {results[k][1]}")


if __name__ == "__main__":
    main()
