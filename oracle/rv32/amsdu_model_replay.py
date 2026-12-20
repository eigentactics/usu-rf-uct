#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""Replay wave27_callbacks.amsdu_helper_model against the retail A-MSDU helpers.

Grading cannot catch an error in the model, because retail and candidate see the same model
value (review 54). This script links the retail ieee80211_amsdu_{send,length,encap}_check and
the real ieee80211_classify from the pinned libnet80211.a with small stubs. Only
ieee80211_search_node is stubbed: it returns the posited node N of
evidence/c3-snowball-08/libnet80211/strength-out/AMSDU-CASES.md. The script then runs every
state of a grid on both the retail helpers and the model, and compares the results. States
the model refuses (it raises) are counted, not compared. The method follows review 54's
harness (~/scratch/review-54/harness/replay.py and stubs.S).

    . $IDF_PATH/export.sh
    uv run --script oracle/rv32/amsdu_model_replay.py [--node-flags 0x80002] [--acm 0]

Prints one JSON line {compared, refused, mismatches, node_flags, acm}. It exits 1 if a
compared state differs and 2 if the setup fails.
"""
import argparse
import hashlib
import itertools
import json
import os
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True  # never replay a stale compiled model
sys.path.insert(0, str(HERE))
import wave27_callbacks as w27  # noqa: E402

ARCHIVE = "components/esp_wifi/lib/esp32c3/libnet80211.a"
ARCHIVE_SHA256 = "ce1d11b74e544258c206275be6176366a24528e53190dd8fa310f78436791290"
HELPERS = ("ieee80211_amsdu_send_check", "ieee80211_amsdu_length_check", "ieee80211_amsdu_encap_check")

STUBS = r"""
  .section .text.stubs,"ax"
  .option norelax
  .globl ieee80211_search_node
ieee80211_search_node:          # the posited node N at 0x20000000; writes nothing
  lui a0, 0x20000
  ret
  .globl roundup2
roundup2:                       # (x + a - 1) & -a
  add a0, a0, a1
  addi a0, a0, -1
  neg a1, a1
  and a0, a0, a1
  ret
  .globl memcmp
memcmp:
  beqz a2, 2f
1: lbu t0,0(a0)
  lbu t1,0(a1)
  bne t0,t1,3f
  addi a0,a0,1
  addi a1,a1,1
  addi a2,a2,-1
  bnez a2,1b
2: li a0,0
  ret
3: sub a0,t0,t1
  ret
  .globl ic_trc_set_per_pkt_rate
ic_trc_set_per_pkt_rate:
  ret
  .globl wifi_log
wifi_log:
  ret
  .globl __bswapsi2
__bswapsi2:
  srli t0,a0,24
  srli t1,a0,8
  li t2,0xff00
  and t1,t1,t2
  or t0,t0,t1
  and t1,a0,t2
  slli t1,t1,8
  or t0,t0,t1
  slli t1,a0,24
  or a0,t0,t1
  ret
  .globl g_ic
  .section .bss.gic,"aw"
g_ic: .space 1024
"""
LINK = ("SECTIONS { . = 0x40000000; .text : { *(.text*) } . = 0x3fc00000; "
        ".data : { *(.data* .sdata* .rodata* .srodata*) } .bss : { *(.bss* .sbss*) } }\n")

NODE, VAP, STACK_TOP, RET = 0x20000000, 0x20004000, 0x3000F000, 0x3000FFF0
ARENA = 0x00400000


def tool(name):
    return "riscv32-esp-elf-" + name


def build(work):
    idf = os.environ.get("IDF_PATH")
    if not idf:
        raise SystemExit("IDF_PATH is not set (source ESP-IDF v6.1.1's export.sh)")
    archive = Path(idf) / ARCHIVE
    if hashlib.sha256(archive.read_bytes()).hexdigest() != ARCHIVE_SHA256:
        raise SystemExit(f"{archive}: not the pinned libnet80211.a")
    run = lambda *a: subprocess.run(a, cwd=work, check=True, capture_output=True)
    run(tool("ar"), "x", str(archive), "ieee80211_output.o")
    run(tool("objcopy"), "--weaken-symbol=ieee80211_search_node", "ieee80211_output.o", "out_w.o")
    (work / "stubs.S").write_text(STUBS)
    (work / "link.ld").write_text(LINK)
    run(tool("as"), "-march=rv32imc", "-o", "stubs.o", "stubs.S")
    roots = [arg for h in HELPERS + ("ieee80211_classify",) for arg in ("-u", h)]
    run(tool("ld"), "-T", "link.ld", "--gc-sections", "-e", HELPERS[0], *roots, "stubs.o", "out_w.o", "-o", "h.elf")
    return work / "h.elf"


class Retail:
    def __init__(self, elf_path, flags, acm):
        from elftools.elf.elffile import ELFFile
        from unicorn import Uc, UC_ARCH_RISCV, UC_MODE_RISCV32
        from unicorn import riscv_const as rc
        self.rc, self.Uc, self.arch = rc, Uc, (UC_ARCH_RISCV, UC_MODE_RISCV32)
        elf = ELFFile(open(elf_path, "rb"))
        self.syms = {s.name: s["st_value"] for s in elf.get_section_by_name(".symtab").iter_symbols()}
        self.segments = [(seg["p_vaddr"], seg.data()) for seg in elf.iter_segments()
                         if seg["p_type"] == "PT_LOAD" and seg["p_filesz"]]
        self.flags, self.acm = flags, acm

    def machine(self, blocks):
        mu = self.Uc(*self.arch)
        for base in (0x40000000, 0x3FC00000, 0x20000000, ARENA, 0x30000000):
            mu.mem_map(base, 0x10000)
        for addr, data in self.segments:
            mu.mem_write(addr, data)
        node = bytearray(1008)
        struct.pack_into("<I", node, 0, VAP)
        struct.pack_into("<I", node, 12, self.flags)
        node[151] = self.acm
        mu.mem_write(NODE, bytes(node))
        mu.mem_write(VAP, bytes(1024))  # vap+312 == 0: the STA interface
        for addr, data in blocks:
            mu.mem_write(addr, data)
        return mu

    def call(self, name, a0, a1, blocks):
        rc = self.rc
        mu = self.machine(blocks)
        mu.reg_write(rc.UC_RISCV_REG_A0, a0)
        mu.reg_write(rc.UC_RISCV_REG_A1, a1)
        mu.reg_write(rc.UC_RISCV_REG_SP, STACK_TOP)
        mu.reg_write(rc.UC_RISCV_REG_RA, RET)
        mu.emu_start(self.syms[name], RET, count=100000)
        return mu, mu.reg_read(rc.UC_RISCV_REG_A0)


def eb(slot, length, ifx, tid, ethertype, word0=0x2000, multicast=False):
    """An eb at ARENA + slot * 0x400 with its lldesc, buffer and txdesc; returns (address, blocks)."""
    base = ARENA + slot * 0x400
    e, ll, tx, buf = base, base + 0x80, base + 0xC0, base + 0x100
    frame = bytearray(32)
    frame[0:6] = bytes([0x03 if multicast else 0x02, 0xA5, 0xA5, 0, 0, 1])
    frame[12:14] = ethertype.to_bytes(2, "big")
    # +20 (classify's ethertype under txdesc word0 bit 15) differs from +12, so a model reading the
    # wrong offset shows (review 54, mutation M3)
    frame[20:22] = (ethertype ^ 0x888E).to_bytes(2, "big")
    ebb = bytearray(48)
    struct.pack_into("<I", ebb, 4, ll)
    struct.pack_into("<H", ebb, 22, length)
    struct.pack_into("<I", ebb, 44, tx)
    txd = bytearray(24)
    struct.pack_into("<I", txd, 0, word0)
    struct.pack_into("<I", txd, 4, tid)
    struct.pack_into("<I", txd, 16, ifx << 19)
    return e, [(e, bytes(ebb)), (ll, struct.pack("<II", 0, buf)), (buf, bytes(frame)), (tx, bytes(txd))]


def states():
    for length, et, word0, tid in itertools.product((60, 1500, 1542, 1543), (0, 0x888E, 0x0800),
                                                    (0, 0x2000, 0x4000, 0x8000, 0xA000), (0, 3)):
        a, blocks = eb(0, length, 0, tid, et, word0)
        yield "ieee80211_amsdu_send_check", a, 0, blocks
    for length, acc in itertools.product((44, 46, 50, 60, 800, 1500, 1542), (0, 68, 72, 808, 1480, 1500, 0xFFF0)):
        a, blocks = eb(0, length, 0, 0, 0)
        yield "ieee80211_amsdu_length_check", a, acc, blocks
    for (tifx, ttid), (qifx, qword0, qmc, qet) in itertools.product(
            itertools.product((0, 1), (0, 3)),
            itertools.product((0, 1), (0, 0x2000), (False, True), (0, 0x888E))):
        t, tb = eb(0, 60, tifx, ttid, 0)
        q, qb = eb(1, 50, qifx, 0, qet, qword0, qmc)
        yield "ieee80211_amsdu_encap_check", t, q, tb + qb


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--node-flags", type=lambda s: int(s, 0), default=0x80002)
    ap.add_argument("--acm", type=lambda s: int(s, 0), default=0)
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as work:
        try:
            retail = Retail(build(Path(work)), a.node_flags, a.acm)
        except (subprocess.CalledProcessError, OSError) as exc:
            print(json.dumps({"error": str(exc)}))
            raise SystemExit(2)
        compared = refused = 0
        mismatches = []
        for name, a0, a1, blocks in states():
            mu, got = retail.call(name, a0, a1, blocks)
            fresh = retail.machine(blocks)  # the model reads the state the helper was called with
            rd32 = lambda addr: int.from_bytes(fresh.mem_read(addr, 4), "little")
            rd8 = lambda addr: fresh.mem_read(addr, 1)[0]
            try:
                want = w27.amsdu_helper_model(name, a0, a1, rd32, rd8)
            except ValueError:
                refused += 1
                continue
            compared += 1
            if want != got:
                mismatches.append({"name": name, "a0": hex(a0), "a1": hex(a1), "model": want, "retail": got})
    print(json.dumps({"compared": compared, "refused": refused, "mismatches": mismatches,
                      "node_flags": hex(a.node_flags), "acm": a.acm}))
    raise SystemExit(1 if mismatches else 0)


if __name__ == "__main__":
    main()
