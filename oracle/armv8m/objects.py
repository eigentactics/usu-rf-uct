# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Read pinned RAIL ELF objects without extracting vendor files into the repository."""

from collections import defaultdict
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import subprocess

from elftools.elf.elffile import ELFFile
from elftools.elf.relocation import RelocationSection

ROOT = Path(__file__).resolve().parents[2]
TARGET = ROOT / "targets/efr32mg21"
DRIVER = "librail_module_efr32xg21_gcc_release.a"
CONFIG = "librail_config_mgm210l022jnf_gcc.a"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def archives(sdk):
    sdk = Path(sdk).resolve()
    subprocess.run([ROOT / "sdk/fetch-and-verify-simplicity.sh", sdk],
                   stdout=subprocess.DEVNULL, check=True)
    pins = ROOT / "sdk/efr32mg21-archives.sha256"
    paths = [sdk / line.split(maxsplit=1)[1] for line in pins.read_text().splitlines()
             if line and not line.startswith("#")]
    return {path.name: path for path in paths}


def members(archive):
    return subprocess.check_output(["arm-none-eabi-ar", "t", archive], text=True).splitlines()


def read_member(archive, name):
    return ELFFile(BytesIO(subprocess.check_output(["arm-none-eabi-ar", "p", archive, name])))


def allocated(elf):
    return {index: section for index, section in enumerate(elf.iter_sections())
            if section["sh_flags"] & 2 and section["sh_size"]}


def functions(elf):
    result = defaultdict(list)
    for symbol in elf.get_section_by_name(".symtab").iter_symbols():
        index = symbol["st_shndx"]
        if (symbol["st_info"]["type"] == "STT_FUNC" and isinstance(index, int)
                and elf.get_section(index)["sh_flags"] & 4):
            offset = symbol["st_value"] & ~1
            result[index, offset].append(symbol)
    return result


def data_signature(elf):
    """Describe allocated bytes, zero-fill, relocated targets and ABI exports."""
    sections = allocated(elf)
    contents = {s.name: (s["sh_flags"], s["sh_addralign"], s["sh_size"],
                         s["sh_type"], None if s["sh_type"] == "SHT_NOBITS" else s.data())
                for s in sections.values()}
    relocations = {}
    for s in elf.iter_sections():
        if not isinstance(s, RelocationSection) or s["sh_info"] not in sections:
            continue
        symbols = elf.get_section(s["sh_link"])
        targets = []
        for rel in s.iter_relocations():
            sym = symbols.get_symbol(rel["r_info_sym"])
            index = sym["st_shndx"]
            target = (elf.get_section(index).name, sym["st_value"]) if isinstance(index, int) else sym.name
            targets.append((rel["r_offset"], rel["r_info_type"], target, rel.entry.get("r_addend")))
        relocations[sections[s["sh_info"]].name] = sorted(targets)
    exports = {(s.name, s["st_size"], s["st_info"]["type"], s["st_info"]["bind"],
                sections[s["st_shndx"]].name, s["st_value"])
               for s in elf.get_section_by_name(".symtab").iter_symbols()
               if s["st_shndx"] in sections and s["st_info"]["bind"] != "STB_LOCAL"}
    return contents, relocations, exports


def compile_c(source, output, *options):
    subprocess.run(["arm-none-eabi-gcc", "-march=armv8-m.main+dsp", "-mthumb", "-mfpu=fpv5-sp-d16",
                    "-mfloat-abi=hard", "-fshort-enums", "-std=c11", "-Os", "-Wall", "-Wextra",
                    "-Werror", "-ffunction-sections", "-fdata-sections", *options,
                    "-c", source, "-o", output], check=True)
