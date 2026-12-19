#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.32", "unicorn==2.1.4"]
# ///
"""Compare an isolated candidate with the pinned retail RV32IMC function in Unicorn."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from elftools.elf.elffile import ELFFile
import unicorn as uc
from unicorn import riscv_const as rv

from cases import ARENA, ARENA_BYTES, BAND, IC, NVS_PTR, cases
from packet import DIGEST, TARGETS, sdk_archive, tool

HERE = Path(__file__).resolve().parent
CODE = 0x10000
STOP = 0x2fff0
STACK = 0x800000
INITIAL_SP = STACK + 0x3000
PRESERVED = (2, 3, 4, 8, 9, *range(18, 28))
# Replace one retail instruction at a documented relative PC as a negative control.
# NOP a write or change a returned predicate/channel. Original opcode is checked.
MUTATIONS = {
    "ieee80211_is_support_rate": (0x46, 0x4505, 0x4501, 2),
    "ieee80211_is_lr_only": (0x06, 0x00a03533, 0x00000513, 4),
    "ieee80211_setup_lr_rates": (0x42, 0x08650223, 0x00000013, 4),
    "ieee80211_add_dsparams": (0x0c, 0x00f50023, 0x00000013, 4),
    "ieee80211_add_rates": (0x14, 0x00f50023, 0x00000013, 4),
    "ieee80211_add_xrates": (0x14, 0x00e50023, 0x00000013, 4),
    "ieee80211_add_csa": (0x10, 0x00f50123, 0x00000013, 4),
    "ieee80211_regdomain_is_active_scan": (0x0e, 0x00c53513, 0x00b53513, 4),
    "ieee80211_add_supportedchannels": (0x30, 0x00f40123, 0x00000013, 4),
    "chm_mhz2num": (0x0c, 0x4539, 0x4501, 2),
}
# GNU objdump prints RV32 conditional branches only as beq/bne/blt/bge(u) and the
# zero-operand aliases beqz/bnez/bltz/bgez/bgtz/blez; it never emits the operand-
# swapped bgt/ble/bgtu/bleu (checked on the pinned archives, 2026-11-27), so this
# pattern sees every conditional branch.
BRANCH = re.compile(r"^\s*([0-9a-f]+):\s+[0-9a-f]+\s+(?:b(?:eq|ne|lt|ge)[uz]?|bgtz|blez)\s+", re.M)


def build(directory, target, candidate):
    name = TARGETS[target][0]
    (directory / "retail.o").write_bytes(subprocess.check_output(["ar", "p", sdk_archive(), name]))
    shutil.copyfile(candidate, directory / "candidate.c")
    cc = [tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-Os", "-msmall-data-limit=0",
          "-ffreestanding", "-fno-common", "-ffunction-sections", "-fdata-sections", "-c"]
    subprocess.run([*cc, HERE / "support.S", "-o", "support.o"], cwd=directory, check=True)
    ld = [tool("ld"), "-melf32lriscv", "--no-relax", "--gc-sections", "--require-defined", target, "-e", target,
          "-Ttext", hex(CODE), "--defsym", f"g_wifi_nvs={NVS_PTR}", "--defsym", f"g_ic={IC}",
          "--defsym", f"test_band={BAND}"]
    subprocess.run([*ld, "retail.o", "support.o", "-o", "retail.elf"], cwd=directory, check=True)
    for argv, code in [([*cc, f"-I{Path(candidate).resolve().parent}", "candidate.c", "-o", "candidate.o"], 20),
                       ([*ld, "candidate.o", "support.o", "-o", "candidate.elf"], 21)]:
        result = subprocess.run(argv, cwd=directory, capture_output=True, text=True)
        if result.returncode:
            return code, result.stderr.replace(str(directory), ".").strip()
    return 0, ""


LOG_SPEC = re.compile(r"%[-+ #0]*\d*(?:\.\d+)?(hh|h|ll|l|z|j|t)?([diouxXcspfgeEG%])")


class Machine:
    def __init__(self, path, target, track=False, mutate=False):
        self.cpu = uc.Uc(uc.UC_ARCH_RISCV, uc.UC_MODE_RISCV32)
        self.cpu.mem_map(CODE, 0x20000, uc.UC_PROT_READ | uc.UC_PROT_EXEC)
        self.cpu.mem_map(STACK, 0x4000, uc.UC_PROT_READ | uc.UC_PROT_WRITE)
        self.cpu.mem_map(ARENA, ARENA_BYTES, uc.UC_PROT_READ | uc.UC_PROT_WRITE)
        with path.open("rb") as stream:
            elf = ELFFile(stream)
            for section in elf.iter_sections():
                if section["sh_flags"] & 2 and section.data_size and section["sh_type"] != "SHT_NOBITS":
                    self.cpu.mem_write(section["sh_addr"], section.data())
            table = elf.get_section_by_name(".symtab")
            symbols = table.get_symbol_by_name(target)
            if not symbols or len(symbols) != 1 or symbols[0]["st_info"]["type"] != "STT_FUNC":
                raise ValueError(f"missing function {target} in {path.name}")
            entry = symbols[0]
            self.entry = entry["st_value"]
            self.size = entry["st_size"]
            band = table.get_symbol_by_name("chm_get_current_band")
            self.band_calls = []
            self.log_sites = []  # return addresses of wifi_log calls (not compared)
            if band:
                address = band[0]["st_value"]
                self.cpu.hook_add(uc.UC_HOOK_CODE, self.observe_band, begin=address, end=address)
            # Opt-in log fidelity: compare each wifi_log format and its printed values.
            log = table.get_symbol_by_name("wifi_log") if os.environ.get("C3_STRICT_LOGS") == "1" else None
            if log and log[0]["st_shndx"] != "SHN_UNDEF":
                address = log[0]["st_value"]
                self.cpu.hook_add(uc.UC_HOOK_CODE, self.observe_log, begin=address, end=address)
        self.edges = {}
        self.pending = None
        if track:
            dump = subprocess.check_output([tool("objdump"), "-d", "--disassemble=" + target, path], text=True)
            self.edges = {int(pc, 16): set() for pc in BRANCH.findall(dump)}
            self.cpu.hook_add(uc.UC_HOOK_CODE, self.observe_branch,
                              begin=self.entry, end=self.entry + self.size - 1)
        if mutate:
            offset, original, replacement, width = MUTATIONS[target]
            pc = self.entry + offset
            if self.cpu.mem_read(pc, width) != original.to_bytes(width, "little"):
                raise ValueError("negative-control opcode differs from the pinned image")
            self.cpu.mem_write(pc, replacement.to_bytes(width, "little"))

    def observe_branch(self, cpu, address, size, _):
        if self.pending is not None:
            self.edges[self.pending].add(address)
        self.pending = address if address in self.edges else None

    def c_string(self, address, limit=96):
        try:
            data = bytes(self.cpu.mem_read(address, limit))
        except uc.UcError:
            return f"<unmapped {address:#x}>"
        return data.split(b"\0", 1)[0].decode(errors="replace")

    def observe_log(self, cpu, address, size, _):
        """Record wifi_log(module, level, tag, fmt, ...) with its decoded arguments."""
        regs = [cpu.reg_read(rv.UC_RISCV_REG_A0 + i) for i in range(8)]
        fmt, values = self.decode_log(cpu, regs, 3)
        self.band_calls.append(("wifi_log", regs[0], regs[1], regs[2], fmt, tuple(values)))
        self.log_sites.append(cpu.reg_read(rv.UC_RISCV_REG_RA))

    def observe_log_write(self, cpu, address, size, _):
        """Record the OS adapter's _log_write(level, tag, fmt, ...) (ESP_LOG in the blobs)."""
        regs = [cpu.reg_read(rv.UC_RISCV_REG_A0 + i) for i in range(8)]
        fmt, values = self.decode_log(cpu, regs, 2)
        self.band_calls.append(("log_write", regs[0], self.c_string(regs[1]), 0, fmt, tuple(values)))
        self.log_sites.append(cpu.reg_read(rv.UC_RISCV_REG_RA))

    def decode_log(self, cpu, regs, fmt_index):
        """The format string at argument fmt_index and the values its conversions consume."""
        sp = cpu.reg_read(rv.UC_RISCV_REG_SP)
        fmt = self.c_string(regs[fmt_index], 512)
        slot = fmt_index + 1

        def word():
            nonlocal slot
            value = regs[slot] if slot < 8 else int.from_bytes(cpu.mem_read(sp + 4 * (slot - 8), 4), "little")
            slot += 1
            return value

        values = []
        for match in LOG_SPEC.finditer(fmt):
            length, conv = match.group(1) or "", match.group(2)
            if conv == "%":
                continue
            if length == "ll" or conv in "fgeEG":
                # 64-bit varargs (long long, and double: variadic floats are promoted)
                # start in an even register or slot; doubles are compared as raw bits.
                slot += slot & 1
                low, high = word(), word()
                values.append(low | high << 32)
            elif conv == "s":
                values.append(self.c_string(word()))
            else:
                values.append(word())
        return fmt, values

    def observe_band(self, cpu, address, size, _):
        # Observe the exact output buffer state when the external callback runs.
        self.band_calls.append(sha256(cpu.mem_read(ARENA, ARENA_BYTES)).hexdigest())

    def run(self, args, memory, index):
        cpu = self.cpu
        regs = [((0x9158ca1d * i) ^ (index * 0x9137)) & 0xffffffff for i in range(32)]
        regs[1] = STOP
        regs[2] = INITIAL_SP
        if getattr(self, "tp", None) is not None:
            regs[4] = self.tp
        regs[10:10 + min(len(args), 8)] = args[:8]
        for i in range(1, 32):
            cpu.reg_write(rv.UC_RISCV_REG_X0 + i, regs[i])
        cpu.mem_write(ARENA, memory)
        cpu.mem_write(STACK, bytes([index & 255]) * 0x4000)
        for slot, value in enumerate(args[8:]):
            cpu.mem_write(INITIAL_SP + 4 * slot, (value & 0xffffffff).to_bytes(4, "little"))
        self.pending = None
        self.band_calls.clear()
        self.log_sites.clear()
        # The entry register file, for stubs that model a callee that never returns
        # (rv32-capacity wave41: ppTask's pp_default_event_handler, opt-in).
        self.entry_regs = tuple(regs)
        # Opt-in per-target bound (rv32 verify.py INSTRUCTION_BOUNDS); 500000 everywhere else.
        try:
            cpu.emu_start(self.entry, STOP, count=getattr(self, "instruction_bound", 500000))
        except uc.UcError:
            # Opt-in fault outcome (rv32 verify.py FAULT_TARGETS): a hook recorded a load/store
            # access fault in the NULL region. The run ends there: return value 0, a
            # ("fault", kind, data address) marker appended to the call trace, and no
            # preserved-register check. Without a recorded fault the error propagates as before.
            fault = getattr(self, "fault_at", None)
            if fault is None:
                raise
            return (0, bytes(cpu.mem_read(ARENA, ARENA_BYTES)),
                    tuple(self.band_calls) + (("fault", fault[0], fault[1]),))
        # Opt-in hang outcome (rv32 verify.py HANG_TARGETS): a hook stopped the run at a self-jump
        # (an assert's `j .`). The run ends there: return value 0, a ("hang",) marker appended to
        # the call trace, and no preserved-register check (the frame never unwinds). Unset
        # everywhere else, so every other target runs exactly as before.
        if getattr(self, "hang_at", None) is not None:
            return (0, bytes(cpu.mem_read(ARENA, ARENA_BYTES)), tuple(self.band_calls) + (("hang",),))
        if cpu.reg_read(rv.UC_RISCV_REG_PC) != STOP:
            raise ValueError("function failed to return within the instruction bound")
        spoiled = [i for i in PRESERVED if cpu.reg_read(rv.UC_RISCV_REG_X0 + i) != regs[i]]
        if spoiled:
            raise ValueError(f"callee clobbered preserved registers {spoiled}")
        return (cpu.reg_read(rv.UC_RISCV_REG_A0), bytes(cpu.mem_read(ARENA, ARENA_BYTES)),
                tuple(self.band_calls))


def difference(expected, observed):
    left, right = expected[1], observed[1]
    changes = [i for i in range(len(left)) if left[i] != right[i]] if left != right else []
    return {
        "return_expected": expected[0], "return_observed": observed[0],
        "different_arena_bytes": len(changes),
        "first_arena_difference": changes[0] if changes else None,
        "band_callback_trace_equal": expected[2] == observed[2],
        **log_difference(expected[2], observed[2]),
    }


def log_difference(expected, observed):
    """Under C3_STRICT_LOGS, the logged calls of both traces, for diagnosis."""
    logged = lambda c: isinstance(c, tuple) and len(c) == 6 and c[0] in ("wifi_log", "log_write", "wifi_assert", "mesh_printf")
    left = [c for c in expected if logged(c)]
    right = [c for c in observed if logged(c)]
    if left == right:
        return {}
    def value(v):
        if isinstance(v, str):
            return v
        if isinstance(v, (bytes, bytearray)):
            return bytes(v).hex()
        try:
            return int(v)
        except (TypeError, ValueError):
            return repr(v)

    def as_json(calls):
        # Diagnostic only (the traces were already compared): some families record a 6-field
        # wifi_log entry whose last field is a scalar, not the decoded values.
        return [[c[4] if isinstance(c[4], str) else value(c[4]),
                 [value(v) for v in c[5]] if isinstance(c[5], (tuple, list)) else value(c[5])]
                for c in calls]
    return {"retail_logs": as_json(left), "candidate_logs": as_json(right)}


def verify(directory, name, candidate, receipt):
    code, reason = build(directory, name, candidate)
    if code:
        receipt["diagnostic"] = reason
        return code
    retail = Machine(directory / "retail.elf", name, track=True)
    mutant = Machine(directory / "retail.elf", name, mutate=True)
    replacement = Machine(directory / "candidate.elf", name)
    receipt["negative_control"] = None
    receipt["cases_compared"] = 0
    for label in ["retail", "candidate"]:
        receipt[label + "_elf_sha256"] = sha256((directory / (label + ".elf")).read_bytes()).hexdigest()
    for index, (args, memory) in enumerate(cases(name)):
        reference = retail.run(args, memory, index)
        if receipt["negative_control"] is None:
            result = mutant.run(args, memory, index)
            if result != reference:
                receipt["negative_control"] = {
                    "case": index, "instruction_offset": MUTATIONS[name][0],
                    **difference(reference, result),
                }
        try:
            observed = replacement.run(args, memory, index)
        except (uc.UcError, ValueError) as exc:
            receipt.update(case=index, error=str(exc))
            return 22
        receipt["cases_compared"] += 1
        if reference != observed:
            receipt.update(case=index, mismatch=difference(reference, observed))
            return 22
    if not receipt["cases_compared"] or receipt["negative_control"] is None:
        raise ValueError("insensitive fixture: no observed negative-control mismatch")
    receipt["conditional_branch_edges"] = {
        hex(pc - retail.entry): sorted(hex(address - retail.entry) for address in targets)
        for pc, targets in retail.edges.items()
    }
    missing = [hex(pc - retail.entry) for pc, targets in retail.edges.items() if len(targets) != 2]
    if missing:
        raise ValueError(f"missing retail branch outcomes at {missing}")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", choices=TARGETS)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--receipt", required=True, type=Path)
    args = parser.parse_args()
    name = args.name
    receipt = {
        "function": name, "archive_sha256": DIGEST, "member": TARGETS[name][0],
        "section": ".text." + name, "emulator": "unicorn " + uc.__version__,
        "source_sha256": sha256(args.candidate.read_bytes()).hexdigest(),
        "oracle_files": {p: sha256((HERE / p).read_bytes()).hexdigest()
                         for p in ["packet.py", "verify.py", "cases.py", "support.S"]},
    }
    with tempfile.TemporaryDirectory() as directory:
        try:
            code = verify(Path(directory), name, args.candidate, receipt)
        except (OSError, ValueError, subprocess.CalledProcessError, uc.UcError) as exc:
            code = 1
            receipt["diagnostic"] = str(exc)
    receipt["outcome"] = {0: "accepted", 1: "infrastructure_failure", 20: "compile_failure",
                          21: "link_failure", 22: "behavior_failure"}[code]
    args.receipt.write_text(json.dumps(receipt, indent=2) + "\n")
    print(f"{name}: {receipt['outcome']}, {receipt.get('cases_compared', 0)} RV32 comparisons")
    raise SystemExit(code)


if __name__ == "__main__":
    main()
