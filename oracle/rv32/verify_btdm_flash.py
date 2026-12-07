#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.32", "unicorn==2.1.4"]
# ///
"""Differential RV32IMC verifier for libbtdm_app_flash.a (Wave 59)."""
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
from struct import pack, unpack
import subprocess
import tempfile

from elftools.elf.elffile import ELFFile
import unicorn as uc
from unicorn import riscv_const as rv

sys.path.append(str(HERE))
sys.path.append(str(HERE.parents[1] / "tools" / "leaf-campaign"))

import wave59_callbacks as w59
import altfill
import btdm_flash_fixtures as fx
from image_addrs import ImageAddrs, is_image_addr
import btdm_world
from ret_width import pair_return


def _hx(v):
    """hex() of a result word, or of both words of an (a0, a1) pair."""
    return "(" + ", ".join(hex(x) for x in v) + ")" if isinstance(v, tuple) else hex(v)
tool = lambda name: f"riscv32-esp-elf-{name}"

CODE = 0x10000
STOP = 0x2fff0
CB_BASE = w59.CALLBACK_BASE  # 0x30000
STACK = 0x800000
INITIAL_SP = STACK + 0x3000
ARENA = 0x400000
ARENA_BYTES = 0x4000
PRESERVED = (2, 3, 4, 8, 9, *range(18, 28))
INSN_BUDGET = 200000
ARCH_PATH = Path.home() / "esp/esp-idf/components/bt/controller/lib_esp32c3_family/esp32c3/libbtdm_app_flash.a"
# Conditional branches of the retail body (objdump spelling, compressed forms
# included: c.beqz/c.bnez print as beqz/bnez).
BRANCH = re.compile(r"^\s*([0-9a-f]+):\s+[0-9a-f]+\s+b(?:eq|ne|lt|ge|gt|le)(?:u|z)?\s", re.M)
# Negative controls: at most this many single-branch inversions per body.
MAX_INVERSIONS = 48
# Every writable region the machine maps is compared: the whole symbol arena
# (member .data/.bss and the w59 globals past its first 16 KiB, the ROM
# function tables, ENV_BUF), DRAM and the peripheral pages. Comparing only
# ARENA..+0x4000 missed four wrong bodies (see verify_btdm_flash history).
# C3_BTDM_WIDE=0 restores the old, narrower observation for comparison only.
WIDE = os.environ.get("C3_BTDM_WIDE", "1") != "0"
# BLE timer sample registers (r_rwip_time_get, rwip_time_get_us): writing bit 31 of
# CLKNCNTCNTL requests a sample; the hardware clears it once the half-slot clock (low 28
# bits) and the half-microsecond countdown (FINECNT) are latched. Plain memory never
# clears the bit, so without a model every case spins until the budget runs out.
TIMER_CLOCK, TIMER_FINE = 0x6003101c, 0x60031020
AES_CNTL = 0x600310b0
WIDE_REGIONS = ((ARENA, 0x60000), (0x3fca0000, 0x60000), (0x3f600000, 0x4000),
                (0x60000000, 0x44000), (0x600c0000, 0x4000))
# The caller's frame (verify.py widemem's stack rule, verifier-audit-02/flash-stack): of the
# stack mapping (STACK..STACK+0x4000, zeroed each run) the part above the incoming stack
# arguments, [INITIAL_SP + 4 * stack args, STACK + 0x4000), belongs to the caller, so a store
# the body makes there through a pointer argument is part of its result. It is compared in
# every mode, after the wide regions, as one observation based at INITIAL_SP whose incoming
# stack-argument slots are zeroed on both sides: under the RISC-V psABI those slots belong to
# the callee, which may reuse them. Below INITIAL_SP lie the body's own frame and its
# callees' frames, dead after the return, whose layout legitimately differs: not compared.
# Without this a searched case that passes a stack address (btdm_flash_search.py counts the
# stack mapping as a pointer target) left the body's stores through it unchecked.
CALLER_FRAME = (INITIAL_SP, STACK + 0x4000 - INITIAL_SP)


def caller_frame(read, stack_args: int) -> bytes:
    """The caller's frame as compared: INITIAL_SP..STACK+0x4000, incoming stack-argument slots zeroed."""
    base, size = CALLER_FRAME
    skip = min(4 * stack_args, size)
    return bytes(skip) + bytes(read(base + skip, size - skip))


def observed_regions():
    """(base, size) of each element of run()'s memory observation, in order."""
    return (WIDE_REGIONS if WIDE else ()) + (CALLER_FRAME,)

# Varied-fill second pass (altfill.py; verifier-audit-01 class F). It adds
# comparisons only and never contributes coverage or negative controls.
# Opt-out only: body name -> written reason. Empty by design.
ALTFILL_EXEMPT = {}


def altfill_exempt(name):
    reason = ALTFILL_EXEMPT.get(name)
    if reason is None:
        return None
    if name not in w59.META:
        raise ValueError(f"ALTFILL_EXEMPT[{name!r}] is not a flash target")
    if not (isinstance(reason, str) and len(reason.strip()) >= 20):
        raise ValueError(f"ALTFILL_EXEMPT[{name!r}] needs a written reason")
    return reason


def wide_diff(a, b):
    """First differing address between two wide observations, or None."""
    if a == b:
        return None
    for (base, _), x, y in zip(observed_regions(), a, b):
        if x != y:
            i = next(i for i in range(len(x)) if x[i] != y[i])
            return base + i
    return -1


_REMOVE_MEMBER = None


def _remove_member():
    """The integration's member rewrite (remove-getter-bodies.remove_member)."""
    global _REMOVE_MEMBER
    if _REMOVE_MEMBER is None:
        import runpy
        _REMOVE_MEMBER = runpy.run_path(str(HERE.parents[1] / "tools" / "remove-getter-bodies.py"))["remove_member"]
    return _REMOVE_MEMBER


def _member_bodies(retail_o: Path, member: str):
    """{function: section} the integration removes from a member: the global
    bodies of wave59_callbacks.META (as build-wifi-archive.py passes them);
    member-local bodies are handled inside remove_member (w59_lfns)."""
    with retail_o.open("rb") as f:
        syms = {s.name: s for s in ELFFile(f).get_section_by_name(".symtab").iter_symbols() if s.name}
    out = {}
    for sym, (mem, sec) in w59.META.items():
        s = syms.get(sym)
        if mem == member and s is not None and s["st_shndx"] != "SHN_UNDEF" \
                and s["st_info"]["bind"] in ("STB_GLOBAL", "STB_WEAK") and s["st_info"]["type"] == "STT_FUNC":
            out[sym] = sec
    return out


def _stub_member_calls(path: Path, selected, extra_glob=()):
    """Turn the member's own definitions of callback functions into undefined
    references so both images reach the same observation stubs."""
    image = bytearray(path.read_bytes())
    glob_args = [a for name in extra_glob for a in ("--globalize-symbol", name)]
    with path.open("rb") as rf:
        relf = ELFFile(rf)
        symtab = relf.get_section_by_name(".symtab")
        for i, s in enumerate(symtab.iter_symbols()):
            if s.name in selected and s["st_info"]["type"] == "STT_FUNC" and s["st_shndx"] != "SHN_UNDEF":
                entry = s.entry.copy()
                entry["st_shndx"] = "SHN_UNDEF"
                entry["st_size"] = 0
                entry["st_value"] = 0
                start = symtab["sh_offset"] + i * symtab["sh_entsize"]
                image[start:start + symtab["sh_entsize"]] = relf.structs.Elf_Sym.build(entry)
                if s["st_info"]["bind"] == "STB_LOCAL":
                    glob_args.extend(["--globalize-symbol", s.name])
    path.write_bytes(image)
    if glob_args:
        subprocess.run([tool("objcopy"), *glob_args, str(path)], check=True)


def _member_data_sections(path: Path):
    """Allocated, non-executable sections of a member, in file order, split
    into (read-only, writable progbits, writable nobits)."""
    ro, rw, zi = [], [], []
    with path.open("rb") as f:
        for sec in ELFFile(f).iter_sections():
            flags = sec["sh_flags"]
            if not (flags & 2) or (flags & 4) or not sec.name:
                continue
            if sec["sh_type"] == "SHT_NOBITS":
                zi.append(sec.name)
            elif flags & 1:
                rw.append(sec.name)
            else:
                ro.append(sec.name)
    return ro, rw, zi


# The member's retained data sits at the same address in both images: the
# candidate links against the member as the integration build rewrites it
# (remove-getter-bodies.remove_member: body removed, anchors and locals
# exported under their w59_* names, cold tails removed), not against nothing.
MEMBER_RO = 0x2c000
MEMBER_RW = 0x432000


def build_pair(directory: Path, fn: str, member: str, cand_path: Path, section: str | None = None):
    retail_o = directory / "retail.o"
    rest_o = directory / "rest.o"
    retail_o.write_bytes(subprocess.check_output(["ar", "p", str(ARCH_PATH), member]))
    MEM_FUNCS = {"memcpy", "memset", "memcmp", "memmove", "strlen", "strcpy", "strncmp"}
    keep_real = fx.KEEP_REAL.get(fn, set())
    selected = set(w59.CALLBACKS) - {fn} - MEM_FUNCS - keep_real
    # The integration removes every ledger body of the member at once.
    bodies = {k: v for k, v in _member_bodies(retail_o, member).items() if k not in keep_real}
    try:
        if keep_real:
            subprocess.run([tool("objcopy"), "--weaken-symbol", fn, str(retail_o), str(rest_o)], check=True)
        else:
            _remove_member()(str(ARCH_PATH), str(rest_o), member, bodies, "ar", tool("objcopy"))
    except (ValueError, subprocess.CalledProcessError) as e:
        return "retail_link_failure", f"integration member rewrite failed: {e}"[:300]
    _stub_member_calls(retail_o, selected, extra_glob=(fn,))
    _stub_member_calls(rest_o, selected)
    shutil.copyfile(cand_path, directory / "candidate.c")

    (directory / "stubs.S").write_text(w59.stub_asm(selected) + fx.HELPER_ASM)

    cc = [tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-Os", "-msmall-data-limit=0",
          "-ffreestanding", "-fno-common", "-ffunction-sections", "-fdata-sections", "-c"]
    subprocess.run([*cc, "stubs.S", "-o", "stubs.o"], cwd=directory, check=True)
    subprocess.run([*cc, str(HERE / "support.S"), "-o", "support.o"], cwd=directory, check=True)
    subprocess.run([*cc, str(HERE.parents[1] / "tools" / "leaf-campaign/support.S"), "-o", "support2.o"], cwd=directory, check=True)

    # Shared rate_helpers/ sources select the flash body with this option
    # (rate_helpers/btdm/variant.h), as the firmware build does from sdkconfig.h.
    r_cc = subprocess.run([*cc, "-DCONFIG_BT_CTRL_RUN_IN_FLASH_ONLY=1", f"-I{Path(cand_path).resolve().parent}",
                           f"-I{HERE.parent.parent / 'targets/esp32c3/baseline/main/rate_helpers'}", "candidate.c", "-o", "candidate.o"],
                          cwd=directory, capture_output=True, text=True)
    if r_cc.returncode:
        return "compile_failure", r_cc.stderr.strip()[:300]

    # Build linker script: put .rodata/.data/.bss in RW/RX regions properly!
    claimed = {sec for sym, (secs, _off, _sz) in w59.LAYOUT.items() if sym != fn and secs
               and w59.SYM_OWNER.get(sym) in (None, member) for sec in secs}
    ro_secs, rw_secs, zi_secs = ([x for x in group if x not in claimed] for group in _member_data_sections(rest_o))
    def keep(secs):
        if not secs:
            return ""
        names = " ".join(secs)
        # Wildcards: a literal file name in a script input description
        # makes ld load that file, which would pull retail.o into the
        # candidate image.
        return f"KEEP(*retail.o({names})) KEEP(*rest.o({names}))"
    lines = [
        f".text {CODE:#x} : {{ *(.text .text.* .iram1 .iram1.*) }}",
        f".member_ro {MEMBER_RO:#x} : {{ {keep(ro_secs)} }}",
        ".rodata : { *(.rodata .rodata.* .srodata .srodata.*) }",
        f".wave59_callbacks {CB_BASE:#x} : {{ KEEP(*(.wave59_callbacks)) }}",
        f".w59_fixture_helpers {fx.HELPERS:#x} : {{ KEEP(*(.w59_fixture_helpers)) }}",
    ]
    for sym, (secs, off, sz) in w59.LAYOUT.items():
        if sym == fn:
            continue
        owner = w59.SYM_OWNER.get(sym)
        if secs and (owner is None or owner == member):
            sec_glob = " ".join(f"*({s})" for s in secs)
            lines.append(f".w59_{sym.replace('.', '_')} {ARENA + off:#x} : {{ {sec_glob} }}")
        lines.append(f"PROVIDE({sym} = {ARENA + off:#x});")
    # Provide wave56/57 renamed local symbol aliases
    for alias, orig in (
        ("w57_arch_main_CSWTCH_532", "CSWTCH.532"),
        ("w57_arch_main_counter_0", "counter.0"),
        ("w57_rf_coexist_hook_CSWTCH_25", "CSWTCH.25"),
        ("w56_lld_first_boot", "first_boot.0"),
        ("w56_rwip_enc_in_buf", "enc_in_buf.0"),
    ):
        # An alias the member does not export (CSWTCH.25 exists only in the
        # IRAM build) stays undefined: in firmware it would resolve to a
        # zero-filled placeholder, so a candidate needing it must not link.
        if orig in w59.LAYOUT:
            lines.append(f"PROVIDE({alias} = {ARENA + w59.LAYOUT[orig][1]:#x});")
    lines.append(f"PROVIDE(btdm_funcs_table_destroy = {w59.ADDR_MAP['rom_slot_fallback']:#x});")
    lines.append(f".member_rw {MEMBER_RW:#x} : {{ {keep(rw_secs)} }}")
    lines.append(f".member_zi : {{ {keep(zi_secs)} }}")
    lines.append(f".data : {{ *(.data .data.* .sdata .sdata.* .dram1 .dram1.*) }}")
    lines.append(".bss : { *(.bss .bss.* .sbss .sbss.* COMMON) }")
    ld_script = "SECTIONS {\n" + "\n".join("  " + l for l in lines) + "\n}\n"
    (directory / "link.ld").write_text(ld_script)

    ld = [tool("ld"), "-melf32lriscv", "--no-relax", "--gc-sections",
          "--require-defined", fn, "-e", fn, "-T", "link.ld", "--allow-multiple-definition"]
    for sym in sorted(keep_real):
        ld.extend(["-u", sym])
    r_rld = subprocess.run([*ld, "retail.o", "stubs.o", "support.o", "support2.o", "-o", "retail.elf"], cwd=directory, capture_output=True, text=True)
    if r_rld.returncode:
        return "retail_link_failure", r_rld.stderr.strip()[:300]

    # Extract .LANCHOR* / .LC* addresses from retail.elf so candidate.elf resolves them identically!
    extra_defs = []
    with (directory / "retail.elf").open("rb") as ref:
        re_elf = ELFFile(ref)
        st = re_elf.get_section_by_name(".symtab")
        if st:
            for s in st.iter_symbols():
                if s.name and s["st_shndx"] != "SHN_UNDEF" and (s.name.startswith(".LANCHOR") or s.name.startswith(".LC")):
                    extra_defs.extend(["--defsym", f"{s.name}={s['st_value']:#x}"])

    cand_objs = ["candidate.o", "rest.o", "stubs.o", "support.o", "support2.o"]
    r_cld = subprocess.run([*ld, *extra_defs, *cand_objs, "-o", "candidate.elf"], cwd=directory, capture_output=True, text=True)
    if r_cld.returncode:
        # Fallback: provide any remaining undefined assert/string/anchor symbols at ARENA+0x1000
        import re as _re
        undefs = set(_re.findall(r"undefined reference to `([^']+)'", r_cld.stderr))
        # In firmware these names resolve only to the zero-filled weak
        # placeholders (and return-0 stubs) of w59_link_aliases.c, so a
        # candidate that needs them reads or calls the wrong thing. Strings
        # (assert files, log formats) only change log text: strict-log mode
        # rejects those too.
        def _string_like(u):
            return _re.search(r"(assert|_lc\d+$|LC\d+$|fmt|file|site|source|str)", u) is not None
        strict = os.environ.get("C3_STRICT_LOGS") == "1"
        bad = sorted(u for u in undefs if strict or not _string_like(u))
        if bad:
            return "link_failure", "needs firmware placeholder(s) not provided by the retail member: " + ", ".join(bad)
        if undefs:
            for u in sorted(undefs):
                if any(k in u for k in ("lc", "LC", "LANCHOR", "assert", "anchor", "str", "file", "site", "source", "fmt", "data")):
                    extra_defs.extend(["--defsym", f"{u}={ARENA + 0x1000:#x}"])
                elif u in ("abort",) or ".part." in u or ".isra." in u:
                    extra_defs.extend(["--defsym", f"{u}={w59.ADDR_MAP['rom_slot_fallback']:#x}"])
            cand_objs = ["candidate.o", "rest.o", "stubs.o", "support.o", "support2.o"]
    r_cld = subprocess.run([*ld, *extra_defs, *cand_objs, "-o", "candidate.elf"], cwd=directory, capture_output=True, text=True)
    if r_cld.returncode:
        return "link_failure", r_cld.stderr.strip()[:300]
    return "ok", ""


class FlashMachine:
    def __init__(self, elf_path: Path, fn: str, altfill_mode=False):
        self.fn = fn
        self.altfill = altfill_mode
        self.cpu = uc.Uc(uc.UC_ARCH_RISCV, uc.UC_MODE_RISCV32)
        self.cpu.mem_map(CODE, 0x20000, uc.UC_PROT_READ | uc.UC_PROT_EXEC)
        self.cpu.mem_map(CB_BASE, 0x10000, uc.UC_PROT_READ | uc.UC_PROT_EXEC)
        self.cpu.mem_map(STACK, 0x4000, uc.UC_PROT_READ | uc.UC_PROT_WRITE)
        self.cpu.mem_map(ARENA, 0x60000, uc.UC_PROT_READ | uc.UC_PROT_WRITE)
        self.cpu.mem_map(0x3fca0000, 0x60000, uc.UC_PROT_READ | uc.UC_PROT_WRITE)
        self.cpu.mem_map(0x3f600000, 0x4000, uc.UC_PROT_READ | uc.UC_PROT_WRITE)
        self.cpu.mem_map(0x60000000, 0x44000, uc.UC_PROT_READ | uc.UC_PROT_WRITE)
        self.cpu.mem_map(0x600c0000, 0x4000, uc.UC_PROT_READ | uc.UC_PROT_WRITE)
        self.cpu.mem_map(0x100000, 0x1000, uc.UC_PROT_READ | uc.UC_PROT_EXEC)
        for page in fx.MMIO_PAGES:
            self.cpu.mem_map(page, 0x1000, uc.UC_PROT_READ | uc.UC_PROT_WRITE)
        self.covered = None
        self.timer = None
        self.aes_polls = None
        self.ret_by_cb = None
        self._ret_idx = {}
        self.cb_writes = None
        self._write_idx = {}
        self.cb_effects = None
        self.assert_ret_addrs = set()
        self.cpu.hook_add(uc.UC_HOOK_MEM_READ, self._timer_hook, begin=TIMER_CLOCK, end=TIMER_CLOCK + 3)
        self.cpu.hook_add(uc.UC_HOOK_MEM_READ, self._aes_hook, begin=AES_CNTL, end=AES_CNTL + 3)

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
            self.size = syms[0]["st_size"]
            self.helpers = {}
            for name in ("w59_fx_cmp_eq", "w59_fx_key_lt"):
                hs = symtab.get_symbol_by_name(name)
                if hs:
                    self.helpers[name] = hs[0]["st_value"]
            # Every named symbol of the image (first definition wins), for
            # fixtures that place inputs in member storage.
            self.symbols = {}
            for sym in symtab.iter_symbols():
                if sym.name and sym["st_shndx"] != "SHN_UNDEF":
                    self.symbols.setdefault(sym.name, sym["st_value"])
        # Real addresses into this image's window (see image_addrs.py): only these become
        # "RODATA" in the callback trace; other values in 0x10000..0x30000 compare exactly.
        self.image_addrs = ImageAddrs(elf_path, CODE, CB_BASE)
        self.cpu.hook_add(uc.UC_HOOK_CODE, self._cb_hook, begin=CB_BASE, end=CB_BASE + len(w59.CALLBACKS) * w59.STUB_STRIDE)

    def track_coverage(self):
        self.covered = set()
        self.cpu.hook_add(uc.UC_HOOK_CODE, lambda cpu, addr, size, ud: self.covered.add(addr),
                          begin=self.entry, end=self.entry + self.size - 1)

    def track_branches(self, elf_path: Path):
        """Record the successor of each retail conditional branch in the body
        (the same evidence verify.py records as conditional_branch_edges)."""
        self.edges = {int(pc, 16): set() for pc in BRANCH.findall(_body_dump(elf_path, self.entry, self.size))}
        self.pending = None
        if self.edges and self.size:
            self.cpu.hook_add(uc.UC_HOOK_CODE, self._branch_hook, begin=self.entry, end=self.entry + self.size - 1)

    def _branch_hook(self, cpu, address, size, user_data):
        if self.pending is not None:
            self.edges[self.pending].add(address)
        self.pending = address if address in self.edges else None

    def edge_receipt(self):
        return {hex(pc - self.entry): sorted(hex(t - self.entry) for t in targets)
                for pc, targets in sorted(self.edges.items())}

    def checked_run(self, *a, **k):
        """run(), but a case that faults or does not return contributes no
        branch edges (it is not compared)."""
        edges = getattr(self, "edges", None)
        before = {pc: set(t) for pc, t in edges.items()} if edges is not None else None
        self.pending = None
        try:
            return self.run(*a, **k)
        except Exception:
            if before is not None:
                self.edges = before
            raise

    def _timer_hook(self, cpu, access, address, size, value, user_data):
        """Read model of the timer sample: a pending request (bit 31) stays set for
        `polls` reads, then the register reads back the latched clock and FINECNT
        holds the latched countdown."""
        t = self.timer
        if t is None or address != TIMER_CLOCK:
            return
        if not int.from_bytes(cpu.mem_read(TIMER_CLOCK, 4), "little") & 0x80000000:
            return
        if t["polls"]:
            t["polls"] -= 1
            return
        cpu.mem_write(TIMER_CLOCK, pack("<I", t["clock"] & 0x7fffffff))
        cpu.mem_write(TIMER_FINE, pack("<I", t["fine"]))

    def _aes_hook(self, cpu, access, address, size, value, user_data):
        """Read model of BLE AES busy bit (0x600310b0 bit 0): stays set for
        `aes_polls` reads after software sets it, then clears."""
        if self.aes_polls is None or address != AES_CNTL:
            return
        cur = int.from_bytes(cpu.mem_read(AES_CNTL, 4), "little")
        if not (cur & 1):
            return
        if self.aes_polls > 0:
            self.aes_polls -= 1
            return
        cpu.mem_write(AES_CNTL, pack("<I", cur & ~1))

    def _cb_hook(self, cpu, address, size, user_data):
        cb = w59.BY_ADDR.get(address)
        if (cb == "ets_printf" and self.fn in fx.STRICT_PRINTF_ARITY
                and os.environ.get("C3_STRICT_LOGS") == "1"):
            fmt = cpu.reg_read(rv.UC_RISCV_REG_A0)
            fmt_bytes = bytes(cpu.mem_read(fmt, 128)).split(b"\0", 1)[0]
            arity = next(count for prefix, count in fx.STRICT_PRINTF_ARITY[self.fn]
                         if fmt_bytes.startswith(prefix))
            args = [cpu.reg_read(rv.UC_RISCV_REG_A1 + i) for i in range(min(arity, 7))]
            if arity > 7:
                sp = cpu.reg_read(rv.UC_RISCV_REG_SP)
                args.extend(unpack(f"<{arity - 7}I", cpu.mem_read(sp, 4 * (arity - 7))))
            self.band_calls.append((cb, fmt_bytes, *args))
            cpu.reg_write(rv.UC_RISCV_REG_A0, 0)
        elif cb is not None:
            # Per-body opt-ins (btdm_flash_fixtures.CALLBACK_ARITY and a fixture
            # case's cb_writes): read the argument registers before the stub
            # replaces a0.
            arity = getattr(fx, "CALLBACK_ARITY", {}).get(self.fn, {}).get(cb)
            arg_regs = [cpu.reg_read(rv.UC_RISCV_REG_A0 + i) for i in range(8)]
            memory_spec = fx.CALLBACK_MEMORY.get(self.fn, {}).get(cb)
            if isinstance(memory_spec, int):
                memory_spec = ((0, memory_spec),)
            blocks = tuple(
                bytes(cpu.mem_read(cpu.reg_read(rv.UC_RISCV_REG_A0 + reg), block_size))
                for reg, block_size in (memory_spec or ())
            )
            w59.observe(self, cb, ARENA, cpu, rv)
            if arity is not None and self.band_calls and self.band_calls[-1][0] == cb:
                self.band_calls[-1] = (cb, *(
                    "SP" if 0x700000 <= r <= 0x900000 else
                    ("RODATA" if (is_image_addr(self, r, 0x10000, 0x30000) or r == 0x401000) else r)
                    for r in arg_regs[:arity]))
            writes = (self.cb_writes or {}).get(cb)
            if writes:
                # Successive calls take successive entries; the last repeats.
                i = self._write_idx.get(cb, 0)
                self._write_idx[cb] = i + 1
                for reg, raw in writes[min(i, len(writes) - 1)]:
                    cpu.mem_write(arg_regs[reg], raw)
            effect = (self.cb_effects or {}).get(cb)
            if effect is not None:
                # A fixture case's cb_effects: give a stubbed library or
                # mapping call its real effect. "copy" and "fill" are
                # memcpy(a0, a1, a2) and memset(a0, a1, a2); ("offset", base)
                # returns base + a0, the exchange-memory mapping.
                dst, src, size = arg_regs[0], arg_regs[1], arg_regs[2]
                if effect == "copy" and size <= 0x1000:
                    cpu.mem_write(dst, bytes(cpu.mem_read(src, size)))
                elif effect == "fill" and size <= 0x1000:
                    cpu.mem_write(dst, bytes([src & 0xff]) * size)
                elif isinstance(effect, tuple) and effect[0] == "offset":
                    cpu.reg_write(rv.UC_RISCV_REG_A0, (effect[1] + dst) & 0xffffffff)
            if blocks:
                self.band_calls[-1] += blocks

    def run(self, args, mem_init: bytes, seed: int, zero_41: bool = False, stub_env: bool = False,
            noreturn: bool = False, patches=(), timer=None, aes_polls=None, ret_by_cb=None,
            cb_writes=None, cb_effects=None):
        self.band_calls.clear()
        self.cb_writes = cb_writes
        self._write_idx = {}
        self.cb_effects = cb_effects
        self.timer = None if timer is None else dict(zip(("polls", "clock", "fine"), timer))
        self.aes_polls = aes_polls
        self.ret_by_cb = ret_by_cb
        self._ret_idx = {}
        for page in fx.MMIO_PAGES:
            self.cpu.mem_write(page, b"\x00" * 0x1000)
        self.cpu.mem_write(STACK, b"\x00" * 0x4000)
        # Every run starts from the same wide-memory state, whatever earlier cases did. The
        # region compared as wide memory (WIDE_REGIONS[0], ARENA..ARENA+0x60000) is otherwise
        # rewritten below only in part (mem_init, 0x410000, 0x430000), so a store an earlier
        # case left at, e.g., ARENA+0x79ee survived into later cases. Case runs are not always
        # paired (a case retail faults on, or an altfill run skipped on retail, never runs the
        # candidate), so such a leftover could differ between the two machines (held
        # f_hci_le_set_per_adv_param_cmd_handler, coord-6 #1215).
        self.cpu.mem_write(ARENA, b"\x00" * WIDE_REGIONS[0][1])
        self.cpu.mem_write(ARENA, mem_init)
        if stub_env:
            self.cpu.mem_write(0x410000, w59.ADDR_MAP["coex_slot_0"].to_bytes(4, "little") * (0x20000 // 4))
        else:
            self.cpu.mem_write(0x410000, (b"\x00" * 0x20000) if zero_41 else (w59.ENV_BUF.to_bytes(4, "little") * (0x20000 // 4)))
        self.cpu.mem_write(0x430000, b"\x00" * 0x20000)
        self.cpu.mem_write(0x3fca0000, b"\x00" * 0x60000)
        self.cpu.mem_write(0x3f600000, b"\x00" * 0x4000)
        s4 = pack("<I", seed)
        self.cpu.mem_write(0x60000000, s4 * (0x44000 // 4))
        self.cpu.mem_write(0x600c0000, s4 * (0x4000 // 4))

        # Populate IP_TBL / MOD_TBL / PLF_TBL with exact runtime symbol addresses!
        fb = w59.ADDR_MAP["rom_slot_fallback"]
        ip_b = b"".join(w59.ADDR_MAP.get(w59.IP_MAP.get(i, ""), fb).to_bytes(4, "little") for i in range(1024))
        keep_real = fx.KEEP_REAL.get(self.fn, set())
        mod_b = b"".join(
            (self.symbols[w59.MOD_MAP[i]]
             if w59.MOD_MAP.get(i) in keep_real and w59.MOD_MAP[i] in self.symbols
             else w59.ADDR_MAP.get(w59.MOD_MAP.get(i, ""), fb)).to_bytes(4, "little")
            for i in range(1024)
        )
        if os.environ.get("C3_BTDM_MOD_TABLE") == "unset":
            # Measurement only: the flash controller never initialises the
            # ROM r_modules_funcs_p table (only the IRAM arch_main.o references
            # r_modules_funcs_ro), so a call through it has no defined target.
            mod_b = (0xdead0000).to_bytes(4, "little") * 1024
        plf_b = b"".join(w59.ADDR_MAP.get(w59.PLF_MAP.get(i, ""), fb).to_bytes(4, "little") for i in range(1024))
        osi_b = b"".join(w59.ADDR_MAP[f"osi_slot_{(i % 256)*4}"].to_bytes(4, "little") for i in range(1024))
        coex_b = b"".join(w59.ADDR_MAP[f"coex_slot_{(i % 32)*4}"].to_bytes(4, "little") for i in range(32))
        self.cpu.mem_write(w59.IP_TBL, ip_b)
        self.cpu.mem_write(w59.MOD_TBL, mod_b)
        self.cpu.mem_write(w59.PLF_TBL, plf_b)
        self.cpu.mem_write(w59.OSI_TBL, osi_b)
        self.cpu.mem_write(w59.COEX_TBL, coex_b)

        # ENV_BUF pointer chains
        if stub_env:
            st0 = w59.ADDR_MAP["coex_slot_0"].to_bytes(4, "little")
            self.cpu.mem_write(w59.ENV_BUF, (w59.ENV_BUF + 0x400).to_bytes(4, "little") * 0x100)
            self.cpu.mem_write(w59.ENV_BUF + 0x400, st0 * 0x100)
            self.cpu.mem_write(w59.ENV_BUF + 0x800, st0 * 0x400)
        else:
            self.cpu.mem_write(w59.ENV_BUF, (w59.ENV_BUF + 0x400).to_bytes(4, "little") * 0x100)
            self.cpu.mem_write(w59.ENV_BUF + 0x400, (w59.ENV_BUF + 0x800).to_bytes(4, "little") * 0x100)
            self.cpu.mem_write(w59.ENV_BUF + 0x800, bytes([0, 1, 0, 0] * 0x400))

        # Write PTR_4B first, THEN override table pointers so IP_TBL/MOD_TBL/OSI_TBL/PLF_TBL win!
        for sym in w59.PTR_4B:
            if sym in w59.LAYOUT:
                _, off, _ = w59.LAYOUT[sym]
                self.cpu.mem_write(ARENA + off, pack("<I", w59.ENV_BUF))
        for sym, val in (
            ("r_ip_funcs_p", w59.IP_TBL),
            ("r_modules_funcs_p", w59.MOD_TBL),
            ("r_osi_funcs_p", w59.OSI_TBL),
            ("r_plf_funcs_p", w59.PLF_TBL),
            ("bt_rf_coex_hooks_p", w59.COEX_TBL),
            ("r_bt_rf_coex_hooks_p", w59.COEX_TBL),
            ("btdm_osi_funcs", w59.OSI_TBL),
            ("llm_hci_command_handler_tab", w59.ENV_BUF),
        ):
            if sym in w59.LAYOUT:
                _, off, _ = w59.LAYOUT[sym]
                self.cpu.mem_write(ARENA + off, pack("<I", val))
        for tbl_sym in ("rwip_rf", "rwip_param"):
            if tbl_sym in w59.LAYOUT:
                _, off, sz = w59.LAYOUT[tbl_sym]
                self.cpu.mem_write(ARENA + off, w59.ADDR_MAP["coex_slot_0"].to_bytes(4, "little") * (sz // 4))
        for addr, raw in self.init_secs:
            self.cpu.mem_write(addr, raw)
        # Fixture writes at absolute addresses (globals past the first 16 KiB
        # of the arena, member storage), applied last.
        for addr, raw in patches:
            self.cpu.mem_write(addr, raw)

        for reg in range(1, 32):
            self.cpu.reg_write(rv.UC_RISCV_REG_X0 + reg, 0)
        self.cpu.reg_write(rv.UC_RISCV_REG_RA, STOP)
        self.cpu.reg_write(rv.UC_RISCV_REG_SP, INITIAL_SP)
        for i, v in enumerate(args[:8]):
            self.cpu.reg_write(rv.UC_RISCV_REG_A0 + i, v & 0xffffffff)
        for slot, v in enumerate(args[8:]):
            self.cpu.mem_write(INITIAL_SP + 4 * slot, pack("<I", v & 0xffffffff))
        for r in PRESERVED:
            if r != 2:
                self.cpu.reg_write(rv.UC_RISCV_REG_X0 + r, 0x55aa0000 + r)

        if self.altfill:
            altfill.arm(self.cpu)
        fault = None
        try:
            self.cpu.emu_start(self.entry, STOP, count=INSN_BUDGET)
        except uc.UcError as e:
            if not noreturn:
                raise
            # A body that traps by design: the observation is the state at
            # the trap and the kind of trap.
            fault = e.errno
        if fault is None and self.cpu.reg_read(rv.UC_RISCV_REG_PC) != STOP:
            # The budget ran out (typically a list walk over a stub that
            # never returns NULL). A truncated run is not a result; the
            # caller treats it like a fault.
            raise TimeoutError(f"did not return within {INSN_BUDGET} instructions")
        ret = self.cpu.reg_read(rv.UC_RISCV_REG_A0)
        if self.fn in fx.PAIR_RETURN:
            # A two-word struct return (rwip_time_t): a1 is part of the result.
            ret = (ret, self.cpu.reg_read(rv.UC_RISCV_REG_A1))
        elif self.fn in fx.VOID_RETURN:
            # Void function: callers do not read a0.
            ret = None
        pres = tuple(self.cpu.reg_read(rv.UC_RISCV_REG_X0 + r) for r in PRESERVED)
        arena_out = bytes(self.cpu.mem_read(ARENA, ARENA_BYTES))
        mmio = b"".join(bytes(self.cpu.mem_read(p, 0x1000)) for p in fx.MMIO_PAGES)
        if fault is not None:
            ret, pres = ("trap", fault), None
        elif noreturn:
            raise RuntimeError("returned from a body that should trap")
        if keep_real:
            # Normalize harness-populated MOD_TBL code-address slots before wide-memory comparison.
            for idx, sym in w59.MOD_MAP.items():
                if sym in keep_real:
                    self.cpu.mem_write(w59.MOD_TBL + 4 * idx, b"\x00\x00\x00\x00")
        wide = tuple(bytes(self.cpu.mem_read(b, n)) for b, n in WIDE_REGIONS) if WIDE else ()
        wide += (caller_frame(self.cpu.mem_read, len(args[8:])),)
        return ret, pres, arena_out, list(self.band_calls), mmio, wide


def _body_dump(elf: Path, entry: int, size: int):
    return subprocess.run([tool("objdump"), "-d", f"--start-address={entry:#x}",
                           f"--stop-address={entry + size:#x}", str(elf)],
                          capture_output=True, text=True, check=True).stdout


def _inverted(insn: bytes):
    """The same conditional branch with the opposite condition: B-type
    funct3 bit 12 (beq/bne, blt/bge, bltu/bgeu), or bit 13 of c.beqz/c.bnez."""
    if insn[0] & 3 == 3:
        word = int.from_bytes(insn[:4], "little") ^ (1 << 12)
        return word.to_bytes(4, "little")
    half = int.from_bytes(insn[:2], "little") ^ (1 << 13)
    return half.to_bytes(2, "little")


def _differs(mutant, run_args, rr):
    """True when a case catches the mutant: it faults, does not return, or
    differs from retail in the return value, arena, ordered calls, MMIO or
    memory (wide regions and the caller's frame)."""
    try:
        mr = mutant.run(*run_args)
    except Exception:
        return True
    return any(mr[i] != rr[i] for i in (0, 2, 3, 4, 5))


def _patch(machine, addr, raw):
    """Write code and drop Unicorn's translated blocks for it: a cached
    block would keep executing the previous bytes."""
    machine.cpu.mem_write(addr, raw)
    machine.cpu.ctl_remove_cache(machine.entry, machine.entry + max(machine.size, 4))


def negative_controls(d: Path, fn: str, rm, compared):
    """Mutants of the retail body, each run on every compared case.

    empty_body: the body is replaced by `ret`.
    branch_inversions: one retail conditional branch the cases reached gets
    the opposite condition (a realistic wrong answer: an inverted test).
    negative_control_case is the first case that catches the empty body."""
    mutant = FlashMachine(d / "retail.elf", fn)
    mutant.init_secs = rm.init_secs
    out = {}
    original = bytes(mutant.cpu.mem_read(mutant.entry, 4))
    _patch(mutant, mutant.entry, b"\x82\x80")
    caught = next((idx for idx, run_args, rr in compared if _differs(mutant, run_args, rr)), None)
    _patch(mutant, mutant.entry, original)
    out["negative_control_case"] = caught
    reached = sorted(pc for pc, t in rm.edges.items() if t)
    tried, killed, survivors = 0, 0, []
    for pc in reached[:MAX_INVERSIONS]:
        insn = bytes(mutant.cpu.mem_read(pc, 4))
        _patch(mutant, pc, _inverted(insn))
        tried += 1
        if any(_differs(mutant, run_args, rr) for idx, run_args, rr in compared):
            killed += 1
        else:
            survivors.append(hex(pc - rm.entry))
        _patch(mutant, pc, insn)
    out["negative_control"] = {
        "empty_body": "killed" if caught is not None else "survived",
        "branch_inversions": {"reached": len(reached), "tried": tried, "killed": killed, "survivors": survivors},
    }
    return out


def evidence_summary(ev):
    edges = ev.get("conditional_branch_edges") or {}
    both = sum(len(v) == 2 for v in edges.values())
    nc = ev.get("negative_control") or {}
    inv = nc.get("branch_inversions") or {}
    return (f"branches={both}/{len(edges)} empty_body={nc.get('empty_body', '-')} "
            f"inversions_killed={inv.get('killed', 0)}/{inv.get('tried', 0)}")


GENERIC_BUFS = [ARENA + 0x2800 + i * 0x180 for i in range(6)]
# Generic cases of a body without a hand-written fixture:
# (args, seed, RET_SLOT value, zero_41, pointer-filled buffers, stub_env).
_b = GENERIC_BUFS
GENERIC = [
    ((_b[0], _b[1], _b[2], _b[3]), 0x00000000, 0, False, False, False),
    ((_b[0], _b[1], _b[2], _b[3]), 0x12345678, 1, False, True, False),
    ((_b[0], _b[1], 1, 0), 0x12345678, 1, False, False, False),
    ((0, _b[1], 0x0100, 0x0100), 0xa5a5a5a5, 0, False, False, False),
    ((1, _b[1], 0, 0), 0x0f0f0f0f, 1, False, False, False),
    ((0, 0, 0, 0), 0x00000000, 0, True, False, False),
    ((_b[0], _b[1], 0, 0), 0x00000000, 0, True, True, False),
    ((_b[0], _b[1], _b[2], _b[3]), 0x00000000, 0, False, False, True),
    ((1, 1, 1, 1), 0xffffffff, 1, False, False, False),
    ((2, 3, 1, 0), 0xdeadbeef, 2, False, False, False),
]
del _b
# Searched cases (btdm_flash_search.py), one JSON per body not in fx.FIXTURED.
CASE_DIR = HERE / "btdm_flash_cases"


def generic_cases():
    """The generic cases as run() arguments (args, mem_init, seed, zero_41, stub_env)."""
    out = []
    for idx, (args, seed, ret_v, z41, ptr_bufs, senv) in enumerate(GENERIC):
        mem = bytearray(ARENA_BYTES)
        mem[0x980:0x984] = pack("<I", (w59.ENV_BUF + 0x800 + (idx & 3) * 0x100) if (idx & 1) else ret_v)
        for b in GENERIC_BUFS:
            off = b - ARENA
            mem[off:off+0x160] = (pack("<I", w59.ENV_BUF) * (0x160 // 4)) if ptr_bufs else bytes(((j + idx) & 3) for j in range(0x160))
        out.append((args, bytes(mem), seed, z41, senv))
    return out


def searched_cases(fn):
    """CASE_DIR/<fn>.json as run() arguments: a generic case's memory and flags with the
    searched arguments, MMIO seed, absolute patches and per-callback results."""
    path = CASE_DIR / f"{fn}.json"
    if fn in fx.FIXTURED or not path.is_file():
        return []
    base = generic_cases()
    out = []
    for c in json.loads(path.read_text())["cases"]:
        _args, mem, _seed, z41, senv = base[c["base"]]
        patches = tuple((a, bytes.fromhex(h)) for a, h in c.get("abs", ()))
        out.append((tuple(c["args"]), mem, c["seed"], z41, senv, False, patches, None, None,
                    c.get("ret_by_cb") or None))
    return out


def _altfill_flash_case(label, rm, cm, run_args, record):
    """Run one additive varied-fill comparison. None passes/skips; a string is failure."""
    try:
        rr = rm.checked_run(*run_args)
    except altfill.Unchanged:
        record["unchanged"] += 1
        return None
    except altfill.Skip as exc:
        record["skipped"].append([label, str(exc)[:200]])
        return None
    except Exception as exc:
        record["skipped"].append([label, f"retail: {str(exc)[:200]}"])
        return None
    if btdm_world.asserted(rr[3]):
        record["skipped"].append([label, "retail: assertion under varied fill"])
        return None
    try:
        cr = cm.run(*run_args)
    except altfill.Unchanged:
        return "varied fill changed retail memory but not candidate memory"
    except Exception as exc:
        return f"candidate faulted under varied fill ({exc})"
    if rr != cr:
        labels = ("return", "preserved registers", "arena", "calls", "MMIO", "wide memory")
        at = next(i for i, (a, b) in enumerate(zip(rr, cr)) if a != b)
        if at == 3:
            return f"calls retail={rr[3][:4]} vs cand={cr[3][:4]}"
        if at == 5:
            return f"wide memory differs at {wide_diff(rr[5], cr[5]):#x}"
        return f"{labels[at]} differs"
    record["cases"] += 1
    return None


def verify_one(fn: str, member: str, cand_path: Path, section: str | None = None, evidence: dict | None = None):
    """evidence, when given, receives the receipt fields that measure how
    strong an acceptance is: cases compared, retail conditional_branch_edges
    and the negative controls (mutants of retail that some case catches)."""
    evidence = {} if evidence is None else evidence
    evidence["compared_memory"] = ("wide" if WIDE else "arena_16k+fixture_mmio") + "+caller_frame"
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        st, msg = build_pair(d, fn, member, cand_path, section)
        if st != "ok":
            return fn, st, msg
        try:
            rm = FlashMachine(d / "retail.elf", fn)
            cm = FlashMachine(d / "candidate.elf", fn)
            cm.init_secs = list(rm.init_secs) + list(cm.init_secs)
            alt_pair = None
            reason = altfill_exempt(fn)
            if reason is None:
                rm_alt = FlashMachine(d / "retail.elf", fn, altfill_mode=True)
                cm_alt = FlashMachine(d / "candidate.elf", fn, altfill_mode=True)
                cm_alt.init_secs = list(rm_alt.init_secs) + list(cm_alt.init_secs)
                alt_pair = (rm_alt, cm_alt)
        except Exception as e:
            return fn, "infrastructure_failure", str(e)
        alt_record = ({"cases": 0, "unchanged": 0, "skipped": []}
                      if alt_pair is not None else {"exempt": reason})
        evidence["altfill"] = alt_record

        fixture = fx.cases_for(fn, {**rm.symbols, **rm.helpers})
        if fixture is not None:
            if rm.helpers != cm.helpers:
                return fn, "infrastructure_failure", "fixture helpers differ between images"
            return verify_fixture(fn, d, rm, cm, fixture, evidence, alt_pair, alt_record)
        rm.track_branches(d / "retail.elf")
        ok_cases = 0
        compared = []
        generic = generic_cases()
        searched = searched_cases(fn)
        for idx, run_args in enumerate(generic + searched + list(btdm_world.flash_cases(fn))):
            try:
                rr = rm.checked_run(*run_args)
            except Exception as e:
                if idx >= len(generic) + len(searched):
                    return fn, "infrastructure_failure", f"world case {idx}: retail faulted ({e})"
                if idx >= len(generic):
                    return fn, "infrastructure_failure", f"searched case {idx - len(generic)}: retail faulted ({e})"
                continue
            if idx >= len(generic) + len(searched) and btdm_world.asserted(rr[3]):
                return fn, "infrastructure_failure", f"world case {idx}: retail asserted"
            try:
                cr = cm.run(*run_args)
            except Exception as e:
                return fn, "behavior_failure", f"case {idx}: candidate faulted ({e}) while retail succeeded"
            if rr[3] != cr[3]:
                return fn, "behavior_failure", f"case {idx}: calls retail={rr[3][:4]} vs cand={cr[3][:4]}"
            if rr[0] != cr[0]:
                # Check if void function (both might leave scratch in a0) — compare arena + calls
                return fn, "behavior_failure", f"case {idx}: ret retail={_hx(rr[0])} vs cand={_hx(cr[0])}"
            if rr[2] != cr[2]:
                return fn, "behavior_failure", f"case {idx}: arena diff"
            if rr[4] != cr[4]:
                return fn, "behavior_failure", f"case {idx}: MMIO diff"
            if rr[5] != cr[5]:
                return fn, "behavior_failure", f"case {idx}: memory diff at {wide_diff(rr[5], cr[5]):#x}"
            # The assert stubs end the run inside the body (RA -> STOP), so
            # callee-saved registers are only meaningful after a real return.
            aborted = bool(rr[3]) and rr[3][-1][0] in ("r_assert_err", "r_assert_param")
            if rr[1] != cr[1] and not aborted:
                return fn, "behavior_failure", f"case {idx}: callee-saved registers differ"
            if alt_pair is not None:
                bad = _altfill_flash_case(f"case {idx}", *alt_pair, run_args, alt_record)
                if bad:
                    evidence["altfill_failure"] = True
                    return fn, "behavior_failure", f"altfill case {idx}: {bad}"
            ok_cases += 1
            compared.append((idx, run_args, rr))
        evidence["cases"] = ok_cases
        evidence["conditional_branch_edges"] = rm.edge_receipt()
        if ok_cases == 0:
            return fn, "infrastructure_failure", "all generic cases faulted in retail or did not return"
        evidence.update(negative_controls(d, fn, rm, compared))
        return fn, "accepted", f"ok_cases={ok_cases} " + evidence_summary(evidence)


def _fixture_mem(case):
    mem = bytearray(ARENA_BYTES)
    for off, raw in case["mem"].items():
        mem[off:off + len(raw)] = raw
    return bytes(mem)


def _retail_instructions(elf: Path, fn: str, entry: int, size: int):
    out = subprocess.run([tool("objdump"), "-d", f"--start-address={entry:#x}",
                          f"--stop-address={entry + size:#x}", str(elf)],
                         capture_output=True, text=True, check=True).stdout
    addrs = set()
    for line in out.splitlines():
        head = line.split(":", 1)[0].strip()
        if line.startswith(" ") and head and all(c in "0123456789abcdef" for c in head):
            addrs.add(int(head, 16))
    return addrs


def verify_fixture(fn, d, rm, cm, cases, evidence=None, alt_pair=None, alt_record=None):
    """Fixtured body: every case must run in retail, match in the candidate,
    cover every retail instruction, and separate retail from an empty body."""
    evidence = {} if evidence is None else evidence
    rm.track_coverage()
    rm.track_branches(d / "retail.elf")
    compared = []
    mutant = FlashMachine(d / "retail.elf", fn)
    mutant.cpu.mem_write(mutant.entry, b"\x82\x80")  # c.ret: the body does nothing
    mutant.init_secs = rm.init_secs
    killed = False
    for idx, case in enumerate(cases):
        mem = _fixture_mem(case)
        nr = case.get("noreturn", False)
        try:
            run_args = (case["args"], mem, 0, True, False, nr, tuple(case.get("abs", {}).items()),
                        case.get("timer"), case.get("aes_polls"), case.get("ret_by_cb"),
                        case.get("cb_writes"), case.get("cb_effects"))
            rr = rm.checked_run(*run_args)
        except Exception as e:
            return fn, "infrastructure_failure", f"fixture case {idx}: retail faulted ({e})"
        try:
            cr = cm.run(*run_args)
        except Exception as e:
            return fn, "behavior_failure", f"fixture case {idx}: candidate faulted ({e}) while retail succeeded"
        aborted = bool(rr[3]) and rr[3][-1][0] in ("r_assert_err", "r_assert_param")
        for i, what in ((3, "calls"), (0, "ret"), (1, "preserved registers"), (2, "arena"), (4, "MMIO"), (5, "memory")):
            if i == 1 and aborted:
                continue
            if rr[i] != cr[i]:
                detail = f"retail={rr[i][:4]} vs cand={cr[i][:4]}" if i == 3 else (
                    f"retail={rr[i]} vs cand={cr[i]}" if i in (0, 1) else "")
                return fn, "behavior_failure", f"fixture case {idx}: {what} differ {detail}".rstrip()
        if alt_pair is not None:
            bad = _altfill_flash_case(f"fixture case {idx}", *alt_pair, run_args, alt_record)
            if bad:
                evidence["altfill_failure"] = True
                return fn, "behavior_failure", f"altfill fixture case {idx}: {bad}"
        compared.append((idx, run_args, rr))
        try:
            mr = mutant.run(*run_args[:5], False, *run_args[6:])
        except Exception:
            killed = True
            continue
        if any(mr[i] != rr[i] for i in (0, 2, 3, 4, 5)):
            killed = True
    missing = _retail_instructions(d / "retail.elf", fn, rm.entry, rm.size) - rm.covered
    if any(c.get("noreturn") for c in cases):
        # The ebreak after the deliberate trap of an assert never executes.
        missing = {x for x in missing if bytes(rm.cpu.mem_read(x, 2)) != b"\x02\x90"}
    if rm.assert_ret_addrs:
        # Unconditional jump immediately after an aborting r_assert_err/r_assert_param call never executes.
        missing = {x for x in missing if not (x in rm.assert_ret_addrs and (int.from_bytes(rm.cpu.mem_read(x, 2), "little") & 0xe003) == 0xa001)}
    unreach = fx.UNREACHABLE_INSNS.get(fn)
    if unreach:
        missing = {x for x in missing if (x - rm.entry) not in unreach}
    if missing:
        return fn, "infrastructure_failure", "fixture leaves retail instructions unexecuted: " + \
            ", ".join(f"+{x - rm.entry:#x}" for x in sorted(missing))
    evidence["cases"] = len(cases)
    evidence["conditional_branch_edges"] = rm.edge_receipt()
    if not killed:
        return fn, "infrastructure_failure", "fixture does not tell retail from an empty body"
    evidence.update(negative_controls(d, fn, rm, compared))
    return fn, "accepted", f"fixture_cases={len(cases)} coverage=all mutant=killed " + evidence_summary(evidence)


def oracle_identity(fn, candidate):
    """The files this grade read, as verify.py's receipts record them (C3 reproducibility, 2026-12-07): this
    verifier, its assembly support, the repo modules it loaded, and the case file it replayed; plus the
    candidate's bytes."""
    import hashlib
    repo = HERE.parents[1]
    files = {HERE / "verify_btdm_flash.py", HERE / "support.S", CASE_DIR / f"{fn}.json"}
    for module in list(sys.modules.values()):
        path = getattr(module, "__file__", None)
        if path and Path(path).resolve().is_relative_to(repo) and "site-packages" not in path:
            files.add(Path(path).resolve())
    return {"oracle_files": {str(f.relative_to(repo)): hashlib.sha256(f.read_bytes()).hexdigest()
                             for f in sorted(files) if f.is_file()},
            "source_sha256": hashlib.sha256(candidate.read_bytes()).hexdigest()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scan-all", action="store_true")
    ap.add_argument("--fn", help="single function")
    ap.add_argument("--member", help="archive member (skips /tmp/w59_meta.json)")
    ap.add_argument("--cand", help="candidate path")
    ap.add_argument("--section", help="retail section holding the body (default .text.<fn>)")
    ap.add_argument("--receipt", help="optional JSON receipt path for regress.py")
    ap.add_argument("--out", default="/tmp/w59_reuse_scan.json")
    args = ap.parse_args()
    if args.fn:
        member = args.member or json.load(open("/tmp/w59_meta.json"))[args.fn]["member"]
        evidence = {}
        fn, st, msg = verify_one(args.fn, member, Path(args.cand), args.section, evidence)
        if args.receipt:
            Path(args.receipt).write_text(json.dumps({"target": fn, "outcome": st, "diagnostic": msg, **evidence,
                                                      **oracle_identity(args.fn, Path(args.cand))},
                                                     indent=2) + "\n")
            raise SystemExit(0 if st == "accepted" else 1)
        print(json.dumps([fn, st, msg], indent=2))
        return
    meta = json.load(open("/tmp/w59_meta.json"))
    rh = Path("targets/esp32c3/baseline/main/rate_helpers")
    jobs = []
    for fn, info in sorted(meta.items()):
        c = None
        for cand in (
            Path(f"local/gemini-trial-01/w59_r2_{fn}/candidate.c"),
            Path(f"local/gemini-trial-01/w59_{fn}/candidate.c"),
            rh / f"{fn}.c",
        ):
            if cand.exists():
                c = cand
                break
        if c is not None:
            jobs.append((fn, info["member"], c))
    results = {}
    with ProcessPoolExecutor(max_workers=16) as ex:
        futs = [ex.submit(verify_one, fn, m, p) for fn, m, p in jobs]
        for fut in as_completed(futs):
            fn, st, msg = fut.result()
            results[fn] = [st, msg]
    Path(args.out).write_text(json.dumps(results, indent=2))
    from collections import Counter
    print("Scan summary:", Counter(v[0] for v in results.values()))


if __name__ == "__main__":
    main()
