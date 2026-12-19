#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""libphy group B (pll/rx-table tracking bodies): who can set the BT pll-track flag, and when the
controller task can reach its gate. Regenerates pll-track-scan.out.txt:

    python3 -B evidence/c3-snowball-08/libphy/pll-track-scan.py ROM_ELF > pll-track-scan.out.txt

ROM_ELF is ESP-IDF's esp32c3_rev3_rom.elf (esp-rom-elfs). The 17 archives come from
sdk/c3-radio-archives.sha256, under IDF_PATH (default ~/esp/esp-idf), each checked against its pin.
Needs riscv32-esp-elf-objdump on PATH.

The flag is byte 0 of sdk_cfg_priv_opts_extend, returned by r_sdk_cfg_priv_opts_ext_get, which is
slot 61 (+244) of the controller's r_plf_funcs table. The scan reports:
1. every relocation, in every pinned archive, against the flag object, its getter, the setter
   sdk_config_extend_set_pll_track and the table image r_plf_funcs_ro;
2. the flag object's initial bytes (.data);
3. every call through r_plf_funcs slot 61 (flag getter), slot 10 (r_btdm_task_post) and slot 11
   (r_btdm_task_post_from_isr), register-tracked from a load of r_plf_funcs_p, and every direct call
   to those functions (the flash-only controller calls them directly), with the constant message
   number in a0 where there is one, in every pinned archive and in ROM;
4. in sdk_config.o of both controller variants, every function using the getter's local anchor
   (.LANCHOR0, i.e. the flag object), with its loads and stores through it.
Known positives: sdk_config_extend_set_pll_track (slot 61, the writer) and btdm_rw_run (slot 61, the
gate) must appear, and btdm_controller_enable must post message 9."""
import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SYMBOLS = ("sdk_cfg_priv_opts_extend", "r_sdk_cfg_priv_opts_ext_get", "sdk_config_extend_set_pll_track",
           "r_plf_funcs_ro")
SLOTS = {10: "r_btdm_task_post", 11: "r_btdm_task_post_from_isr", 61: "r_sdk_cfg_priv_opts_ext_get"}
# the same functions called directly (the flash-only controller calls them without the table)
DIRECT = {"r_btdm_task_post": 10, "r_btdm_task_post_impl": 10, "r_btdm_task_post_hack": 10,
          "r_btdm_task_post_from_isr": 11, "r_btdm_task_post_from_isr_impl": 11,
          "r_btdm_task_post_from_isr_hack": 11, "r_sdk_cfg_priv_opts_ext_get": 61}
NOT_WRITES = {"sw", "sb", "sh", "jalr", "jr", "j", "beqz", "bnez", "beq", "bne", "blt", "bge", "bltu",
              "bgeu", "ret", "bltz", "bgez", "blez", "bgtz"}


def objdump(*args):
    return subprocess.run(["riscv32-esp-elf-objdump", *args], check=True, capture_output=True,
                          text=True).stdout


def slot_calls(text, rom):
    """(function, slot, a0) for each jalr/jr through an r_plf_funcs slot in SLOTS."""
    lines = text.splitlines()
    out, fn, ptr, tab, a0 = [], None, set(), {}, None
    for i, line in enumerate(lines):
        m = re.match(r"^[0-9a-f]+ <([^>]*)>:$", line)
        if m:
            if not m.group(1).startswith("."):
                fn, ptr, tab, a0 = m.group(1), set(), {}, None
            continue
        call = re.search(r"R_RISCV_CALL(?:_PLT)?\t(\S+)", line)
        if call and call.group(1) in DIRECT:
            out.append((fn, DIRECT[call.group(1)], a0, "direct"))
            continue
        ins = re.search(r"\t(\w[\w.]*)\t([^#<]*)", line)
        if not ins:
            continue
        op, args = ins.group(1), [a.strip() for a in ins.group(2).split(",")]
        dst = args[0] if args else None
        if op == "lw" and len(args) == 2:
            is_ptr = ("<r_plf_funcs_p>" in line if rom else
                      i + 1 < len(lines) and "R_RISCV_LO12_I\tr_plf_funcs_p" in lines[i + 1])
            if is_ptr:
                ptr.add(dst)
                tab.pop(dst, None)
                continue
            mm = re.match(r"(-?\d+)\((\w+)\)", args[1])
            if mm and mm.group(2) in ptr:
                tab[dst] = int(mm.group(1))
                ptr.discard(dst)
                continue
        if op in ("jalr", "jr") and args and args[-1] in tab:
            slot = tab[args[-1]] // 4
            if slot in SLOTS:
                out.append((fn, slot, a0, "table"))
        if op == "li" and dst == "a0":
            a0 = args[1]
        elif dst == "a0" and op not in NOT_WRITES:
            a0 = None
        if dst and op not in NOT_WRITES:
            ptr.discard(dst)
            tab.pop(dst, None)
    return sorted(set(out), key=lambda h: (h[1], h[0], str(h[2]), h[3]))


def anchor_users(member_dis, member_relocs):
    """functions in the flag's defining object that use the getter's local anchor, with their access"""
    getter_sections = [sec for sec, sym in member_relocs if sym.startswith(".LANCHOR")
                       and sec in GETTER_SECTIONS]
    anchors = {sym for sec, sym in member_relocs if sec in getter_sections and sym.startswith(".LANCHOR")}
    users = sorted({sec for sec, sym in member_relocs if sym in anchors})
    out = []
    for sec in users:
        body = re.search(r"Disassembly of section " + re.escape(sec) + r":\n(.*?)(?=\nDisassembly of section |\Z)",
                         member_dis, re.S)
        name = re.search(r"<([^.>][^>]*)>:", body.group(1)).group(1) if body else sec
        access = []
        if body:
            for line in body.group(1).splitlines():
                m = re.search(r"\t(sb|sh|sw|lbu|lb|lhu|lh|lw)\t(\w+),(-?\d+)\((\w+)\)", line)
                if m:
                    access.append(f"{m.group(1)} {m.group(3)}({m.group(4)})")
        out.append((name, sorted(set(anchors)), access))
    return out


GETTER_SECTIONS = {".iram1.1", ".text.r_sdk_cfg_priv_opts_ext_get"}


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    idf = Path(os.environ.get("IDF_PATH", Path.home() / "esp/esp-idf"))
    pins = [line.split() for line in (ROOT / "sdk/c3-radio-archives.sha256").read_text().splitlines() if line.strip()]
    print("# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>")
    print("# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0")
    print("# pll-track flag scan (evidence/c3-snowball-08/libphy/pll-track-scan.py)")
    print(f"# archives: {len(pins)} pinned (sdk/c3-radio-archives.sha256), each sha256-checked")
    for want, rel in pins:
        path = idf / rel
        if hashlib.sha256(path.read_bytes()).hexdigest() != want:
            raise SystemExit(f"{rel}: not the pinned archive")
        relocs = objdump("-r", str(path))
        member, refs = None, []
        for line in relocs.splitlines():
            m = re.match(r"^(\S+\.o):\s+file format", line)
            if m:
                member = m.group(1)
            m = re.match(r"^RELOCATION RECORDS FOR \[(.*)\]:", line)
            if m:
                section = m.group(1)
            parts = line.split()
            if len(parts) == 3 and parts[2] in SYMBOLS:
                refs.append(f"{member} {section} -> {parts[2]}")
        calls = slot_calls(objdump("-dr", "--no-show-raw-insn", str(path)), rom=False)
        if not refs and not calls:
            continue
        print(f"\n## {rel}")
        for r in sorted(set(refs)):
            print(f"  ref   {r}")
        for fn, slot, a0, how in calls:
            print(f"  call  {fn}: slot {slot} ({SLOTS[slot]}, {how}) a0={a0 if a0 is not None else '-'}")
        if rel.endswith("/libbtdm_app.a") or rel.endswith("/libbtdm_app_flash.a"):
            member = subprocess.run(["riscv32-esp-elf-ar", "p", str(path), "sdk_config.o"], check=True,
                                    capture_output=True).stdout
            tmp = Path(os.environ.get("TMPDIR", "/tmp")) / f"pll-track-scan-{os.getpid()}.o"
            tmp.write_bytes(member)
            try:
                mrel, section = [], None
                for line in objdump("-r", str(tmp)).splitlines():
                    m = re.match(r"^RELOCATION RECORDS FOR \[(.*)\]:", line)
                    if m:
                        section = m.group(1)
                    parts = line.split()
                    if len(parts) == 3 and parts[1].startswith("R_RISCV"):
                        mrel.append((section, parts[2]))
                for name, anchors, access in anchor_users(objdump("-dr", "--no-show-raw-insn", str(tmp)), mrel):
                    print(f"  anchor sdk_config.o {name} uses {','.join(anchors)} (getter's anchor): {', '.join(access) or 'address only'}")
            finally:
                tmp.unlink()
            data = objdump("-s", "-j", ".data.sdk_cfg_priv_opts_extend", str(path))
            words = re.findall(r"^ 0000 ([0-9a-f ]+?)\s{2}", data, re.M)
            print(f"  init  sdk_cfg_priv_opts_extend .data bytes: {' '.join(words) if words else 'not found'}")
    rom = sys.argv[1]
    calls = slot_calls(objdump("-d", "--no-show-raw-insn", rom), rom=True)
    print(f"\n## ROM ({Path(rom).name}): {len(calls)} calls through slots {sorted(SLOTS)}")
    for fn, slot, a0, how in calls:
        print(f"  call  {fn}: slot {slot} ({SLOTS[slot]}, {how}) a0={a0 if a0 is not None else '-'}")
    print("\n# ROM has no symbol for sdk_cfg_priv_opts_extend (an app .data object); it can reach the flag"
          " only through slot 61.")


if __name__ == "__main__":
    main()
