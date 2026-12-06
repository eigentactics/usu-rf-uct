#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""Compare a body and a surviving stock caller against pinned ESP32-C3 ELF code."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import shutil
from struct import pack
import subprocess
import tempfile

from policy import AP, CALLEES, CHECK, DIGEST, FAMILY, MEMBER, PREFIX, RANGE, sdk_archive, tool
from cases import ARENA, IC, NVS, NVS_PTR, case
from verify import CODE, STOP, Machine, rv, uc
from elftools.elf.elffile import ELFFile

HERE = Path(__file__).resolve().parent
REMOVE = HERE.parent / "remove-getter-bodies.py"
remove_member = runpy.run_path(str(REMOVE))["remove_member"]
CALLER = {RANGE: "wifi_check_chan_param", CHECK: "wifi_check_chan_param", AP: "wifi_nvs_validate_ap_chan"}
COUNTRY = PREFIX + "get_country"
NVS_SET = "wifi_nvs_set"
# The min-channel lookup doesn't use the band register in this C3 build. Substituting
# zero for the actual argument tests whether the oracle can see an ABI-only mismatch.
# For check_channel, forward zero to the nested range helper in place of the channel.
MUTATION = {RANGE: (0x20, 0x8526), CHECK: (0x12, 0x8522), AP: (0x30, 0x854a)}
STA, LINK = ARENA + 0x1800, ARENA + 0x2100
PROFILES = [
    ("manual-1-11", 1, 1, 11, False), ("manual-6-11", 1, 6, 6, False),
    ("auto-1-14", 0, 1, 14, False), ("auto-associated-6-11", 0, 1, 13, True),
]


def fixtures(composed, entry):
    channels = (0, 1, 5, 6, 7, 10, 11, 12, 13, 14, 15, 36, 255) if composed else range(256)
    secondary = (0, 1, 2, 3) if entry == "wifi_check_chan_param" else (0,)
    for label, policy, start, count, associated in PROFILES:
        for channel in channels:
            for mode in secondary:
                writes = [(NVS + 1480, pack("<I", 1)), (NVS + 1036, pack("<I", policy)),
                          (NVS + 1031, bytes([start, count])), (IC + 16, pack("<I", STA if associated else 0)),
                          (STA + 152, pack("<I", 5)), (STA + 228, pack("<I", LINK)),
                          (LINK + 687, bytes([6, 6])), (NVS + 1011, bytes([channel])),
                          (IC + 533, bytes([int(associated)]))]
                args = () if entry == "wifi_nvs_validate_ap_chan" else (channel, mode) if composed else (channel,)
                yield (label, channel, mode), case(args, writes)


def build(directory, name, source):
    archive = sdk_archive()
    files = {"reg.o": MEMBER, "chm.o": "wl_chm.o", "api.o": "ieee80211_api.o",
             "nvs.o": "ieee80211_nvs.o"}
    for obj, member in files.items():
        (directory / obj).write_bytes(subprocess.check_output(["ar", "p", archive, member]))
    remove_member(archive, directory / "reg-removed.o", MEMBER, {name: ".text." + name}, "ar", tool("objcopy"))
    subprocess.run([tool("objcopy"), "--weaken-symbol", NVS_SET, "nvs.o", "nvs-spy.o"], cwd=directory, check=True)
    (directory / "spy.S").write_text(".text\n.global wifi_nvs_set\n.type wifi_nvs_set,@function\n"
                                     "wifi_nvs_set:\n li a0,0\n ret\n")
    compiler = [tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-Os", "-msmall-data-limit=0",
                "-ffreestanding", "-fno-common", "-ffunction-sections", "-fdata-sections", "-c"]
    subprocess.run([*compiler, "spy.S", "-o", "spy.o"], cwd=directory, check=True)
    shutil.copyfile(source, directory / "candidate.c")
    cc = subprocess.run([*compiler, f"-I{Path(source).resolve().parent}", "candidate.c", "-o", "candidate.o"], cwd=directory, capture_output=True, text=True)
    if cc.returncode:
        return 20, cc.stderr
    script = """SECTIONS {
        .text CODE_BASE : { *(.text .text.*) }
        .nvs_ptr NVS_PTR_ADDR : { *(.data.g_wifi_nvs) }
        .nvs NVS_ADDR (NOLOAD) : { *(.bss.s_wifi_nvs) }
        g_ic = IC_ADDR;
    }"""
    (directory / "link.ld").write_text(script.replace("CODE_BASE", hex(CODE)).replace("NVS_PTR_ADDR", hex(NVS_PTR))
                                       .replace("NVS_ADDR", hex(NVS)).replace("IC_ADDR", hex(IC)))
    for role, objects in [("retail", ["reg.o"]), ("source", ["reg-removed.o", "candidate.o"])]:
        command = [tool("ld"), "-melf32lriscv", "--no-relax", "--gc-sections", "-T", "link.ld",
                   "--require-defined", CALLER[name], "-e", name, *objects, "chm.o", "api.o", "nvs-spy.o", "spy.o",
                   "-Map", role + ".map", "-o", role + ".elf"]
        linked = subprocess.run(command, cwd=directory, capture_output=True, text=True)
        if linked.returncode:
            if role == "retail":
                raise ValueError(linked.stderr)
            return 21, linked.stderr
    return 0, ""


class TracedMachine(Machine):
    def __init__(self, path, entry, track=False):
        super().__init__(path, entry, track=track)
        arg_count = {name: 1 for names in CALLEES.values() for name in names}
        arg_count.update({CHECK: 1, AP: 1, COUNTRY: 0, NVS_SET: 3, "chm_get_snd_chan_mode": 1})
        with path.open("rb") as file:
            table = ELFFile(file).get_section_by_name(".symtab")
            self.entries = {sym["st_value"]: (sym.name, arg_count[sym.name]) for sym in table.iter_symbols()
                            if sym.name in arg_count and sym["st_shndx"] != "SHN_UNDEF"}
        self.cpu.hook_add(uc.UC_HOOK_CODE, self.observe)
        self.calls = []
        self.frames = []

    def returned(self, cpu, pc):
        while self.frames and self.frames[-1][1] == pc:
            name, _ = self.frames.pop()
            self.calls.append(("return", name, cpu.reg_read(rv.UC_RISCV_REG_A0)))

    def observe(self, cpu, pc, size, _):
        self.returned(cpu, pc)
        if pc in self.entries:
            name, count = self.entries[pc]
            args = tuple(cpu.reg_read(rv.UC_RISCV_REG_A0 + i) for i in range(count))
            self.calls.append(("call", name, *args))
            self.frames.append((name, cpu.reg_read(rv.UC_RISCV_REG_RA)))

    def compare_state(self, args, memory, index):
        self.calls.clear()
        self.frames.clear()
        result, arena, _ = super().run(args, memory, index)
        self.returned(self.cpu, STOP)
        if self.frames:
            raise ValueError(f"unterminated callee frames {self.frames}")
        return result, sha256(arena).hexdigest(), tuple(self.calls)


def describe(state):
    return dict(result=state[0], arena_sha256=state[1], events=state[2])


def verify(directory, name, source, report):
    status, error = build(directory, name, source)
    if status:
        report["diagnostic"] = error.strip()
        return status
    report["linked_elf_sha256"] = {role: sha256((directory / (role + ".elf")).read_bytes()).hexdigest()
                                   for role in ("retail", "source")}
    # Only a candidate object provides this function in the source link. All
    # original callers, including same-member relocations, resolve to it.
    with (directory / "reg-removed.o").open("rb") as file:
        obj = ELFFile(file)
        assert obj.get_section_by_name(".text." + name) is None
        definition, = obj.get_section_by_name(".symtab").get_symbol_by_name(name)
        assert definition["st_shndx"] == "SHN_UNDEF"
    report["original_body_removed"] = True
    report["negative_control"] = None
    report["suites"] = {}
    for composed in (False, True):
        entry = CALLER[name] if composed else name
        stock = TracedMachine(directory / "retail.elf", entry, track=not composed)
        candidate = TracedMachine(directory / "source.elf", entry)
        suite = {"entry": entry, "cases_compared": 0, "calls_into_candidate": 0}
        report["suites"]["caller" if composed else "direct"] = suite
        mutant = None
        if not composed:
            mutant = TracedMachine(directory / "retail.elf", entry)
            offset, old = MUTATION[name]
            pc = mutant.entry + offset
            if mutant.cpu.mem_read(pc, 2) != old.to_bytes(2, "little"):
                raise ValueError("negative control opcode differs from retail")
            mutant.cpu.mem_write(pc, b"\x01\x45")  # c.li a0,0
        for index, (identity, (args, memory)) in enumerate(fixtures(composed, entry)):
            expected = stock.compare_state(args, memory, index)
            if mutant and report["negative_control"] is None:
                changed = mutant.compare_state(args, memory, index)
                if changed != expected:
                    report["negative_control"] = dict(case=identity, instruction_offset=offset,
                                                      expected=describe(expected), observed=describe(changed))
            try:
                observed = candidate.compare_state(args, memory, index)
            except (uc.UcError, ValueError) as exc:
                suite.update(case=identity, error=str(exc))
                return 22
            suite["cases_compared"] += 1
            if expected != observed:
                suite.update(case=identity, expected=describe(expected), observed=describe(observed))
                return 22
            suite["calls_into_candidate"] += sum(event[:2] == ("call", name) for event in observed[2])
            if composed and suite["calls_into_candidate"] and "example" not in suite:
                suite["example"] = dict(case=identity, observed=describe(observed))
        if not suite["calls_into_candidate"]:
            raise ValueError(f"{entry} never invoked {name}")
        if not composed:
            suite["retail_conditional_edges"] = {hex(pc - stock.entry): sorted(hex(dst - stock.entry) for dst in dsts)
                                                 for pc, dsts in stock.edges.items()}
            if not stock.edges or any(len(values) != 2 for values in stock.edges.values()):
                raise ValueError("missing a retail conditional branch outcome")
            if report["negative_control"] is None:
                raise ValueError("the selected register-argument mutation was not detected")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", choices=CALLEES)
    parser.add_argument("source", type=Path)
    parser.add_argument("--receipt", type=Path, required=True)
    args = parser.parse_args()
    oracle_files = [HERE / "verify_policy.py", HERE / "policy.py", REMOVE,
                    *[HERE.parent / "leaf-campaign" / f for f in ("verify.py", "cases.py", "packet.py")]]
    data = dict(function=args.name, category=FAMILY, archive_sha256=DIGEST, member=MEMBER,
                section=".text." + args.name, source_sha256=sha256(args.source.read_bytes()).hexdigest(),
                emulator="Unicorn " + uc.__version__,
                oracle_sha256={str(path.relative_to(HERE.parent)): sha256(path.read_bytes()).hexdigest()
                               for path in oracle_files}, profiles=[label for label, *_ in PROFILES])
    with tempfile.TemporaryDirectory() as temp:
        try:
            code = verify(Path(temp), args.name, args.source, data)
        except (AssertionError, ValueError, OSError, subprocess.CalledProcessError, uc.UcError) as error:
            code = 1
            data["diagnostic"] = str(error)
    data["outcome"] = {0: "accepted", 1: "infrastructure_failure", 20: "compile_failure",
                       21: "link_failure", 22: "behavior_failure"}[code]
    args.receipt.write_text(json.dumps(data, indent=2) + "\n")
    print(args.name, data["outcome"], data.get("diagnostic", ""))
    raise SystemExit(code)


if __name__ == "__main__":
    main()
