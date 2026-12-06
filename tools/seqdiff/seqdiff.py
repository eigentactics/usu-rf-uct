#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""Sequence-level differential harness: a whole archive member, retail against C.

The per-body verifier (oracle/rv32/verify.py) grades one call of one body
from a fixed starting arena, with every sibling in the member replaced by a stub.
Bugs in state carried across calls (a reset missed in pm_stop that only matters to
the next pm_start) are invisible there. This harness instead:

  * links the *whole* retail member (every body, its own .bss/.data) into one image,
    and every C body of the same member (the ledger's sources) into a second image,
    with the same stubs for the member's true externals (the family's callback
    table minus the symbols the member itself defines) and the same layout.ld that
    verify.build() writes for the family, so both copies place the member's globals
    at the same arena addresses;
  * loads both into the family's verifier Machine (same hooks, MMIO maps and stub
    behaviour as per-body grading);
  * writes one initial arena into both, then runs a sequence of entry-point calls on
    each, with the arena (globals included) persisting between calls;
  * after every call compares the return value, the whole arena (member globals,
    .bss/.data, the fixture's world), member data outside the arena, and the ordered
    external-call trace with its arguments (strict logs on: formats and values).
    Code/rodata pointers are compared by symbol (or by string contents), since the
    two images lay out code differently.

Sequences are random but in-domain: each step takes one entry point's arguments and
stub returns from one of that body's existing per-body cases (targets.cases), and
writes only the case's *input* regions (argument buffers, callback return slots);
the member's state is whatever the earlier calls left. A divergence is shrunk to a
minimal reproducer (ddmin over steps, then case indices and the initial state).

  uv run --script tools/seqdiff/seqdiff.py MEMBER [--sequences N] [--seed S] [-j J]
      [--source NAME=FILE.c ...] [--report local/seqdiff/MEMBER.json]
"""
import argparse
import bisect
import concurrent.futures.thread  # noqa: F401  (before rv32-capacity's queue.py shadows stdlib queue)
import multiprocessing.pool  # noqa: F401
import json
import multiprocessing
import os
import random
import subprocess
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("C3_STRICT_LOGS", "1")  # compare log formats and values, as strict regress does

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
CAP = HERE.parent / "rv32-capacity"
sys.path.insert(0, str(CAP))
sys.path.insert(0, str(HERE))
import importlib  # noqa: E402
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location("rv32_verify_seqdiff", CAP / "verify.py")
V = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(V)
from targets import TARGETS, cases as target_cases  # noqa: E402
import members as MEMBERS  # noqa: E402

shared = V.shared
uc = shared.uc
rv = shared.rv
ARENA = shared.ARENA
ARENA_BYTES = 0x4000
STOP = shared.STOP
STACK = shared.STACK
INITIAL_SP = shared.INITIAL_SP
PRESERVED = shared.PRESERVED
LEDGER = ROOT / "ledger/esp32c3.json"
CC = ["-march=rv32imc", "-mabi=ilp32", "-Os", "-msmall-data-limit=0", "-ffreestanding",
      "-fno-common", "-ffunction-sections", "-fdata-sections"]


class CallFault(Exception):
    pass


# --------------------------------------------------------------------------- build

def member_sources(cfg, overrides=None):
    """The ledger's C source for every body of the member (key -> path)."""
    entries = json.loads(LEDGER.read_text())["entries"]
    out = {}
    for key, entry in entries.items():
        if archive_matches(cfg.archive, entry) and entry.get("member") in cfg.objects():
            # Entries without "source" use the ledger's default location (as
            # extern_arity_audit and coverage_sources do); a local clone's file
            # spells its suffix with underscores (ieee80211_vnd_ie_size_part_0.c).
            # A clone-qualified ledger key (name@member) still uses name.c.
            source_key = key.split("@", 1)[0]
            path = ROOT / (entry.get("source") or f"targets/esp32c3/baseline/main/rate_helpers/{source_key}.c")
            if not path.is_file() and "source" not in entry:
                path = HELPERS / (source_key.replace(".", "_") + ".c")
            out[key] = path
    # Member.keep_stubbed bodies are family stubs in both images (unstub_member_bodies).
    out = {k: v for k, v in out.items() if k.split("@", 1)[0] not in set(cfg.keep_stubbed)}
    for key, path in (overrides or {}).items():
        if key not in out:
            raise KeyError(f"{key} is not a ledger body of {cfg.label()}")
        out[key] = Path(path).resolve()
    return out


def archive_matches(want, entry):
    """The ledger spells archives several ways: absent (libnet80211.a), a bare name
    ("libpp.a") or an SDK-relative path ("components/bt/.../libbtdm_app.a",
    "log_compressed/libble_mesh.a"). A config naming a bare archive matches every
    spelling of that name except the log_compressed build; one naming a path with a
    directory matches only that path."""
    have = entry.get("archive") or "libnet80211.a"
    if "/" in want:
        return have == want
    return Path(have).name == want and "log_compressed/" not in have


def map_sections(path, obj="member.o"):
    """Input sections of obj with their final addresses, from a GNU ld -Map file:
    [(section, address, size)]. Long section names wrap onto the next line."""
    import re
    text = Path(path).read_text()
    text = text[text.find("Linker script and memory map"):]
    out = []
    for m in re.finditer(r"^ (\.\S+)\s+0x([0-9a-f]+)\s+0x([0-9a-f]+)\s+(\S+)$", text, re.M):
        if Path(m.group(4)).name == obj and int(m.group(3), 16):
            out.append((m.group(1), int(m.group(2), 16), int(m.group(3), 16)))
    return out


def writable_sections(obj):
    with open(obj, "rb") as stream:
        elf = shared.ELFFile(stream)
        return {s.name for s in elf.iter_sections() if (s["sh_flags"] & 3) == 3 and s["sh_size"]
                and not (s["sh_flags"] & 4)}


def retail_data_object(directory, objects):
    """Data the C references but does not define, taken from the retail member.

    Some members keep constant tables the C bodies only read (libcoexist.a
    coexist_scheme.o: 140 weak coex_schm_* phase tables in their own .rodata.*
    sections). The per-body verifier gives both copies zero tables; here the
    candidate links the retail sections themselves (objcopy -j), so both images
    read the same bytes. Only sections without relocations are taken."""
    directory = Path(directory)
    member = directory / "member.o"
    undefined = set()
    for obj in objects:
        with open(directory / obj, "rb") as stream:
            table = shared.ELFFile(stream).get_section_by_name(".symtab")
            undefined |= {s.name for s in table.iter_symbols() if s.name and s["st_shndx"] == "SHN_UNDEF"}
    for obj in objects:
        undefined -= defined_symbols(directory / obj, only_global=True)
    with open(member, "rb") as stream:
        elf = shared.ELFFile(stream)
        relocated = {elf.get_section(s["sh_info"]).name for s in elf.iter_sections() if s["sh_type"] == "SHT_RELA"}
        sections = sorted({elf.get_section(s["st_shndx"]).name for s in elf.get_section_by_name(".symtab").iter_symbols()
                           if s.name in undefined and s["st_info"]["type"] == "STT_OBJECT"
                           and s["st_shndx"] != "SHN_UNDEF" and isinstance(s["st_shndx"], int)
                           and not elf.get_section(s["st_shndx"])["sh_flags"] & 4}
                          - relocated)
    if not sections:
        return []
    subprocess.run([shared.tool("objcopy"), *[f"--only-section={n}" for n in sections], str(member),
                    str(directory / "retail_data.o")], check=True)
    return ["retail_data.o"]


def unstub_member_bodies(obj, names):
    """Member.keep_stubbed: make each named body of the retail member undefined and
    drop its .text section, as verify.build() does for the graded body's siblings
    (wave47), so both images call the family stub for it. The candidate leaves out
    its ledger source."""
    obj = Path(obj)
    image = bytearray(obj.read_bytes())
    remove = []
    with obj.open("rb") as stream:
        elf = shared.ELFFile(stream)
        symtab = elf.get_section_by_name(".symtab")
        for idx, sym in enumerate(symtab.iter_symbols()):
            if sym.name in names and sym["st_shndx"] != "SHN_UNDEF":
                remove.append(elf.get_section(sym["st_shndx"]).name)
                entry = sym.entry.copy()
                entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
    missing = set(names) - {n for n in names if any(r == ".text." + n for r in remove)}
    if missing:
        raise RuntimeError(f"keep_stubbed bodies not in the member: {sorted(missing)}")
    obj.write_bytes(image)
    subprocess.run([shared.tool("objcopy"), *(a for sec in sorted(set(remove)) for a in ("--remove-section", sec)),
                    str(obj)], check=True)


def defined_symbols(obj, only_global=False):
    with open(obj, "rb") as stream:
        elf = shared.ELFFile(stream)
        table = elf.get_section_by_name(".symtab")
        return {s.name for s in table.iter_symbols()
                if s.name and s["st_shndx"] != "SHN_UNDEF" and s["st_info"]["type"] in ("STT_FUNC", "STT_OBJECT", "STT_NOTYPE")
                and (not only_global or s["st_info"]["bind"] != "STB_LOCAL")}


def build_pair(cfg, directory, overrides=None, cache=None):
    """Write retail.elf (the whole member) and candidate.elf (all its C) into directory.
    cache: a directory of compiled objects keyed by source content (survivors.py
    rebuilds a member once per mutant and recompiles only the mutated body)."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    tool = shared.tool
    # verify.build() writes layout.ld, libc.o and extra.o for the family; we relink.
    V.build(directory, cfg.representative, None)
    arch = shared.sdk_archive().parents[4] / V.archive_for(cfg.member, cfg.family)[1]
    if cfg.linked_with:
        # Several members of one archive linked as one unit (libespnow.a: espnow.o's
        # API calls manatick.o's mt_* directly). `ld -r` keeps every input section,
        # so the retail side is still exactly the archive's bytes.
        parts = []
        for i, obj in enumerate(cfg.objects()):
            (directory / f"part_{i}.o").write_bytes(subprocess.check_output(["ar", "p", arch, obj]))
            parts.append(f"part_{i}.o")
        subprocess.run([tool("ld"), "-melf32lriscv", "-r", *parts, "-o", "member.o"], cwd=directory, check=True)
    else:
        (directory / "member.o").write_bytes(subprocess.check_output(["ar", "p", arch, cfg.member]))
    cfg.prepare(directory / "member.o", tool)
    callbacks = importlib.import_module(f"{cfg.family}_callbacks")
    stubbed = set(cfg.keep_stubbed)
    if stubbed:
        unstub_member_bodies(directory / "member.o", stubbed)
    own = defined_symbols(directory / "member.o")
    externals = (set(callbacks.CALLBACKS) - own) | (stubbed & set(callbacks.CALLBACKS))
    (directory / "seqcallbacks.S").write_text(callbacks.stub_asm(externals))
    subprocess.run([tool("gcc"), *CC[:2], "-c", "seqcallbacks.S", "-o", "seqcallbacks.o"], cwd=directory, check=True)
    support = ["seqcallbacks.o", *cfg.support]
    # Keep every global of the member (all are entry points); gc drops unused support code.
    keep = [f"--undefined={n}" for n in sorted(defined_symbols(directory / "member.o", only_global=True))]
    ld = [tool("ld"), "-melf32lriscv", "--no-relax", "--gc-sections", *keep, "-e", cfg.representative,
          "-T", "layout.ld"]
    subprocess.run([*ld, "-Map=retail.map", "member.o", *support, "-o", "retail.elf"], cwd=directory, check=True)
    sources = member_sources(cfg, overrides)
    extras = [(f"__extra_{i}", ROOT / path) for i, path in enumerate(cfg.extra_sources)]
    ordered = sorted(sources.items()) + extras
    objects = [f"c_{i:03d}.o" for i in range(len(ordered))]

    def compile_one(i):
        src = ordered[i][1]
        if cache:
            import hashlib
            key = Path(cache) / (hashlib.sha1(Path(src).read_bytes()).hexdigest() + ".o")
            if key.is_file():
                (directory / objects[i]).write_bytes(key.read_bytes())
                return
        result = subprocess.run([tool("gcc"), *CC, *cfg.compile_flags(directory),
                                 "-c", str(src), "-o", objects[i]], cwd=directory,
                                capture_output=True, text=True)
        if result.returncode:
            raise RuntimeError(f"compile {src}: {result.stderr[-2000:]}")
        if cache:
            Path(cache).mkdir(parents=True, exist_ok=True)
            # Atomic: parallel survivor/regression builds share the cache.
            tmp = key.with_suffix(f".{os.getpid()}.tmp")
            tmp.write_bytes((directory / objects[i]).read_bytes())
            os.replace(tmp, key)

    with concurrent.futures.thread.ThreadPoolExecutor(max_workers=min(16, os.cpu_count() or 4)) as pool:
        list(pool.map(compile_one, range(len(ordered))))
    extra_symbols = cfg.extra_symbols
    if extra_symbols == "auto":
        # Every global the extra (production data) sources define that the
        # per-body layout also PROVIDEs as a stand-in.
        extra_symbols = sorted(set().union(*(defined_symbols(directory / objects[i], only_global=True)
                                             for i in range(len(sources), len(ordered)))))
        text = (directory / "layout.ld").read_text()
        extra_symbols = [n for n in extra_symbols if f"PROVIDE({n} = " in text]
    if extra_symbols:
        # The per-body layout's PROVIDEs are still needed by a retail member
        # that imports a global supplied by another production object (Sta's
        # sta_rxcb). Remove them only after the retail link, so the candidate's
        # extra source owns every corresponding .data/.bss symbol.
        layout = directory / "layout.ld"
        lines = layout.read_text().splitlines(keepends=True)
        for symbol in extra_symbols:
            needle = f"PROVIDE({symbol} = "
            if not any(needle in line for line in lines):
                raise RuntimeError(f"layout has no stand-in for extra symbol {symbol}")
            lines = [line for line in lines if needle not in line]
        layout.write_text("".join(lines))
    shared_data = retail_data_object(directory, objects)
    result = subprocess.run([*ld, *objects, *shared_data, *support, "-o", "candidate.elf"], cwd=directory,
                            capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(f"link candidate: {result.stderr[-3000:]}")
    if hasattr(callbacks, "ARITY"):
        default = FAMILY_DEFAULT_ARITY.get(cfg.family, 2)
        names = sorted(stub_addresses(callbacks))
        ledger = ledger_arity(names) if cfg.arity_from_ledger else {}
        recorded = {n: ledger.get(n, callbacks.ARITY.get(n, default)) for n in names}
        retail = retail_arity(cfg, names, recorded) if cfg.arity_from_retail else {}
        (directory / "arity.json").write_text(json.dumps({"ledger": ledger, "retail": retail}, indent=0))
    return {"externals": sorted(externals), "bodies": sorted(sources),
            "extra_sources": [str(path.relative_to(ROOT)) for _, path in extras],
            "sources": {k: str(v.relative_to(ROOT)) if v.is_relative_to(ROOT) else str(v) for k, v in sources.items()}}


# ------------------------------------------------------------------------- arity

HELPERS = ROOT / "targets/esp32c3/baseline/main/rate_helpers"


def _registers(params):
    """Argument registers a C parameter list uses under ilp32 (None: variadic)."""
    params = params.strip()
    if params in ("", "void"):
        return 0
    count = 0
    for p in params.split(","):
        p = p.strip()
        if p == "...":
            return None
        wide = ("*" not in p) and any(t in p.split() for t in ("uint64_t", "int64_t", "double"))
        count += 2 if wide else 1
    return count


def header_arity():
    """True argument counts of the function-pointer tables the stubs stand in for:
    osi_slot_<off> from net80211/osi_funcs.h, bof_slot_<off> from pp/beacon_offset.h.
    The family ARITY tables default unknown slots to 2 registers and miscount some
    (wave42: bof_slot_0, sample_start(void), as 2; osi_slot_236 as 1 of 3), which
    records leftover registers of a short call (in a sequence those come from real
    sibling bodies and differ without meaning) or misses real arguments."""
    import re
    out = {}
    osi = (HELPERS / "net80211/osi_funcs.h").read_text()
    for m in re.finditer(r"\(\*\w+\)\((.*?)\);\s*/\* \+0x([0-9a-f]+)", osi):
        n = _registers(m.group(1))
        if n is not None:
            out[f"osi_slot_{int(m.group(2), 16)}"] = n
    bof = (HELPERS / "pp/beacon_offset.h").read_text()
    body = bof[bof.index("struct pm_beacon_offset_funcs {"):]
    body = body[:body.index("};")]
    for i, m in enumerate(re.finditer(r"\(\*\w+\)\((.*?)\);", body, re.S)):
        n = _registers(" ".join(m.group(1).split()))
        if n is not None:
            out[f"bof_slot_{4 * i}"] = n
    return out


# The count a family stub handler records when ARITY has no entry (ARITY.get(callback, N)).
FAMILY_DEFAULT_ARITY = dict.fromkeys(("wave30", "wave31", "wave39", "wave40", "wave41"), 4)


def phy_slot_callees():
    """{phyfun_slot_<off>: [retail callee, ...]} from phy/phy_funcs.h: the ROM routine
    in g_phyFuns_instance and the one phy_get_romfunc_addr stores there ("stores Y",
    or for "patched", libphy's routine of the same name). The analysis takes the
    larger count of the two (either may be installed, by ROM version)."""
    import re
    out = {}
    text = (HELPERS / "phy/phy_funcs.h").read_text()
    for m in re.finditer(r"phy_func_t \w+;\s*/\* 0x([0-9a-f]+) (?:ROM )?(\w+)([^*]*)\*/", text):
        rest = m.group(3)
        names = ["rom:" + m.group(2)]
        stored = re.search(r"stores (\w+)", rest)
        if stored:
            names.append(stored.group(1))
        elif "patched" in rest:
            # phy_get_romfunc_addr.c PATCH(slot, rom_X) stores libphy's rom_X there.
            names.append(m.group(2))
        out[f"phyfun_slot_{int(m.group(1), 16)}"] = names
    return out


def retail_arity(cfg, names, recorded):
    """{stub: registers} lowered to what the retail callee reads (argregs.py), for
    stubs whose real callee is found and analysed exactly. Only lowers: never more
    than the family records (recorded: {stub: count the family handler records})."""
    import argregs
    slots = phy_slot_callees() if cfg.family in ("wave43", "wave44") else {}
    out = {}
    for name in names:
        callees = slots.get(name, [name])
        got = [argregs.arity(c) for c in callees]
        if got and None not in got and max(got) < recorded.get(name, 8):
            out[name] = max(got)
    return out


def _rv32_view(text):
    """mutation_sweep.rv32_view, loaded by path (tools/ is not on sys.path here)."""
    global _MS
    if _MS is None:
        spec = importlib.util.spec_from_file_location("mutation_sweep_seqdiff", ROOT / "tools/mutation_sweep.py")
        _MS = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_MS)
    return _MS.rv32_view(text)


_MS = None


def ledger_arity(names):
    """Argument registers of stubbed externals that are themselves ledger bodies,
    from their C definitions (`uint32_t txcal_gain_check(void) {`). Each definition
    passed per-body grading against the retail body, so its parameter list is what
    the retail callee reads. A family ARITY that records more registers than this
    records leftovers that real siblings leave behind in a sequence (libphy.a
    phy_init.o bb_init calls txcal_gain_check and set_pbus_mem with whatever
    rf_cal_level_check left in a1: wave44 records 2 registers for both)."""
    import re
    entries = json.loads(LEDGER.read_text())["entries"]
    out = {}
    for name in names:
        entry = entries.get(name)
        if entry is None:
            continue
        path = ROOT / (entry.get("source") or f"targets/esp32c3/baseline/main/rate_helpers/{name}.c")
        if not path.is_file():
            continue
        # The C3 view: drop other targets' `#ifndef __riscv` branches first.
        text = re.sub(r"/\*.*?\*/|//[^\n]*", " ", _rv32_view(path.read_text())[0], flags=re.S)
        m = re.search(r"^[\w \t\*]*\b" + re.escape(name) + r"\s*\(([^)]*)\)\s*\{", text, re.M)
        if m:
            n = _registers(" ".join(m.group(1).split()))
            if n is not None:
                out[name] = n
    return out


# ------------------------------------------------------------------------- machine

class Image:
    """Symbols of one linked image, for entry lookup and pointer symbolization."""

    def __init__(self, path):
        with open(path, "rb") as stream:
            elf = shared.ELFFile(stream)
            table = elf.get_section_by_name(".symtab")
            self.functions = {}
            spans = []
            self.objects = {}
            for s in table.iter_symbols():
                kind = s["st_info"]["type"]
                if s["st_shndx"] == "SHN_UNDEF" or not s.name:
                    continue
                if kind == "STT_FUNC":
                    # Prefer a global definition when a local of the same name exists.
                    if s.name not in self.functions or s["st_info"]["bind"] == "STB_GLOBAL":
                        self.functions[s.name] = s["st_value"]
                    spans.append((s["st_value"], max(s["st_size"], 2), s.name))
                elif kind == "STT_OBJECT":
                    self.objects[s.name] = (s["st_value"], s["st_size"])
            spans.sort()
            self.starts = [a for a, _, _ in spans]
            self.spans = spans
            self.loaded = []
            for sec in elf.iter_sections():
                if sec["sh_flags"] & 2 and sec["sh_size"]:
                    self.loaded.append((sec["sh_addr"], sec["sh_addr"] + sec["sh_size"], sec.name))

    def function_at(self, value):
        i = bisect.bisect_right(self.starts, value) - 1
        if i >= 0:
            start, size, name = self.spans[i]
            if start <= value < start + size:
                return name, value - start
        return None

    def in_image(self, value):
        return any(lo <= value < hi for lo, hi, name in self.loaded
                   if not (ARENA <= lo < ARENA + ARENA_BYTES))


def stub_addresses(callbacks):
    """{stub name: address}: ADDR_MAP, or CALLBACK_ADDRS in older families (wave27)."""
    table = getattr(callbacks, "ADDR_MAP", None) or getattr(callbacks, "CALLBACK_ADDRS", None)
    if table is None:
        table = {n: callbacks.CALLBACK_BASE + callbacks.STUB_STRIDE * i for i, n in enumerate(callbacks.CALLBACKS)}
    return table


class SeqMachine(V.Machine):
    def __init__(self, elf, cfg, callbacks):
        self.cfg = cfg
        hook = getattr(V.Machine, f"{cfg.family}_callback", None)
        if hook is not None and type(cfg).after_stub is not MEMBERS.Member.after_stub:
            # Member.after_stub models world a stub stands for (a flag the member sets
            # through one external and reads back through another). It runs after the
            # family handler, which still records the call. Bound on the instance
            # before the family's hooks are added, in this process only.
            def wrapped(callback, cpu, address, size, user_data, base=hook):
                args = tuple(cpu.reg_read(rv.UC_RISCV_REG_A0 + i) for i in range(8))
                base(self, callback, cpu, address, size, user_data)
                cfg.after_stub(self, callback, cpu, args)
            setattr(self, f"{cfg.family}_callback", wrapped)
        super().__init__(Path(elf), cfg.representative)
        self.image = Image(elf)
        self.stub_names = {a: n for n, a in stub_addresses(callbacks).items()}
        self.ret_by_cb = None
        self.deep = []
        # The family handler records ARITY[name] argument registers per stub call. In this
        # process only (the per-body verifier is untouched) use the true counts.
        # Older families (wave27) record arguments per stub inline and have no ARITY.
        # Precedence, lowest first: the family's count; the C definition of a stub
        # that is a ledger body; the retail callee's own register reads (argregs.py,
        # exact analyses only, lowering only); the osi/bof table headers; the
        # member's argued corrections. build_pair computes them once (arity.json).
        if hasattr(callbacks, "ARITY"):
            table = Path(elf).parent / "arity.json"
            computed = json.loads(table.read_text()) if table.is_file() else {}
            callbacks.ARITY.update(computed.get("ledger", {}))
            callbacks.ARITY.update(computed.get("retail", {}))
            if cfg.arity_from_headers:
                callbacks.ARITY.update({k: v for k, v in header_arity().items() if k in self.stub_names.values()})
            callbacks.ARITY.update(cfg.arity)

    def enable_deep(self, names):
        """Diagnosis: record every entry into a member body (name, a0..a3) in order,
        so the first nested call whose arguments differ locates a divergence."""
        for name in names:
            addr = self.image.functions.get(name)
            if addr is not None:
                self.cpu.hook_add(uc.UC_HOOK_CODE, lambda cpu, a, size, n: self.deep.append(
                    (n, *(cpu.reg_read(rv.UC_RISCV_REG_A0 + i) for i in range(4)),
                     ("ra", cpu.reg_read(rv.UC_RISCV_REG_RA)))), begin=addr, end=addr, user_data=name)

    def symbolize(self, value):
        """A code or rodata address as a name (or string). Used only to compare two raw
        values that differ: equal raw values are always equal (a constant such as
        0x10001 must not become two different 'pointers')."""
        if not isinstance(value, int) or value < shared.CODE:
            return value
        if STACK <= value < STACK + 0x4000:
            # A pointer into the calling body's own frame (an out-parameter or a local
            # passed by address): the two images lay their frames out differently, as
            # wave41's handler records 'SP' for any stack address.
            return "&stack"
        if value in self.stub_names:
            return "&stub:" + self.stub_names[value]
        if self.image.in_image(value):
            hit = self.image.function_at(value)
            if hit:
                return f"&{hit[0]}+{hit[1]:#x}"
            return "str:" + self.c_string(value, 64)
        return value

    def load(self, memory, name=None):
        # The family's MMIO fill is keyed on the graded body (wave43/44 mmio_fill:
        # UNIFORM_MMIO_TARGETS, MMIO_SEED_REGS), i.e. the initial case's entry. It
        # used to see the last entry of the previous sequence still in self.name,
        # so a sequence's starting world depended on the one before it (phy_hw_freq,
        # phy_reg: divergences that did not reproduce alone).
        if name is not None:
            self.name = name
        self.cpu.mem_write(ARENA, memory)
        self.cfg.world_fill(self, memory)

    def arena(self):
        return bytes(self.cpu.mem_read(ARENA, ARENA_BYTES))

    def outside(self, names):
        """Member data placed outside the arena (by name), for comparison."""
        out = {}
        for name in names:
            addr, size = self.image.objects[name]
            out[name] = bytes(self.cpu.mem_read(addr, size))
        return out

    def call(self, name, args, index):
        cpu = self.cpu
        entry = self.image.functions.get(name)
        if entry is None:
            raise KeyError(f"{name} not in image")
        regs = [((0x9158ca1d * i) ^ (index * 0x9137)) & 0xffffffff for i in range(32)]
        regs[1] = STOP
        regs[2] = INITIAL_SP
        regs[10:10 + min(len(args), 8)] = args[:8]
        for i in range(1, 32):
            cpu.reg_write(rv.UC_RISCV_REG_X0 + i, regs[i])
        cpu.mem_write(STACK, bytes([index & 255]) * 0x4000)
        for slot, value in enumerate(args[8:]):
            cpu.mem_write(INITIAL_SP + 4 * slot, (value & 0xffffffff).to_bytes(4, "little"))
        self.band_calls.clear()
        self.log_sites.clear()
        self.deep.clear()
        # Stub handlers that branch on the graded body (wave27 wpa_cb_1/2 and
        # ieee80211_getmgtframe, wave39 FTM_T1T4_FULL_TARGETS, wave43 per-name
        # register sequences) see the entry being called, as in per-body grading.
        self.name = name
        try:
            cpu.emu_start(entry, STOP, count=500000)
        except uc.UcError as exc:
            raise CallFault(f"{exc} at pc={cpu.reg_read(rv.UC_RISCV_REG_PC):#x}")
        if cpu.reg_read(rv.UC_RISCV_REG_PC) != STOP:
            raise CallFault("did not return within the instruction bound")
        spoiled = [i for i in PRESERVED if cpu.reg_read(rv.UC_RISCV_REG_X0 + i) != regs[i]]
        if spoiled:
            raise CallFault(f"clobbered preserved registers {spoiled}")
        value = None if TARGETS.get(name, (None, "void"))[1] == "void" else cpu.reg_read(rv.UC_RISCV_REG_A0)
        return value, tuple(self.band_calls)


# ------------------------------------------------------------------ case material

def entry_material(cfg):
    """{entry: [(args, arena bytes), ...]}: every per-body case of each entry point
    (generic and searched), exactly as the per-body verifier builds them."""
    out = {}
    for name in cfg.entries():
        got = [(tuple(cfg.entry_args.get(name, args)), bytes(memory))
               for args, memory in target_cases(name, ARENA, V.NVS, V.IC, V.case)]
        if got:
            out[name] = got
    for name, cases in cfg.sequence_cases(out).items():
        out.setdefault(name, []).extend(cases)
    return cfg.material(out)


def layout_ranges(cfg, directory, image):
    """(regions, state ranges, input ranges) for a member.

    With cfg.auto_state, the member's own writable sections (.bss/.data/.dram1/...,
    read from member.o and placed by the retail link map) are state; so are
    cfg.state_ranges (world the member owns, e.g. an instance array its init
    points at). Every other arena byte is a per-call input: each step writes it
    from the drawn case, exactly as per-body grading does. Both images see the
    same inputs, so this never makes a divergence; it only decides what persists.
    Otherwise the hand-written cfg.input_ranges / cfg.regions / cfg.state_labels
    are used as they are (pm, lmac)."""
    regions = list(cfg.regions)
    if not getattr(cfg, "auto_state", False):
        state = [(lo, hi) for lo, hi, label in regions if label in cfg.state_labels]
        return regions, state, list(cfg.input_ranges)
    state = []
    names = {}
    for name, (addr, size) in image.objects.items():
        names.setdefault(addr, name)
    writable = writable_sections(Path(directory) / "member.o")
    for sec, addr, size in map_sections(Path(directory) / "retail.map"):
        if sec not in writable or not (ARENA <= addr < ARENA + ARENA_BYTES):
            continue
        lo = addr - ARENA
        hi = min(lo + size, ARENA_BYTES)
        label = names.get(addr) or sec
        regions.insert(0, (lo, hi, label))
        state.append((lo, hi))
    for lo, hi, label in cfg.state_ranges:
        regions.insert(0, (lo, hi, label))
        state.append((lo, hi))
    keep = sorted(state + [tuple(r) for r in cfg.persist_ranges])
    inputs, at = [], 0
    for lo, hi in keep:
        if lo > at:
            inputs.append((at, lo))
        at = max(at, hi)
    if at < ARENA_BYTES:
        inputs.append((at, ARENA_BYTES))
    return regions, sorted(state), inputs


def region_of(regions, offset):
    for lo, hi, label in regions:
        if lo <= offset < hi:
            return f"{label}+{offset - lo:#x}"
    return f"arena+{offset:#x}"


# ------------------------------------------------------------------------ running

class Harness:
    def __init__(self, cfg, directory, overrides=None, build=True):
        self.cfg = cfg
        self.directory = Path(directory)
        self.build = build_pair(cfg, self.directory, overrides) if build else None
        callbacks = importlib.import_module(f"{cfg.family}_callbacks")
        cfg.setup_callbacks(callbacks)
        self.retail = SeqMachine(self.directory / "retail.elf", cfg, callbacks)
        self.candidate = SeqMachine(self.directory / "candidate.elf", cfg, callbacks)
        self.material = entry_material(cfg)
        # Sequence-only inputs (Member.sequence_cases) follow each entry's per-body
        # cases, so per-body case indices keep their meaning; "entry[seq]" draws them.
        self.seq_base = {n: len(c) for n, c in self.material.items()}
        for n, extra in cfg.sequence_cases(self.material).items():
            self.seq_base.setdefault(n, 0)
            self.material.setdefault(n, []).extend(extra)
        missing = [n for n in self.material if n not in self.retail.image.functions
                   or n not in self.candidate.image.functions]
        for n in missing:
            del self.material[n]
        self.names = sorted(self.material)
        self.outside = [n for n, (a, s) in self.retail.image.objects.items()
                        if n in self.candidate.image.objects and cfg.member_data(n)
                        and not (ARENA <= a < ARENA + ARENA_BYTES) and s]
        self.regions, self.state, self.input_ranges = layout_ranges(cfg, self.directory, self.retail.image)
        self.world = tuple(cfg.world_writes())
        self.defaults = tuple(cfg.default_writes())
        self.fill = cfg.case_fill() if self.defaults else None
        self.world_ranges = cfg.world_ranges
        if self.world_ranges is None:
            # Every mapped region outside the code, the arena and the stack.
            skip = lambda lo, hi: (lo <= ARENA < hi or lo <= STACK < hi or lo <= shared.CODE < hi
                                   or lo <= STOP < hi)
            self.world_ranges = tuple((lo, hi + 1 - lo) for lo, hi, _ in self.retail.cpu.mem_regions()
                                      if not skip(lo, hi + 1))
        # The world as the machines start, restored before every sequence: a region the
        # family fill does not rewrite (wave43/44's 0x3fc00000 block, or every region of a
        # family without a fill) must not carry one sequence's writes into the next, or
        # a reproducer stops reproducing when it is replayed alone.
        # Member data outside the arena (self.outside) is restored too.
        self.world0 = (self.snapshot(self.retail), self.snapshot(self.candidate))

    def random_sequence(self, rng, length, initial=None):
        """initial: draw the starting state only from this entry's cases (else any)."""
        init = self.initial_choice(rng, initial)
        names = self.names
        if rng.random() < 0.5:
            # Swarm testing: half the sequences draw from a random small subset of entry
            # points, so long chains of a few related calls (configure, init, start,
            # set_state, timeout, stop) occur far more often than under one global mix.
            pool = sorted(set(rng.choices(names, [self.cfg.weights.get(n, 1) for n in names],
                                          k=rng.randint(3, 16))))
            names = pool
        weights = [self.cfg.weights.get(n, 1) for n in names]
        steps = []
        for _ in range(length):
            name = rng.choices(names, weights)[0]
            steps.append((name, rng.randrange(len(self.material[name]))))
        return {"initial": init, "steps": steps}

    def case_choices(self, spec):
        """(entry, [case indices]) for a grammar item: "name", or "name[a0=1,a2=0x64]"
        to draw only cases whose argument registers match. "name[case=2|5]" names the
        per-body case indices directly, for entries (void or argument-less ones such as
        wifi_softap_start) whose cases differ only in the world they write. "seq" among
        the conditions draws only the member's sequence_cases."""
        import re
        m = re.match(r"^([\w.]+)(?:\[(.*)\])?$", spec)
        name, cond = m.group(1), m.group(2)
        cases = self.material.get(name)
        if not cases:
            return name, []
        idx = list(range(len(cases)))
        if cond:
            terms = [c.strip() for c in cond.split(",")]
            if "seq" in terms:
                terms.remove("seq")
                idx = [i for i in idx if i >= self.seq_base.get(name, 0)]
            pairs = [tuple(t.strip() for t in c.split("=")) for c in terms]
            for k, v in pairs:
                if k == "case":
                    keep = {int(x, 0) for x in v.split("|")}
                    idx = [i for i in idx if i in keep]
            want = {int(k[1:]): int(v, 0) for k, v in pairs if k != "case"}
            idx = [i for i in idx if all(len(cases[i][0]) > r and cases[i][0][r] == v for r, v in want.items())]
        return name, idx

    def initial_choice(self, rng, initial=None):
        """Choose an initial case. Configs and --initial may use the same
        entry[aN=value] selector syntax as grammar items."""
        spec = initial or self.cfg.initial or rng.choice(self.names)
        name, idx = self.case_choices(spec)
        if not idx:
            raise ValueError(f"initial selector has no cases: {spec}")
        return name, rng.choice(idx)

    def grammar_sequence(self, rng, initial=None, noise=0.25, hi=50):
        """A sequence from one of the member's lifecycle grammars (Member.grammar):
        each scenario is a list of phases (items, lo, hi); a phase makes lo..hi calls,
        each an item drawn at random, each with a random matching case. Between calls,
        with probability noise, one or two random weighted member calls are mixed in.
        The whole scenario repeats 1..repeat times (a stop then a start again is where
        a missed reset shows)."""
        name, spec = rng.choice(sorted(self.cfg.grammar.items()))
        phases, repeat = spec if isinstance(spec, tuple) and len(spec) == 2 and isinstance(spec[1], int) else (spec, 1)
        init = self.initial_choice(rng, initial)
        names = self.names
        weights = [self.cfg.weights.get(n, 1) for n in names]
        steps = []
        for _ in range(rng.randint(1, repeat)):
            for items, lo, hi_ in phases:
                for _ in range(rng.randint(lo, hi_)):
                    entry, idx = self.case_choices(rng.choice(items))
                    if idx:
                        steps.append((entry, rng.choice(idx)))
                    if rng.random() < noise:
                        for _ in range(rng.randint(1, 2)):
                            n = rng.choices(names, weights)[0]
                            steps.append((n, rng.randrange(len(self.material[n]))))
        return {"initial": init, "steps": steps[:max(hi, 1)], "grammar": name}

    def same(self, a, b):
        """Equal raw, or both the same code/rodata symbol in their own image."""
        if a == b:
            return True
        if isinstance(a, int) and isinstance(b, int):
            sa, sb = self.retail.symbolize(a), self.candidate.symbolize(b)
            return isinstance(sa, str) and sa == sb
        if isinstance(a, tuple) and isinstance(b, tuple):
            return len(a) == len(b) and all(self.same(x, y) for x, y in zip(a, b))
        return False

    def arena_diff(self, left, right):
        """Differing arena words that are not the same symbol in both images."""
        if left == right:
            return []
        out = []
        for off in range(0, ARENA_BYTES, 4):
            a, b = left[off:off + 4], right[off:off + 4]
            if a == b:
                continue
            va, vb = int.from_bytes(a, "little"), int.from_bytes(b, "little")
            sa, sb = self.retail.symbolize(va), self.candidate.symbolize(vb)
            if isinstance(sa, str) and sa == sb:
                continue
            out.append({"at": region_of(self.regions, off), "offset": off,
                        "retail": a.hex(), "candidate": b.hex()})
        return out

    def same_words(self, left, right):
        """Equal byte strings word by word, a differing word only when it is the
        same code/rodata symbol in both images (member .data holding a string or
        function pointer: libcoexist_reversion_git)."""
        if len(left) != len(right):
            return False
        for off in range(0, len(left), 4):
            a, b = left[off:off + 4], right[off:off + 4]
            if a == b:
                continue
            if len(a) < 4 or not self.same(int.from_bytes(a, "little"), int.from_bytes(b, "little")):
                return False
        return True

    def snapshot(self, machine):
        out = [(ARENA, machine.arena())]
        for addr, size in self.world_ranges:
            out.append((addr, bytes(machine.cpu.mem_read(addr, size))))
        for name in self.outside:
            addr, size = machine.image.objects[name]
            out.append((addr, bytes(machine.cpu.mem_read(addr, size))))
        # Stub-handler state kept on the machine (wave48's bump allocator _w48_bump,
        # wave52's _w52_mmio_rd): part of the world, undone and reset with it.
        import copy
        out.append(("py", {k: copy.deepcopy(v) for k, v in vars(machine).items() if k.startswith("_w")}))
        return out

    @staticmethod
    def restore(machine, snap):
        for addr, data in snap:
            if addr == "py":
                for k in [k for k in vars(machine) if k.startswith("_w") and k not in data]:
                    delattr(machine, k)
                for k, v in data.items():
                    import copy
                    setattr(machine, k, copy.deepcopy(v))
                continue
            machine.cpu.mem_write(addr, data)

    def run(self, seq, observe=None):
        """Run one sequence on both copies.

        A step on which *retail* faults (an assert hang, an unmapped access: the state
        the sequence built is outside this body's fixture domain) is undone on both
        copies and skipped. A candidate fault where retail returns is a divergence.
        A step where only the return register differs (trace, arena and member data
        equal) is recorded as 'return_only' and the sequence goes on: see README."""
        name0, idx0 = seq["initial"]
        memory = self.material[name0][idx0][1]
        self.restore(self.retail, self.world0[0])
        self.restore(self.candidate, self.world0[1])
        self.retail.load(memory, name0)
        self.candidate.load(memory, name0)
        if self.cfg.initial_state_from_image:
            # The initial case supplies the external world and argument buffers,
            # but the member itself starts as the linker initialized it. This is
            # config-scoped because some older campaigns deliberately select a
            # prepared per-body state as their sequence preimage.
            for machine, snap in ((self.retail, self.world0[0]),
                                  (self.candidate, self.world0[1])):
                arena0 = next(data for addr, data in snap if addr == ARENA)
                for lo, hi in self.state:
                    machine.cpu.mem_write(ARENA + lo, arena0[lo:hi])
        result = {"calls": 0, "skipped": [], "divergence": None, "return_only": None}
        for step, (name, idx) in enumerate(seq["steps"]):
            args, case_memory = self.material[name][idx]
            for lo, hi in self.input_ranges:
                self.retail.cpu.mem_write(ARENA + lo, case_memory[lo:hi])
                self.candidate.cpu.mem_write(ARENA + lo, case_memory[lo:hi])
            for off, data in self.cfg.step_writes(name, case_memory):
                self.retail.cpu.mem_write(ARENA + off, data)
                self.candidate.cpu.mem_write(ARENA + off, data)
            for off, data in self.defaults:
                # Only where the drawn case left the family's base fill there: the
                # case did not model that location, so a valid default stands in.
                if case_memory[off:off + len(data)] == self.fill[off:off + len(data)]:
                    self.retail.cpu.mem_write(ARENA + off, data)
                    self.candidate.cpu.mem_write(ARENA + off, data)
            for off, data, *unless in self.world:
                if unless and name in unless[0]:
                    continue  # this entry's own cases model that world
                self.retail.cpu.mem_write(ARENA + off, data)
                self.candidate.cpu.mem_write(ARENA + off, data)
            before = (self.snapshot(self.retail), self.snapshot(self.candidate))
            try:
                expected = self.retail.call(name, args, step)
            except CallFault as exc:
                self.restore(self.retail, before[0])
                self.restore(self.candidate, before[1])
                result["skipped"].append({"step": step, "entry": name, "error": str(exc)})
                continue
            try:
                observed = self.candidate.call(name, args, step)
            except CallFault as exc:
                result["divergence"] = {"step": step, "entry": name, "kind": "candidate_fault",
                                        "error": str(exc)}
                return result
            result["calls"] += 1
            problems = {}
            # A member that classifies trace values against each side's own image
            # (MeshMember: only real image addresses become "RODATA") opts in with
            # normalize_trace_on(machine, calls); every other member keeps normalize_trace.
            on_image = getattr(self.cfg, "normalize_trace_on", None)
            if on_image is not None:
                expected_trace = on_image(self.retail, expected[1])
                observed_trace = on_image(self.candidate, observed[1])
            else:
                expected_trace = self.cfg.normalize_trace(expected[1])
                observed_trace = self.cfg.normalize_trace(observed[1])
            if not self.same(expected_trace, observed_trace):
                problems["trace"] = trace_diff(expected_trace, observed_trace, self.same)
            diff = self.arena_diff(self.retail.arena(), self.candidate.arena())
            if diff:
                problems["arena"] = diff[:12]
                problems["arena_words"] = len(diff)
            if self.outside:
                lo, ro = self.retail.outside(self.outside), self.candidate.outside(self.outside)
                bad = [n for n in self.outside if lo[n] != ro[n] and not self.same_words(lo[n], ro[n])]
                if bad:
                    problems["member_data"] = {n: {"retail": lo[n].hex(), "candidate": ro[n].hex()} for n in bad}
            for label, address, size in self.cfg.compare_ranges:
                left = bytes(self.retail.cpu.mem_read(address, size))
                right = bytes(self.candidate.cpu.mem_read(address, size))
                if left != right:
                    problems.setdefault("world", {})[label] = {"retail": left.hex(), "candidate": right.hex()}
            returns = self.same(expected[0], observed[0])
            if not returns:
                problems["return"] = {"retail": expected[0], "candidate": observed[0]}
            if problems and (self.retail.deep or self.candidate.deep):
                problems["nested"] = nested_diff(self.retail, self.candidate, self.same)
            if list(problems) in (["return"], ["return", "nested"]):
                if result["return_only"] is None:
                    result["return_only"] = {"step": step, "entry": name, "kind": "return_only", **problems}
                continue
            if problems:
                result["divergence"] = {"step": step, "entry": name, "kind": "+".join(sorted(problems)), **problems}
                return result
            if observe is not None:
                observe(step, self.retail)
        return result

    def diverges(self, seq, soft=False, entry=None):
        got = self.run(seq)["return_only" if soft else "divergence"]
        return got is not None and (entry is None or got["entry"] == entry)

    def shrink(self, seq, soft=False, initial=None):
        """ddmin over the steps, then simplify case indices and the initial state.
        The reduced sequence must still diverge (the same way: hard or return-only)
        at the same entry point."""
        key = "return_only" if soft else "divergence"
        steps = list(seq["steps"])
        init = seq["initial"]
        first = self.run({"initial": init, "steps": steps})[key]
        if first is None:
            # The campaign's run diverged but a fresh run of the same sequence does
            # not: state outside the snapshot leaked from an earlier sequence (a
            # harness bug). Keep the sequence unshrunk and say so.
            return {"initial": init, "steps": steps,
                    "divergence": {"entry": None, "kind": "not_reproducible", "unstable_shrink": True}}
        entry = first["entry"]
        steps = steps[:first["step"] + 1]  # nothing after the first divergent call matters
        test = lambda s, i=None: bool(s) and self.diverges({"initial": i or init, "steps": s}, soft, entry)
        n = 2
        while len(steps) >= 2:
            chunk = max(1, len(steps) // n)
            reduced = False
            for start in range(0, len(steps), chunk):
                trial = steps[:start] + steps[start + chunk:]
                if test(trial):
                    steps, n, reduced = trial, max(n - 1, 2), True
                    break
            if not reduced:
                if chunk == 1:
                    break
                n = min(n * 2, len(steps))
        for i, (name, idx) in enumerate(steps):
            for j in range(idx):
                trial = steps[:i] + [(name, j)] + steps[i + 1:]
                if test(trial):
                    steps = trial
                    break
        for name in ([initial] if initial else self.names):
            for j in range(len(self.material[name])):
                cand = (name, j)
                if cand < init and test(steps, cand):
                    init = cand
                    break
        out = {"initial": init, "steps": steps}
        out["divergence"] = self.run(out)[key]
        if out["divergence"] is None:
            # A reduction that does not reproduce on its own means state leaked between
            # runs (a harness bug); keep the unshrunk form and say so.
            original = {"initial": seq["initial"], "steps": list(seq["steps"])[:first["step"] + 1]}
            return {**original, "divergence": {**first, "unstable_shrink": True}}
        return out


def nested_diff(retail, candidate, same):
    """The first nested member-body entry whose name or arguments differ, with context.
    Return addresses are shown symbolized and not compared."""
    left, right = retail.deep, candidate.deep
    strip = lambda e: e[:-1]
    i = 0
    while i < min(len(left), len(right)) and same(strip(left[i]), strip(right[i])):
        i += 1
    show = lambda m, e: [e[0], *[hex(v) for v in e[1:-1]], "from " + str(m.symbolize(e[-1][1]))]
    return {"first_difference": i, "before": [show(retail, e) for e in left[max(0, i - 3):i]],
            "retail": [show(retail, e) for e in left[i:i + 3]],
            "candidate": [show(candidate, e) for e in right[i:i + 3]]}


def trace_diff(left, right, same):
    i = 0
    while i < min(len(left), len(right)) and same(left[i], right[i]):
        i += 1
    return {"first_difference": i, "retail": [list(map(str, c)) if isinstance(c, tuple) else str(c) for c in left[i:i + 4]],
            "candidate": [list(map(str, c)) if isinstance(c, tuple) else str(c) for c in right[i:i + 4]],
            "retail_len": len(left), "candidate_len": len(right)}


def describe(h, seq):
    """A reproducer in readable form: entry, args, the inputs the step wrote."""
    name0, idx0 = seq["initial"]
    out = {"initial_state": f"{name0} case {idx0}", "calls": []}
    for name, idx in seq["steps"]:
        args = h.material[name][idx][0]
        out["calls"].append({"entry": name, "case": idx, "args": [hex(a) for a in args]})
    return out


# ------------------------------------------------------------------- campaigning

def _worker(job):
    member, seed, count, lo, hi, build_dir, initial, grammar, noise = job
    h = Harness(MEMBERS.get(member), build_dir, build=False)
    return campaign(h, seed, count, lo, hi, initial=initial, grammar=grammar, noise=noise)


def campaign(h, seed, count, lo=1, hi=50, shrink_limit=8, initial=None, grammar=0.0, noise=0.25):
    """count sequences. Half are fresh random sequences; half extend a prefix from a
    corpus of sequences that first reached a new member-state feature (a state byte
    becoming nonzero or zero again, on retail), so deep chains (configure, init,
    start, sleep, beacon loss, stop) are reached without hand-written scenarios."""
    stats = {"sequences": 0, "calls": 0, "skipped_steps": 0, "divergent": 0, "return_only": 0,
             "per_entry_calls": {}, "skipped_entries": {}, "skip_samples": {}, "divergences": [],
             "return_only_cases": [], "corpus": 0, "features": 0}
    seen = set()
    features = set()
    corpus = []
    state = h.state
    for k in range(count):
        rng = random.Random(f"{seed}:{k}")
        if h.cfg.grammar and rng.random() < grammar:
            seq = h.grammar_sequence(rng, initial, noise, hi)
            stats["grammar_sequences"] = stats.get("grammar_sequences", 0) + 1
        else:
            seq = h.random_sequence(rng, rng.randint(lo, hi), initial)
        if corpus and "grammar" not in seq and rng.random() < 0.5:
            base = rng.choice(corpus)
            keep = rng.randint(1, len(base["steps"]))
            seq = {"initial": base["initial"], "steps": base["steps"][:keep] + seq["steps"][:max(1, hi - keep)]}
        new = []

        def observe(step, machine, seq=seq, new=new):
            arena = machine.arena()
            for lo_, hi_ in state:
                for off in range(lo_, hi_):
                    f = (off, arena[off] != 0)
                    if f not in features:
                        features.add(f)
                        new.append(step)
        res = h.run(seq, observe)
        if new:
            corpus.append({"initial": seq["initial"], "steps": seq["steps"][:max(new) + 1]})
        stats["sequences"] += 1
        stats["calls"] += res["calls"]
        skipped = {s["step"] for s in res["skipped"]}
        end = res["divergence"]["step"] + 1 if res["divergence"] else len(seq["steps"])
        for i, (name, _) in enumerate(seq["steps"][:end]):
            if i not in skipped:
                stats["per_entry_calls"][name] = stats["per_entry_calls"].get(name, 0) + 1
        for s in res["skipped"]:
            stats["skipped_steps"] += 1
            stats["skipped_entries"][s["entry"]] = stats["skipped_entries"].get(s["entry"], 0) + 1
            stats["skip_samples"].setdefault(s["entry"], s["error"])
        for kind, flag, bucket in (("divergence", False, "divergences"), ("return_only", True, "return_only_cases")):
            d = res[kind]
            if not d:
                continue
            stats["divergent" if not flag else "return_only"] += 1
            key = (kind, d["entry"], d["kind"])
            if key in seen or len(seen) >= shrink_limit:
                continue
            seen.add(key)
            small = h.shrink(seq, soft=flag, initial=initial)
            stats[bucket].append({"seed": f"{seed}:{k}", "original_length": len(seq["steps"]),
                                  "source": "grammar:" + seq["grammar"] if "grammar" in seq else "random",
                                  "minimal": {"initial": list(small["initial"]),
                                              "steps": [list(s) for s in small["steps"]]},
                                  "readable": describe(h, small),
                                  "divergence": small["divergence"]})
    stats["corpus"] = len(corpus)
    stats["features"] = len(features)
    stats["state_regions"] = [f"{label} [{lo:#x},{hi:#x})" for lo, hi, label in h.regions if (lo, hi) in h.state]
    stats["input_ranges"] = [f"[{lo:#x},{hi:#x})" for lo, hi in h.input_ranges]
    return stats


def merge_stats(parts):
    out = {"sequences": 0, "calls": 0, "skipped_steps": 0, "divergent": 0, "return_only": 0,
           "per_entry_calls": {}, "skipped_entries": {}, "skip_samples": {}, "divergences": [],
           "return_only_cases": []}
    seen = set()
    for p in parts:
        for k in ("sequences", "calls", "skipped_steps", "divergent", "return_only"):
            out[k] += p[k]
        out["grammar_sequences"] = out.get("grammar_sequences", 0) + p.get("grammar_sequences", 0)
        out["corpus"] = out.get("corpus", 0) + p["corpus"]
        out["features_max"] = max(out.get("features_max", 0), p["features"])
        for k in ("per_entry_calls", "skipped_entries"):
            for n, c in p[k].items():
                out[k][n] = out[k].get(n, 0) + c
        for k in ("state_regions", "input_ranges"):
            out.setdefault(k, p.get(k))
        for n, e in p["skip_samples"].items():
            out["skip_samples"].setdefault(n, e)
        for bucket in ("divergences", "return_only_cases"):
            for d in p[bucket]:
                key = (bucket, d["divergence"]["entry"], d["divergence"]["kind"])
                if key not in seen:
                    seen.add(key)
                    out[bucket].append(d)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("member", choices=MEMBERS.names())
    ap.add_argument("--sequences", type=int, default=1000)
    ap.add_argument("--seed", default="0")
    ap.add_argument("--min-length", type=int, default=1)
    ap.add_argument("--max-length", type=int, default=50)
    ap.add_argument("-j", "--jobs", type=int, default=int(os.environ.get("TESTQ_JOBS", "1")))
    ap.add_argument("--source", action="append", default=[], metavar="BODY=FILE.c",
                    help="replace one body's ledger source (e.g. an injected mutant)")
    ap.add_argument("--initial", metavar="ENTRY", help="draw initial states only from this entry's cases")
    ap.add_argument("--grammar", type=float, default=0.0, metavar="F",
                    help="fraction of sequences drawn from the member's lifecycle grammar (1 = grammar mode)")
    ap.add_argument("--noise", type=float, default=0.25,
                    help="grammar mode: chance of mixing random member calls in after each grammar call")
    ap.add_argument("--replay", help="JSON file with {initial, steps}: run it and print the result")
    ap.add_argument("--report")
    ap.add_argument("--keep", metavar="DIR", help="build in DIR and keep it (retail.elf, candidate.elf, retail.map)")
    a = ap.parse_args()
    overrides = dict(s.split("=", 1) for s in a.source)
    cfg = MEMBERS.get(a.member)
    start = time.monotonic()
    import contextlib
    def workdir():
        if a.keep:
            Path(a.keep).mkdir(parents=True, exist_ok=True)
            return contextlib.nullcontext(str(Path(a.keep).resolve()))
        return tempfile.TemporaryDirectory(prefix="seqdiff-")
    if a.replay:
        with workdir() as tmp:
            h = Harness(cfg, tmp, overrides)
            for m in (h.retail, h.candidate):
                m.enable_deep(h.build["bodies"])
            seq = json.loads(Path(a.replay).read_text())
            seq = {"initial": tuple(seq["initial"]), "steps": [tuple(s) for s in seq["steps"]]}
            print(json.dumps({"readable": describe(h, seq), **h.run(seq)}, indent=1, default=str))
        return 0
    jobs = max(1, a.jobs)
    per = [a.sequences // jobs + (1 if i < a.sequences % jobs else 0) for i in range(jobs)]
    with workdir() as tmp:
        build = build_pair(cfg, tmp, overrides)
        if a.grammar and not cfg.grammar:
            raise SystemExit(f"{a.member} has no lifecycle grammar (members.py)")
        work = [(a.member, f"{a.seed}.{i}", n, a.min_length, a.max_length, tmp, a.initial, a.grammar, a.noise)
                for i, n in enumerate(per) if n]
        if jobs == 1:
            parts = [_worker(w) for w in work]
        else:
            with multiprocessing.get_context("fork").Pool(jobs) as pool:
                parts = pool.map(_worker, work)
    stats = merge_stats(parts)
    report = {"member": cfg.label(), "family": cfg.family, "seed": a.seed,
              "grammar": a.grammar, "noise": a.noise if a.grammar else None, "initial": a.initial,
              "lengths": [a.min_length, a.max_length], "overrides": overrides,
              "bodies_linked": len(build["bodies"]), "externals_stubbed": len(build["externals"]),
              "seconds": round(time.monotonic() - start, 1), **stats}
    text = json.dumps(report, indent=1, default=str)
    if a.report:
        Path(a.report).parent.mkdir(parents=True, exist_ok=True)
        Path(a.report).write_text(text + "\n")
    print(json.dumps({k: report[k] for k in ("member", "sequences", "calls", "skipped_steps", "divergent",
                                             "return_only", "seconds")}))
    for d in report["divergences"] + report["return_only_cases"]:
        print(json.dumps({"minimal": d["readable"], "divergence": d["divergence"]}, default=str)[:3000])
    return 1 if report["divergent"] else 0


if __name__ == "__main__":
    sys.exit(main())
