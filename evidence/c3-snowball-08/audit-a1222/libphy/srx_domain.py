#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""Audit A-1222, libphy: exhaustive retail runs behind the set_rx_sense domain screen and proofs.

1. read_hw_noisefloor (phy_reg.o): runs the retail body for every value of the 12 low bits of its MMIO
   word (0x6001c08c), each with high bits 0, 0x5a5a5000 and 0xfffff000, and reports the result range
   (the claim: exactly [-1024, -1]).
2. set_rx_sense (phy_feature.o): runs the retail body for every (a0, noise floor) pair with a0 in
   [-99, -65] (what the default build's callers pass; phy_stub_returns.ARG_DOMAIN) and the noise floor
   in [-1024, -1] (35 x 1024 runs), with the read_hw_noisefloor call replaced by the value, and records
   every conditional branch's outcomes. Branch sites are the R_RISCV_BRANCH / R_RISCV_RVC_BRANCH
   relocation offsets; the outcome is the next pc. The branches read only a0 and the noise floor
   (registers s0, a4, a5 computed from them; the MMIO loads in between feed stores only), so this is
   the whole in-domain behaviour of every site.
3. A control: the same enumeration over every int8 a0 (-128..127) must reach both outcomes of each
   site the audit found two-way, so a site reported one-way in domain is not an artefact of the runner.

Reads the pinned archives from IDF_PATH (ESP-IDF v6.1.1); prints JSON. Retail bytes are read at run
time and never stored.

    uv run --script srx_domain.py [--json OUT]
"""
import argparse
import io
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from elftools.elf.elffile import ELFFile
from unicorn import Uc, UC_ARCH_RISCV, UC_MODE_RISCV32, UC_HOOK_CODE
from unicorn import riscv_const as rv

IDF = Path(os.environ.get("IDF_PATH", Path.home() / "esp/esp-idf"))
LIBPHY = IDF / "components/esp_phy/lib/esp32c3/libphy.a"
CODE, STACK, MMIO = 0x10000, 0x80000, 0x6001c000
BRANCH_TYPES = {16, 44}   # R_RISCV_BRANCH, R_RISCV_RVC_BRANCH


def member(name):
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["ar", "x", str(LIBPHY), name], cwd=d, check=True)
        return (Path(d) / name).read_bytes()


def section(obj, func):
    elf = ELFFile(io.BytesIO(obj))
    text = elf.get_section_by_name(f".text.{func}")
    rela = elf.get_section_by_name(f".rela.text.{func}")
    sites = sorted({r["r_offset"] for r in (rela.iter_relocations() if rela else ())
                    if r["r_info_type"] in BRANCH_TYPES})
    return text.data(), sites


def machine(code):
    uc = Uc(UC_ARCH_RISCV, UC_MODE_RISCV32)
    uc.mem_map(0, 0x2000)        # the return address 0x1000 (emu_start stops there)
    uc.mem_map(CODE, 0x10000)
    uc.mem_map(STACK - 0x10000, 0x20000)
    uc.mem_map(MMIO, 0x1000)
    uc.mem_write(CODE, code)
    return uc


def run_noisefloor(code, word):
    uc = machine(code)
    uc.mem_write(MMIO + 0x8c, (word & 0xFFFFFFFF).to_bytes(4, "little"))
    uc.reg_write(rv.UC_RISCV_REG_SP, STACK)
    uc.reg_write(rv.UC_RISCV_REG_RA, 0x1000)   # emu_start stops at until=0x1000
    uc.emu_start(CODE, 0x1000)
    v = uc.reg_read(rv.UC_RISCV_REG_A0) & 0xFFFFFFFF
    return v - (1 << 32) if v & 0x80000000 else v


def run_sense(uc, code_len, sites, a0, nf, seen):
    last = []

    def hook(u, addr, size, _):
        off = addr - CODE
        if off == 0x8:   # auipc ra / jalr ra: the read_hw_noisefloor call
            u.reg_write(rv.UC_RISCV_REG_A0, nf & 0xFFFFFFFF)
            u.reg_write(rv.UC_RISCV_REG_PC, CODE + 0x10)
            return
        if last and last[0] in sites:
            seen.setdefault(last[0], set()).add(off)
        last[:] = [off]
    h = uc.hook_add(UC_HOOK_CODE, hook)
    uc.mem_write(MMIO, bytes(0x1000))
    uc.reg_write(rv.UC_RISCV_REG_SP, STACK)
    uc.reg_write(rv.UC_RISCV_REG_RA, 0x1000)
    uc.reg_write(rv.UC_RISCV_REG_A0, a0 & 0xFFFFFFFF)
    uc.emu_start(CODE, 0x1000)
    uc.hook_del(h)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    a = ap.parse_args()
    nf_code, nf_sites = section(member("phy_reg.o"), "read_hw_noisefloor")
    assert not nf_sites, "read_hw_noisefloor is branch-free"
    values = [run_noisefloor(nf_code, hi | lo) for hi in (0, 0x5a5a5000, 0xfffff000) for lo in range(0x1000)]
    code, sites = section(member("phy_feature.o"), "set_rx_sense")
    uc = machine(code)
    dom, wide = {}, {}
    for a0 in range(-99, -64):
        for nf in range(-1024, 0):
            run_sense(uc, len(code), sites, a0, nf, dom)
    for a0 in range(-128, 128):
        for nf in range(-1024, 0, 7):
            run_sense(uc, len(code), sites, a0, nf, wide)
    out = {
        "read_hw_noisefloor": {"runs": len(values), "min": min(values), "max": max(values),
                               "distinct": len(set(values))},
        "set_rx_sense": {
            "sites": [hex(s) for s in sites],
            "in_domain": {hex(s): sorted(hex(t) for t in dom.get(s, ())) for s in sites},
            "in_domain_two_way": sum(len(dom.get(s, ())) == 2 for s in sites),
            "int8_control": {hex(s): sorted(hex(t) for t in wide.get(s, ())) for s in sites},
            "int8_two_way": sum(len(wide.get(s, ())) == 2 for s in sites),
        },
    }
    text = json.dumps(out, indent=1)
    if a.json:
        Path(a.json).write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
