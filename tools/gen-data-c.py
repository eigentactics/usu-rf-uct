#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Transcribe retail data objects of one pinned archive member into a C source.

The output defines each object with retail's input-section name and alignment: plain byte
arrays (with a _Static_assert on the size) when the object has no relocations, a struct of
byte runs and pointers when it does, and a pointer table built from symbol names when every
word is a pointer or zero. Relocation targets are written by name (`&foo + 4` as
`(char *)foo + 4`); strings in merged string sections become string literals; unnamed local
objects become static arrays. The C is checked only by tools/data_verify.py on the linked
image, which reads retail independently of this script's output.

    python3 -B tools/gen-data-c.py ARCHIVE MEMBER OUT.c [SYMBOL ...] [--local NAME=SECTION ...]
        [--types RETAIL_ELF] [--ledger] [--header TEXT]

ARCHIVE is the IDF-relative pinned path (components/esp_coex/lib/esp32c3/libcoexist.a).
With no SYMBOL, every global data object of the member is written. --local adds a retail
static that has no symbol, by its own input section (the SCAN_STORAGE anchors).
--ledger adds or refreshes the matching `data_entries` rows in ledger/esp32c3.json.
"""
import argparse
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
dv = runpy.run_path(str(HERE / "data_verify.py"), run_name="data_verify_lib")


def c_string(data):
    out = []
    for b in data:
        ch = chr(b)
        if ch in '"\\':
            out.append("\\" + ch)
        elif 32 <= b < 127 and ch != "?":
            out.append(ch)
        else:
            out.append(f"\\{b:03o}")
    return '"' + "".join(out) + '"'


def byte_list(data, indent="    "):
    if not any(data):
        return "{0}"
    lines = []
    for i in range(0, len(data), 12):
        lines.append(indent + ", ".join(f"0x{b:02x}" for b in data[i:i + 12]) + ",")
    return "{\n" + "\n".join(lines) + "\n}"


class Writer:
    def __init__(self, types):
        self.types = types  # name -> "func" | "data"
        self.externs = {}
        self.defined = {}  # name -> "array" | "struct"
        self.helpers = []
        self.bodies = []
        self.count = 0

    def ref(self, target, owner):
        kind = target[0]
        if kind == "sym":
            name, addend = target[1], target[2]
            if self.defined.get(name) is None:
                if self.types.get(name) == "func":
                    self.externs[name] = f"extern void {name}(void);"
                else:
                    self.externs[name] = f"extern char {name}[];"
                base = f"(void *){name}"
            else:
                base = f"(void *)&{name}" if self.defined[name] == "struct" else f"(void *){name}"
            return base if not addend else f"(void *)((char *){base} + {addend})"
        if kind == "str":
            return f"(void *){c_string(target[1])}"
        if kind == "blob":
            self.count += 1
            helper = f"{owner}__local{self.count}"
            self.helpers.append(f"static const uint8_t {helper}[{len(target[1])}] = {byte_list(target[1])};")
            return f"(void *){helper}"
        raise SystemExit(f"{owner}: unsupported relocation target {target[0]}")

    def add(self, obj, order_defined):
        name = obj.name
        # Read-only also when a `.dram1.N` section lacks SHF_WRITE (Bug #73).
        const = "const " if obj.kind == "rodata" or obj.writable is False else ""
        # A string of a merged string section gets its own (unmerged) rodata section: GCC puts the
        # file's string literals in .rodata.str1.N with merge flags, and the names would clash.
        section = f".rodata.{name}" if ".str1." in obj.section else obj.section
        attrs = f'__attribute__((section("{section}"), aligned({obj.align})))'
        relocs = obj.relocs
        for offset, (rtype, _) in relocs.items():
            if rtype != dv["R_RISCV_32"] or offset % 4:
                raise SystemExit(f"{name}: relocation type {rtype} at +{offset} is not a word pointer")
        if obj.data is None:
            self.defined[name] = "array"
            self.bodies.append(f"{attrs}\nuint8_t {name}[{obj.size}];")
        elif not relocs:
            self.defined[name] = "array"
            self.bodies.append(f"{attrs}\n{const}uint8_t {name}[{obj.size}] = {byte_list(obj.data)};")
        elif obj.size % 4 == 0 and all(o in relocs or not any(obj.data[o:o + 4]) for o in range(0, obj.size, 4)):
            self.defined[name] = "array"
            items = [self.ref(relocs[o][1], name) if o in relocs else "0" for o in range(0, obj.size, 4)]
            self.bodies.append(f"{attrs}\nvoid *{const}{name}[{obj.size // 4}] = {{\n"
                               + "".join(f"    {i},\n" for i in items) + "};")
        else:
            self.defined[name] = "struct"
            fields, values, at = [], [], 0
            for offset in sorted(relocs) + [obj.size]:
                if offset > at:
                    fields.append(f"    uint8_t b{at}[{offset - at}];")
                    values.append(byte_list(obj.data[at:offset], "        ").replace("\n}", "\n    }"))
                if offset < obj.size:
                    fields.append(f"    void *p{offset};")
                    values.append(self.ref(relocs[offset][1], name))
                    at = offset + 4
            self.bodies.append(f"struct {name}_layout {{\n" + "\n".join(fields) + "\n};\n"
                               f"_Static_assert(sizeof(struct {name}_layout) == {obj.size}, \"{name} size\");\n"
                               f"{attrs}\n{const}struct {name}_layout {name} = {{\n"
                               + "".join(f"    {v},\n" for v in values) + "};")
            return
        self.bodies.append(f"_Static_assert(sizeof({name}) == {obj.size}, \"{name} size\");")

    def text(self, header):
        parts = [f"/* {header} */" if header else None, "#include <stdint.h>", ""]
        if self.externs:
            parts += sorted(self.externs.values()) + [""]
        if self.helpers:
            parts += self.helpers + [""]
        parts += [b + "\n" for b in self.bodies]
        return "\n".join(p for p in parts if p is not None).rstrip() + "\n"


def symbol_types(elf_path):
    from elftools.elf.elffile import ELFFile
    out = {}
    with open(elf_path, "rb") as stream:
        for s in ELFFile(stream).get_section_by_name(".symtab").iter_symbols():
            if s.name and s["st_shndx"] != "SHN_UNDEF":
                if s["st_info"]["type"] == "STT_FUNC" or (s["st_shndx"] == "SHN_ABS" and s.name.startswith(("r_", "rom_", "ets_"))):
                    out.setdefault(s.name, "func")
                else:
                    out.setdefault(s.name, "data")
    return out


def global_data(obj_file):
    out = []
    for s in obj_file.symbols:
        if s["st_info"]["bind"] == "STB_LOCAL" or not isinstance(s["st_shndx"], int) or not s.name:
            continue
        sec = obj_file.section(s["st_shndx"])
        if sec["sh_flags"] & dv["SHF_EXECINSTR"] or not sec["sh_flags"] & dv["SHF_ALLOC"]:
            continue
        out.append(s.name)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("archive")
    parser.add_argument("member")
    parser.add_argument("out", type=Path)
    parser.add_argument("symbols", nargs="*")
    parser.add_argument("--local", action="append", default=[], metavar="NAME=SECTION")
    parser.add_argument("--alias", action="append", default=[], metavar="ALIAS=NAME",
                        help="a second global name at NAME's address (build-wifi-archive.py anchors the C uses)")
    parser.add_argument("--types", type=Path, help="linked ELF giving function/data types of targets")
    parser.add_argument("--ledger", action="store_true")
    parser.add_argument("--key-prefix", default="", help="ledger key prefix (btdm::, btdm_flash::)")
    parser.add_argument("--header", default="")
    args = parser.parse_args()
    probe = {"archive": args.archive, "member": args.member}
    obj_file = dv["retail_object"](probe)
    names = args.symbols or global_data(obj_file)
    rows = {}
    objs = []
    for name in names:
        found = obj_file.find(name)
        if found is None:
            raise SystemExit(f"{name}: not defined in {obj_file.label}")
        index, offset, size = found
        objs.append(obj_file.obj(name, index, offset, size))
        rows[name] = (obj_file.section(index).name, offset, size)
    for spec in args.local:
        name, where = spec.split("=", 1)
        section, _, start = where.partition("+")
        index, offset, size = obj_file.find(None, section, int(start or 0))
        sec = obj_file.section(index)
        if sec["sh_flags"] & dv["SHF_MERGE"] and sec["sh_flags"] & dv["SHF_STRINGS"]:
            size = sec.data().index(b"\0", offset) + 1 - offset  # one string of a merged section
        objs.append(obj_file.obj(name, index, offset, size))
        rows[name] = (section, offset, size)
    writer = Writer(symbol_types(args.types) if args.types else {})
    # Targets defined in this file precede their users (a pointer cycle is not supported).
    by_name = {o.name: o for o in objs}
    ordered, state = [], {}

    def visit(obj, chain=()):
        if state.get(obj.name) == "done":
            return
        if state.get(obj.name) == "open":
            raise SystemExit(f"pointer cycle through {' -> '.join(chain + (obj.name,))}")
        state[obj.name] = "open"
        for _, target in sorted(obj.relocs.values(), key=repr):
            if target[0] == "sym" and target[1] in by_name and target[1] != obj.name:
                visit(by_name[target[1]], chain + (obj.name,))
        state[obj.name] = "done"
        ordered.append(obj)
    for obj in sorted(objs, key=lambda o: bool(o.relocs)):
        visit(obj)
    for obj in ordered:
        writer.add(obj, None)
    for spec in args.alias:
        alias, target = spec.split("=", 1)
        base, _, delta = target.partition("+")
        if base not in rows:
            raise SystemExit(f"--alias {spec}: {base} is not written")
        writer.bodies.append(f'__asm__(".globl {alias}\\n\\t.set {alias}, {base}{"+" + delta if delta else ""}");')
    header = args.header or (f"Retail data of {Path(args.archive).name}({args.member}), transcribed from the pinned "
                             f"archive by tools/gen-data-c.py and graded by tools/data_verify.py.")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(writer.text(header))
    if args.ledger:
        ledger_path = HERE / "replacements.json"
        ledger = json.loads(ledger_path.read_text())
        table = ledger.setdefault("data_entries", {})
        source = str(args.out.resolve().relative_to(HERE.parent))
        for name, (section, offset, size) in rows.items():
            key = args.key_prefix + name
            old = table.get(key, {})
            table[key] = {"kind": "data", "archive": args.archive, "member": args.member, "section": section,
                          "offset": offset, "size": size, "source": source,
                          "coverage": old.get("coverage", "pending"),
                          "evidence": "evidence/data-members/README.md"}
        ledger_path.write_text(json.dumps(ledger, indent=2) + "\n")
        dv["MEMBERS"].write_text(dv["members_text"](table))
    print(f"{args.out}: {len(objs)} objects")


if __name__ == "__main__":
    main()
