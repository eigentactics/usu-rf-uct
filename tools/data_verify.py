#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Grade C definitions of retail data objects in a linked image.

The function ledger cannot see data: a member whose code is all reconstructed still links
when the C reaches one of its globals by `extern`. This grader closes that gap. Each
`data_entries` row of ledger/esp32c3.json ("kind": "data") names one retail object by
pinned archive, member, input section, offset and size, and the C source that replaces it.
For every row that applies to a build (the same archive-family rule as graded_built_audit.py),
the object our ELF links under that name is compared with the retail object:

  layout     st_size equal; input-section alignment equal (ours from our object file) and
             the linked address a multiple of it; section kind equal (rodata, data, bss,
             dram, iram, rtc: from the input-section name, so `.sdata` counts as data); with
             --retail RETAIL_BUILD, the linked output section equal to retail's, and the
             ESP-IDF BT SURROUND region (_bt_controller_bss_start.._end, ...) equal to retail's.
  bytes      every byte outside a relocation slot equal; NOBITS on both sides or neither.
  relocs     the relocation sets equal by target, not by address. A target is
               ("sym", NAME, ADDEND)  a named symbol (section-relative relocations are
                                      resolved to the named symbol covering the offset);
               ("str", BYTES)         a NUL-terminated string in a merged string section;
               ("blob", BYTES)        an unnamed local object, compared by content.
             Checked twice: in the object files (ours from libmain.a, via the linker map), and
             in the linked ELF, where each slot must hold the address our image gives NAME,
             plus ADDEND (or point at the same string or bytes).
  owner      the linked definition comes from libmain (the C), not from a retail archive.

Each linked row grades `whole` or `fail`; rows whose symbol the image does not link are
`unlinked`. The report also lists every retail data input section the image still links
(the members that still block removal), with the ledger row that covers it, if any.

    python3 -B tools/data_verify.py BUILD_DIR [--retail RETAIL_BUILD] [--json OUT] [--apply]

Exit 1 on any `fail` (or, with --require-covered, on a retail data section no row covers).
--apply writes each graded row's verdict to its `coverage` field.
"""
import argparse
import bisect
import collections
from dataclasses import dataclass, field
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "ledger/esp32c3.json"
PINNED = ROOT / "sdk/c3-radio-archives.sha256"

R_RISCV_32 = 1
SHF_WRITE, SHF_ALLOC, SHF_EXECINSTR, SHF_MERGE, SHF_STRINGS = 0x1, 0x2, 0x4, 0x10, 0x20


def tool(name):
    return os.environ.get("C3_TOOL_PREFIX", "riscv32-esp-elf-") + name


def kind(section):
    """Placement class of an input section name."""
    if section.startswith((".rodata", ".srodata")):
        return "rodata"
    if section.startswith((".dram", ".noinit")):
        return "dram"
    if section.startswith((".iram", ".coexiram", ".wifi")):
        return "iram"
    if section.startswith((".rtc", ".rtc_noinit")):
        return "rtc"
    if section.startswith((".data", ".sdata")):
        return "data"
    if section.startswith((".bss", ".sbss", "COMMON")):
        return "bss"
    return "other"


# ---------------------------------------------------------------- object model (pure)

@dataclass
class Obj:
    """One data object: its layout, its bytes (None for NOBITS) and its relocations
    {offset: (type, target)} with targets normalized as in the module docstring."""
    name: str
    size: int
    align: int
    section: str
    data: bytes = None
    relocs: dict = field(default_factory=dict)
    writable: bool = None  # SHF_WRITE of the input section (None: unknown)

    @property
    def kind(self):
        return kind(self.section)


def compare(retail, ours):
    """Problems (strings) found comparing our object with retail's; empty means whole."""
    problems = []
    if ours.size != retail.size:
        problems.append(f"size {ours.size} != retail {retail.size}")
    if ours.align != retail.align:
        problems.append(f"alignment {ours.align} != retail {retail.align}")
    if ours.kind != retail.kind:
        problems.append(f"section kind {ours.kind} ({ours.section}) != retail {retail.kind} ({retail.section})")
    elif None not in (ours.writable, retail.writable) and ours.writable != retail.writable:
        # A `.dram1.N` (or `.iram1.N`) name says nothing about SHF_WRITE: retail keeps read-only
        # tables and compound-literal strings in DRAM (Bug #73, rf_txpwr/rwble/lld_con/sch_prog).
        problems.append(f"{'writable' if ours.writable else 'read-only'} {ours.section} where retail's"
                        f" {retail.section} is {'writable' if retail.writable else 'read-only'}")
    if (ours.data is None) != (retail.data is None):
        problems.append(("NOBITS" if ours.data is None else "PROGBITS") + " where retail is not")
    slots = set()
    for offset in set(retail.relocs) | set(ours.relocs):
        mine, theirs = ours.relocs.get(offset), retail.relocs.get(offset)
        if mine != theirs:
            problems.append(f"reloc +{offset}: {describe(mine)} != retail {describe(theirs)}")
        slots.update(range(offset, offset + 4))
    if ours.data is not None and retail.data is not None:
        diffs = [i for i in range(min(len(ours.data), len(retail.data)))
                 if i not in slots and ours.data[i] != retail.data[i]]
        if diffs:
            i = diffs[0]
            problems.append(f"{len(diffs)} byte(s) differ, first at +{i}: {ours.data[i]:#04x} != retail "
                            f"{retail.data[i]:#04x}")
    return problems


def describe(reloc):
    if reloc is None:
        return "none"
    rtype, target = reloc
    head = "" if rtype == R_RISCV_32 else f"type {rtype} "
    if target[0] == "sym":
        return head + (f"{target[1]}+{target[2]}" if target[2] else target[1])
    return head + f"{target[0]} {bytes(target[1])[:24]!r}"


def check_linked(obj, address, word_at, resolve, read_string, read_bytes):
    """Problems with the relocation slots of `obj` as linked at `address`.

    word_at(addr) -> u32; resolve(name) -> set of addresses our ELF gives that name;
    read_string(addr) -> bytes up to NUL; read_bytes(addr, n) -> bytes."""
    problems = []
    for offset, (rtype, target) in sorted(obj.relocs.items()):
        if rtype != R_RISCV_32:
            problems.append(f"linked +{offset}: unsupported relocation type {rtype}")
            continue
        value = word_at(address + offset)
        if target[0] == "sym":
            # In a trace-route image (tools/wrap_trace.py), --wrap points the slot at the symbol's
            # register-neutral trampoline, which jumps straight to the symbol: the same target.
            candidates = {a + target[2] for a in resolve(target[1]) | resolve("__wrap_" + target[1])}
            if not candidates:
                problems.append(f"linked +{offset}: {target[1]} is not defined in the image")
            elif value not in candidates:
                problems.append(f"linked +{offset}: holds {value:#x}, {describe((rtype, target))} is "
                                + ", ".join(f"{c:#x}" for c in sorted(candidates)))
        elif target[0] == "str":
            if read_string(value) != target[1]:
                problems.append(f"linked +{offset}: string at {value:#x} differs from {target[1][:24]!r}")
        elif read_bytes(value, len(target[1])) != target[1]:
            problems.append(f"linked +{offset}: bytes at {value:#x} differ from the retail local object")
    return problems


# ---------------------------------------------------------------- relocatable objects

class ObjectFile:
    """A relocatable RV32 object (bytes) read with pyelftools."""

    def __init__(self, data, label):
        from elftools.elf.elffile import ELFFile
        self.label = label
        self.elf = ELFFile(io.BytesIO(data))
        self.symbols = list(self.elf.get_section_by_name(".symtab").iter_symbols())
        self._data = {}
        self._relocs = {}

    def section(self, index):
        return self.elf.get_section(index)

    def section_bytes(self, index):
        if index not in self._data:
            sec = self.section(index)
            self._data[index] = None if sec["sh_type"] == "SHT_NOBITS" else sec.data()
        return self._data[index]

    def section_relocs(self, index):
        """[(offset, type, symbol index, addend)] applying to section `index`."""
        if index not in self._relocs:
            out = []
            for sec in self.elf.iter_sections():
                if sec["sh_type"] in ("SHT_RELA", "SHT_REL") and sec["sh_info"] == index:
                    for r in sec.iter_relocations():
                        out.append((r["r_offset"], r["r_info_type"], r["r_info_sym"],
                                    r["r_addend"] if r.is_RELA() else 0))
            self._relocs[index] = out
        return self._relocs[index]

    def named(self, index, offset):
        """(name, delta) of the named symbol covering `offset` of section `index`, if any:
        a global first, then a local object or function; never .L labels or section symbols."""
        best = None
        for s in self.symbols:
            if s["st_shndx"] != index or not s.name or s.name.startswith(".L"):
                continue
            if s["st_info"]["type"] in ("STT_SECTION", "STT_FILE"):
                continue
            start, size = s["st_value"], s["st_size"]
            if start <= offset < start + max(size, 1):
                rank = (s["st_info"]["bind"] == "STB_LOCAL", start != offset)
                if best is None or rank < best[0]:
                    best = (rank, s.name, offset - start)
        return best[1:] if best else None

    def target(self, sym_index, addend):
        """Normalized relocation target."""
        s = self.symbols[sym_index]
        shndx = s["st_shndx"]
        local = s["st_info"]["type"] == "STT_SECTION" or (s.name or "").startswith(".L") or not s.name
        if not local or not isinstance(shndx, int):
            return ("sym", s.name, addend)
        offset = s["st_value"] + addend
        sec = self.section(shndx)
        if sec["sh_flags"] & SHF_MERGE and sec["sh_flags"] & SHF_STRINGS:
            data = sec.data()
            end = data.find(b"\0", offset)
            return ("str", bytes(data[offset:end if end >= 0 else len(data)]))
        named = self.named(shndx, offset)
        if named:
            return ("sym", named[0], named[1])
        if self.section_relocs(shndx):
            return ("blob-with-relocs", sec.name.encode())
        data = self.section_bytes(shndx) or b"\0" * sec["sh_size"]
        return ("blob", bytes(data[offset:]))

    def find(self, name=None, section=None, offset=0):
        """(section index, offset, size) of a defined symbol by name, or of the object at
        `offset` of the named section (retail statics and SCAN_STORAGE anchors have no global)."""
        if name is not None:
            hits = [s for s in self.symbols if s.name == name and isinstance(s["st_shndx"], int)
                    and s["st_info"]["type"] in ("STT_OBJECT", "STT_NOTYPE")]
            if section is not None:
                hits = [s for s in hits if self.section(s["st_shndx"]).name == section]
            hits = sorted(hits, key=lambda s: s["st_info"]["bind"] == "STB_LOCAL")
            if hits:
                return hits[0]["st_shndx"], hits[0]["st_value"], hits[0]["st_size"]
        if section is not None:
            for index, sec in enumerate(self.elf.iter_sections()):
                if sec.name == section:
                    return index, offset, sec["sh_size"] - offset
        return None

    def obj(self, name, index, offset, size):
        sec = self.section(index)
        data = self.section_bytes(index)
        relocs = {}
        for r_offset, rtype, sym, addend in self.section_relocs(index):
            if offset <= r_offset < offset + size:
                relocs[r_offset - offset] = (rtype, self.target(sym, addend))
        return Obj(name, size, sec["sh_addralign"], sec.name,
                   None if data is None else bytes(data[offset:offset + size]), relocs,
                   bool(sec["sh_flags"] & SHF_WRITE))


def archive_member(archive, member):
    return subprocess.check_output([tool("ar"), "p", str(archive), member])


def idf_path():
    return Path(os.environ.get("IDF_PATH", Path.home() / "esp/esp-idf"))


_PINNED = None


def retail_object(entry, cache={}):
    """The retail object file for a ledger row, from the pinned archive (hash checked)."""
    global _PINNED
    key = (entry["archive"], entry["member"])
    if key not in cache:
        if _PINNED is None:
            _PINNED = {line.split()[1]: line.split()[0] for line in PINNED.read_text().splitlines() if line.strip()}
        path = idf_path() / entry["archive"]
        want = _PINNED.get(entry["archive"])
        if want is None or hashlib.sha256(path.read_bytes()).hexdigest() != want:
            raise SystemExit(f"{path}: not the pinned retail archive")
        cache[key] = ObjectFile(archive_member(path, entry["member"]), f"{entry['archive']}({entry['member']})")
    return cache[key]


def retail_obj(name, entry):
    obj_file = retail_object(entry)
    found = obj_file.find(None, entry["section"], entry.get("offset", 0))
    if found is None:
        raise SystemExit(f"{name}: no section {entry['section']} in {obj_file.label}")
    index, offset, _ = found
    return obj_file.obj(name, index, offset, entry["size"])


# ---------------------------------------------------------------- linked image

INPUT = re.compile(r"^ (\S+)?\s+0x([0-9a-f]+)\s+0x([0-9a-f]+)\s+(\S.*)$")


def map_inputs(map_text):
    """Sorted [(start, end, input section, object)] for every allocated input section."""
    body = map_text.split("Linker script and memory map\n", 1)[1].split("Cross Reference Table\n", 1)[0]
    out, pending = [], None
    for line in body.splitlines():
        alone = re.match(r"^ (\.\S+|COMMON)$", line)
        if alone:
            pending = alone[1]
            continue
        m = INPUT.match(line)
        if m and (m[1] or pending) and not m[4].startswith(("0x", "*")) and re.search(r"\.(o|obj|a\(.*\))$", m[4].strip()):
            start, size = int(m[2], 16), int(m[3], 16)
            if size and start:
                out.append((start, start + size, m[1] or pending, m[4].strip()))
            pending = None
        elif not line.startswith("  "):
            pending = None
    out.sort()
    return out


def is_retail_source(source):
    return ("/lib/esp32c3/" in source or "/lib_esp32c3_family/" in source or source.startswith("wifi-abi/")
            or "/wifi-abi/" in source)


class Image:
    """A linked ELF and its linker map."""

    def __init__(self, build, name="c3_diagnostic"):
        from elftools.elf.elffile import ELFFile
        self.build = Path(build)
        self.stream = (self.build / f"{name}.elf").open("rb")
        self.elf = ELFFile(self.stream)
        self.by_name = collections.defaultdict(list)
        for s in self.elf.get_section_by_name(".symtab").iter_symbols():
            if s.name and s["st_shndx"] != "SHN_UNDEF" and s["st_info"]["type"] not in ("STT_SECTION", "STT_FILE"):
                self.by_name[s.name].append(s)
        self.sections = [(s["sh_addr"], s["sh_addr"] + s["sh_size"], s) for s in self.elf.iter_sections()
                         if s["sh_flags"] & SHF_ALLOC and s["sh_size"]]
        self.inputs = map_inputs((self.build / f"{name}.map").read_text())
        self.starts = [i[0] for i in self.inputs]
        self._data = {}
        self._objects = {}

    def close(self):
        self.stream.close()

    def symbol(self, name):
        """The one defined data symbol called `name` (None if absent; error if several)."""
        hits = [s for s in self.by_name.get(name, ()) if s["st_info"]["type"] in ("STT_OBJECT", "STT_NOTYPE")]
        globals_ = [s for s in hits if s["st_info"]["bind"] != "STB_LOCAL"]
        hits = globals_ or hits
        if len({s["st_value"] for s in hits}) > 1:
            raise LookupError(f"{name}: {len(hits)} definitions in the image")
        return hits[0] if hits else None

    def resolve(self, name):
        return {s["st_value"] for s in self.by_name.get(name, ())}

    def output_section(self, address):
        for start, end, sec in self.sections:
            if start <= address < end:
                return sec
        return None

    def read(self, address, n):
        sec = self.output_section(address)
        if sec is None or sec["sh_type"] == "SHT_NOBITS":
            return b"\0" * n if sec is not None else b""
        if sec.name not in self._data:
            self._data[sec.name] = sec.data()
        off = address - sec["sh_addr"]
        return bytes(self._data[sec.name][off:off + n])

    def word(self, address):
        return int.from_bytes(self.read(address, 4).ljust(4, b"\0"), "little")

    def string(self, address):
        out = bytearray()
        while len(out) < 4096:
            chunk = self.read(address + len(out), 64)
            if not chunk:
                break
            end = chunk.find(b"\0")
            if end >= 0:
                return bytes(out + chunk[:end])
            out += chunk
        return bytes(out)

    def input_at(self, address):
        i = bisect.bisect_right(self.starts, address) - 1
        if i >= 0 and self.inputs[i][0] <= address < self.inputs[i][1]:
            return self.inputs[i]
        return None

    def object_file(self, source):
        """Our input object (from the map's `lib.a(member)` or `path.obj`) as an ObjectFile."""
        if source not in self._objects:
            m = re.match(r"^(.*\.a)\((.+)\)$", source)
            if m:
                archive = Path(m[1]) if os.path.isabs(m[1]) else self.build / m[1]
                data = archive_member(archive, m[2])
            else:
                path = Path(source) if os.path.isabs(source) else self.build / source
                data = path.read_bytes()
            self._objects[source] = ObjectFile(data, source)
        return self._objects[source]


# ESP-IDF's Bluetooth SURROUND regions (components/bt/controller/linker_rw_bt_controller.lf):
# esp_bt_controller_mem_release() and esp_bt_mem_release() free memory by these bounds, so a
# data object must sit in the same one as retail's (tools/bt_regions.py has the full report).
BT_REGIONS = ("bt_data", "bt_controller_data", "bt_bss", "bt_common", "bt_controller_bss", "bt_controller_common")


def bt_region(image, address):
    """The BT region (bt_controller_bss, ...) holding address in image, or None."""
    if not hasattr(image, "_bt_regions"):
        image._bt_regions = {}
        for name in BT_REGIONS:
            s, e = image.symbol(f"_{name}_start"), image.symbol(f"_{name}_end")
            if s is not None and e is not None:
                image._bt_regions[name] = (s["st_value"], e["st_value"])
    for name, (s, e) in image._bt_regions.items():
        if s <= address < e:
            return name
    return None


def linked_obj(image, name):
    """(Obj from our object file, address, input object, problems) for a linked symbol."""
    sym = image.symbol(name)
    if sym is None:
        return None
    address, size = sym["st_value"], sym["st_size"]
    hit = image.input_at(address)
    if hit is None:
        return None, address, None, [f"{name}: no input section at {address:#x} in the map"]
    _, _, input_section, source = hit
    obj_file = image.object_file(source)
    found = obj_file.find(name, input_section)
    if found is None:
        return None, address, source, [f"{name}: not defined in {source}"]
    index, offset, obj_size = found
    obj = obj_file.obj(name, index, offset, obj_size)
    problems = []
    if obj_size != size:
        problems.append(f"object size {obj_size} != linked st_size {size}")
    if obj.align and address % obj.align:
        problems.append(f"linked at {address:#x}, not {obj.align}-aligned")
    return obj, address, source, problems


# ---------------------------------------------------------------- ledger

MEMBERS = ROOT / "tools/data-members.txt"


def members_text(table):
    """tools/data-members.txt: one line per (archive, member, source) with "drop" once every
    row of the member is graded (whole, or unlinked or ROM-resolved in the graded builds) and at least one whole.
    Rows with `only` (a build option, e.g. C3_ROM_OVERRIDE_BT) are compiled by that option's block
    in targets/esp32c3/baseline/CMakeLists.txt instead and are left out."""
    groups = collections.defaultdict(list)
    for key, e in table.items():
        if e.get("only"):
            # Compiled only under that build option, by its own block in targets/esp32c3/baseline/CMakeLists.txt
            # (the ROM-override data the ROM-bound bodies use); not a member of every build.
            continue
        groups[(Path(e["archive"]).name, e["member"], e["source"])].append(e.get("coverage", "pending"))
    lines = ["# archive member data-source state  (generated from replacements.json data_entries; "
             "tools/data_verify.py --apply)"]
    for (archive, member, source), grades in sorted(groups.items()):
        state = "drop" if set(grades) <= {"whole", "unlinked", "rom"} and "whole" in grades else "keep"
        lines.append(f"{archive} {member} {source} {state}")
    return "\n".join(lines) + "\n"


def data_entries(path=LEDGER):
    return json.loads(Path(path).read_text()).get("data_entries", {})


def grade(image, key, entry, retail_image=None):
    """{"key", "symbol", "verdict": whole|fail|unlinked, "problems", ...}."""
    name = key.split("::")[-1]
    row = {"key": key, "symbol": name, "member": f"{Path(entry['archive']).name}({entry['member']})",
           "size": entry["size"]}
    try:
        found = linked_obj(image, name)
    except LookupError as error:
        return {**row, "verdict": "fail", "problems": [str(error)]}
    if found is None:
        return {**row, "verdict": "unlinked", "problems": []}
    if all(s["st_shndx"] == "SHN_ABS" for s in image.by_name.get(name, ())):
        # The ROM linker scripts give the name a ROM address, as retail's link does: the ROM's
        # copy is used and neither retail's nor our definition is linked.
        return {**row, "verdict": "rom", "problems": [], "address": image.symbol(name)["st_value"]}
    ours, address, source, problems = found
    row.update(address=address, source=source)
    if source and is_retail_source(source):
        return {**row, "verdict": "fail", "problems": [f"linked from retail {source.split('/')[-1]}"]}
    if source and not any(a in source for a in ("libmain.a(", "libbtdm_app_c3.a(")):
        problems.append(f"defined by {source.split('/')[-1]}, not libmain")
    retail = retail_obj(name, entry)
    if ours is not None:
        problems += compare(retail, ours)
        out = image.output_section(address)
        row["output_section"] = out.name if out else None
        if retail_image is not None:
            try:
                theirs = retail_image.symbol(name)
            except LookupError:
                theirs = None
            if theirs is not None:
                rout = retail_image.output_section(theirs["st_value"])
                row["retail_output_section"] = rout.name if rout else None
                if row["retail_output_section"] != row["output_section"]:
                    problems.append(f"output section {row['output_section']} != retail {row['retail_output_section']}")
                row["bt_region"] = bt_region(image, address)
                row["retail_bt_region"] = bt_region(retail_image, theirs["st_value"])
                if row["bt_region"] != row["retail_bt_region"]:
                    problems.append(f"BT region {row['bt_region'] or '(none)'} != retail "
                                    f"{row['retail_bt_region'] or '(none)'}")
    problems += check_linked(retail, address, image.word, image.resolve, image.string, image.read)
    return {**row, "verdict": "fail" if problems else "whole", "problems": problems}


def retail_data_sections(image):
    """[(input section, object, size)] retail archives still contribute, other than code."""
    out = []
    for start, end, section, source in image.inputs:
        if is_retail_source(source) and kind(section) != "other" and not section.startswith(
                (".debug", ".comment", ".riscv", ".note")) and kind(section) != "iram":
            out.append((section, source, end - start, start))
    return out


def variant_filter(build):
    """applies(entry) for the build's sdkconfig variant (graded_built_audit.py's rule)."""
    sys.path.insert(0, str(ROOT / "tools"))
    import graded_built_audit as gba
    config = Path(build) / "sdkconfig"
    variant = gba.sdkconfig_variant(config.read_text()) if config.is_file() else None

    def applies(entry):
        return variant is None or gba.applies(gba.archive_family({"archive": entry["archive"]}), variant)
    return applies


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("build", type=Path)
    parser.add_argument("--retail", type=Path, help="retail build of the same variant (output-section check)")
    parser.add_argument("--name", default="c3_diagnostic")
    parser.add_argument("--ledger", type=Path, default=LEDGER)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--apply", action="store_true", help="write verdicts to the ledger's coverage fields")
    parser.add_argument("--require-covered", action="store_true",
                        help="exit 1 if a retail data section the image links has no ledger row")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)
    cache = args.build / "CMakeCache.txt"
    helpers = re.search(r"^C3_RATE_HELPERS:\w+=(.*)$", cache.read_text(), re.M) if cache.is_file() else None
    if helpers is not None and not helpers[1].strip():
        print(f"data-verify {args.build}: retail build (no C3_RATE_HELPERS), skipped")
        return 0
    image = Image(args.build, args.name)
    retail_image = Image(args.retail, args.name) if args.retail else None
    applies = variant_filter(args.build)
    entries = {k: e for k, e in data_entries(args.ledger).items() if applies(e)}
    rows = [grade(image, key, entry, retail_image) for key, entry in sorted(entries.items())]
    counts = collections.Counter(r["verdict"] for r in rows)
    covered = {(e["member"], e["section"]) for e in entries.values()}
    remaining = retail_data_sections(image)
    members = collections.Counter()
    uncovered = []
    for section, source, size, _ in remaining:
        member = re.search(r"\(([^()]+)\)$", source)[1]
        members[re.search(r"(lib\w+\.a)\(", source)[1] + f"({member})"] += size
        if (member, section) not in covered:
            uncovered.append((section, source.split("/")[-1], size))
    for r in rows:
        if r["verdict"] == "fail" or not args.quiet:
            print(f"  {r['verdict'].upper():8} {r['key']:44} {r['member']:40} {r['size']:5} "
                  + "; ".join(r["problems"]))
    print(f"retail data still linked: {len(remaining)} input sections, {sum(s for *_, s, _ in remaining)} bytes, "
          f"from {len(members)} members ({len(uncovered)} sections with no data row)")
    for member, size in sorted(members.items()):
        print(f"  RETAIL-DATA {member} {size}")
    print(f"data-verify {args.build}: {'FAIL' if counts['fail'] else 'PASS'} whole {counts['whole']}, "
          f"fail {counts['fail']}, rom {counts['rom']}, unlinked {counts['unlinked']} of {len(rows)} applicable rows")
    if args.json:
        args.json.write_text(json.dumps({"rows": rows, "counts": dict(counts),
                                         "retail_data": [{"section": s, "object": o, "size": n}
                                                         for s, o, n, _ in remaining],
                                         "uncovered": uncovered}, indent=2) + "\n")
    if args.apply:
        ledger = json.loads(args.ledger.read_text())
        for r in rows:
            row = ledger["data_entries"][r["key"]]
            if r["verdict"] in ("whole", "fail", "rom"):
                row["coverage"] = r["verdict"]
            elif row.get("coverage", "pending") == "pending":
                row["coverage"] = "unlinked"
        args.ledger.write_text(json.dumps(ledger, indent=2) + "\n")
        if args.ledger == LEDGER:
            MEMBERS.write_text(members_text(ledger["data_entries"]))
    return 1 if counts["fail"] or (args.require_covered and uncovered) else 0


if __name__ == "__main__":
    sys.exit(main())
