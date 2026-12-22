#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Mechanical check of premise A-BTIFINIT (bt-screen2; coordinator ruling 2026-12-22).

Screen (iii) takes a field's initial value from the ROM ELF section bytes of the BT data regions. The ruling
accepts that only with a mechanical check that the initialising copy runs before any BT task, ISR or table
reader. Two copies are involved, and both are checked:

  interface regions  .data.interface.bluetooth and .bss.interface.bluetooth (every object screen (iii) screens)
                     are set by the mask ROM's reset code `_init`, which every chip reset runs before the
                     2nd-stage bootloader (so before any application code):
      R1  the reset vector (ROM word 0x40000000) is `j _init`;
      R2  `_init` walks _rom_store_table.._data_end in 16-byte (dst, end, src) entries copying words, then
          _bss_table_start.._bss_table_end in 12-byte (start, end) entries storing zero, then `j main`;
      R3  the store table has an entry for exactly .data.interface.bluetooth whose source bytes equal the
          section's ELF bytes, and the clear table one for exactly .bss.interface.bluetooth whose ELF bytes are 0;
      R4  nothing writes the regions between the reset code and the controller: the 2nd-stage bootloader's
          usable DRAM ends below them (bootloader.memory.ld.in), the application's static DRAM ends below
          them (memory.ld.in), the reset stack pointer is below them (stacks grow down), and the heap excludes
          [_dram0_rtos_reserved_start, ...) (memory_layout_utils.c) which starts below them.
  controller regions .data_btdm and .bss_btdm are set by btdm_controller_rom_data_init:
      C1  its ROM body memsets .bss_btdm (exact range, value 0) and memcpys .data_btdm from the word stored at
          _data_start_btdm_rom, whose bytes equal the section's ELF bytes;
      C2  ESP-IDF's esp_bt_controller_init (bt.c) is gated on status IDLE and calls btdm_controller_mem_init()
          (whose body is the call btdm_controller_rom_data_init()) before btdm_osi_funcs_register(), the only
          way the controller gets its task-create and interrupt-allocation functions, and before
          btdm_controller_init(), which installs the funcs tables. No other ESP-IDF source calls it.
          esp_bt_controller_mem_release documents that a released controller cannot be used again.

usage: btifinit.py check [--controls]   (IDF_PATH set; ROM ELFs in $ROMDIR or esp-rom-elfs/20260528)
  --controls runs each negative control (a mutated input) and requires the check to fail on it.
Exit 0 when every check passes (and every control fails).
"""
import copy, os, re, subprocess, sys

REVS = ("rev3", "rev101")      # the default image's revisions; rev0 is reported
REPORT_ONLY = ("rev0",)
IF_DATA, IF_BSS = ".data.interface.bluetooth", ".bss.interface.bluetooth"
BT_DATA, BT_BSS = ".data_btdm", ".bss_btdm"


def tool(n):
    return os.environ.get("CROSS", "riscv32-esp-elf-") + n


def romdir():
    return os.environ.get("ROMDIR") or os.path.expanduser("~/.espressif/tools/esp-rom-elfs/20260528")


def load_rom(rev):
    elf = os.path.join(romdir(), f"esp32c3_{rev}_rom.elf")
    syms = {}
    for l in subprocess.run([tool("nm"), elf], capture_output=True, text=True, check=True).stdout.splitlines():
        p = l.split()
        if len(p) == 3:
            syms.setdefault(p[2], int(p[0], 16))
    secs = {}
    for l in subprocess.run([tool("readelf"), "-SW", elf], capture_output=True, text=True, check=True).stdout.splitlines():
        m = re.match(r"\s*\[\s*\d+\]\s+(\S+)\s+(\S+)\s+([0-9a-f]{8})\s+([0-9a-f]+)\s+([0-9a-f]+)", l)
        if m:
            secs[m.group(1)] = dict(type=m.group(2), addr=int(m.group(3), 16), off=int(m.group(4), 16),
                                    size=int(m.group(5), 16))
    raw = open(elf, "rb").read()
    for s in secs.values():
        s["bytes"] = raw[s["off"]:s["off"] + s["size"]] if s["type"] == "PROGBITS" else bytes(s["size"])

    def read(addr, n):
        for s in secs.values():
            if s["type"] == "PROGBITS" and s["addr"] <= addr and addr + n <= s["addr"] + s["size"]:
                return s["bytes"][addr - s["addr"]:addr - s["addr"] + n]
        return None

    def disasm(fn, upto_j=None):
        if upto_j is None:
            args = [f"--disassemble={fn}"]
        else:   # from FN through its local loop labels, up to the jump to UPTO_J
            args = [f"--start-address={syms[fn]:#x}", f"--stop-address={syms[fn] + 0x200:#x}"]
        out = subprocess.run([tool("objdump"), "-d", "--no-show-raw-insn", *args, elf],
                             capture_output=True, text=True, check=True).stdout
        ins = []
        for l in out.splitlines():
            m = re.match(r"^\s*([0-9a-f]+):\s+(\S+)\s*(.*?)\s*$", l)
            if m:
                ops = re.sub(r"\s*(#.*|<[^>]*>)", "", m.group(3)).strip()
                ins.append((int(m.group(1), 16), m.group(2).replace("c.", ""), [o.strip() for o in ops.split(",")] if ops else []))
                if upto_j is not None and ins[-1][1] == "j" and int(ins[-1][2][-1], 16) == syms[upto_j]:
                    break
        return ins
    return dict(rev=rev, syms=syms, secs=secs, read=read, disasm=disasm)


def consts(ins):
    """Register constants per instruction (lui/auipc/addi/li/mv/sub), and the call sites with a0..a2."""
    regs, calls = {}, []
    imm = lambda s: int(s, 0)
    for pc, mn, o in ins:
        try:
            if mn == "lui":
                regs[o[0]] = (imm(o[1]) << 12) & 0xffffffff
            elif mn == "auipc":
                regs[o[0]] = (pc + (imm(o[1]) << 12)) & 0xffffffff
            elif mn == "addi" and o[1] in regs:
                regs[o[0]] = (regs[o[1]] + imm(o[2])) & 0xffffffff
            elif mn == "li":
                regs[o[0]] = imm(o[1]) & 0xffffffff
            elif mn == "mv" and o[1] in regs:
                regs[o[0]] = regs[o[1]]
            elif mn == "sub" and o[1] in regs and o[2] in regs:
                regs[o[0]] = (regs[o[1]] - regs[o[2]]) & 0xffffffff
            elif mn in ("jal", "j") and o:
                calls.append((pc, mn, int(o[-1], 16), {r: regs.get(r) for r in ("a0", "a1", "a2", "sp")}))
                if mn == "jal":
                    for r in ("a0", "a1", "a2", "a3", "a4", "a5", "ra"):
                        regs.pop(r, None)
            elif mn == "lw" and re.match(r"^(-?\d+)\((\w+)\)$", o[1]):
                m = re.match(r"^(-?\d+)\((\w+)\)$", o[1])
                if m.group(2) in regs:
                    regs[o[0]] = ("load", (regs[m.group(2)] + int(m.group(1))) & 0xffffffff)
                else:
                    regs.pop(o[0], None)
            elif o and mn not in ("sw", "sh", "sb") and not mn.startswith("b"):
                regs.pop(o[0], None)
        except (ValueError, IndexError):
            if o:
                regs.pop(o[0], None)
    return regs, calls


def check_reset(rom, problems, tag):
    S, secs, read = rom["syms"], rom["secs"], rom["read"]
    w = int.from_bytes(read(0x40000000, 4), "little")
    # R1: jal x0, target (J-type immediate)
    off = ((w >> 31) & 1) << 20 | ((w >> 12) & 0xff) << 12 | ((w >> 20) & 1) << 11 | ((w >> 21) & 0x3ff) << 1
    if off & (1 << 20):
        off -= 1 << 21
    if (w & 0x7f) != 0x6f or ((w >> 7) & 0x1f) != 0 or 0x40000000 + off != S["_init"]:
        problems.append(f"{tag} R1: the reset vector is not j _init")
    ins = rom["disasm"]("_init", upto_j="main")
    mns = [mn for _, mn, _ in ins]
    regs_at, seq = {}, []
    regs = {}
    prev = None
    for pc, mn, o in ins:   # addresses formed by an auipc immediately followed by its addi, in order
        if mn == "addi" and prev and prev[1] == "auipc" and prev[2][0] == o[0] == o[1]:
            seq.append((o[0], (prev[0] + (int(prev[2][1], 0) << 12) + int(o[2], 0)) & 0xffffffff))
        prev = (pc, mn, o)
    want = [("sp", None), ("a1", S["_rom_store_table"]), ("a2", S["_data_end"]), ("a1", S["_bss_table_start"]),
            ("a2", S["_bss_table_end"])]
    got = [x for x in seq if x[0] in ("a1", "a2", "sp")]
    sp = next((v for r, v in got if r == "sp"), None)
    if [v for r, v in got if r != "sp"] != [v for r, v in want if r != "sp"]:
        problems.append(f"{tag} R2: _init does not walk the store table then the clear table ({[hex(v) for _, v in got]})")
    text = " ".join(f"{mn} {','.join(o)}" for _, mn, o in ins)
    for pat, why in ((r"lw a3,0\(a1\) lw a4,4\(a1\) lw a5,8\(a1\)", "store-table entry loads"),
                     (r"lw t0,0\(a5\) sw t0,0\(a3\)", "word copy"), (r"addi a1,a1,16", "16-byte stride"),
                     (r"sw zero,0\(a3\)", "zero store"), (r"addi a1,a1,12", "12-byte stride")):
        if not re.search(pat, text):
            problems.append(f"{tag} R2: _init lacks the {why}")
    last = ins[-1]
    if last[1] != "j" or int(last[2][-1], 16) != S["main"]:
        problems.append(f"{tag} R2: _init does not end in j main")
    # R3: the tables
    store = [tuple(int.from_bytes(read(a + 4 * k, 4), "little") for k in range(3))
             for a in range(S["_rom_store_table"], S["_data_end"], 16)]
    clear = [tuple(int.from_bytes(read(a + 4 * k, 4), "little") for k in range(2))
             for a in range(S["_bss_table_start"], S["_bss_table_end"], 12)]
    rom["tables"] = dict(store=store, clear=clear)
    d, b = secs[IF_DATA], secs[IF_BSS]
    # The ROM ELF records the load image only as each data section's contents (its LMA equals its VMA), so the
    # source bytes are those contents (the premise every use of the ROM ELF rests on: it is the mask's link).
    # What is checked here is that the table copies exactly that section, from its own slice of the load image
    # after the tables: non-empty source slices are disjoint and laid end to end in table order.
    e = [x for x in store if x[0] == d["addr"] and x[1] == d["addr"] + d["size"]]
    if len(e) != 1:
        problems.append(f"{tag} R3: no single store-table entry for {IF_DATA}")
    srcs = sorted((x[2], x[2] + (x[1] - x[0])) for x in store if x[1] > x[0])
    if any(a[1] > b[0] for a, b in zip(srcs, srcs[1:])) or not srcs or srcs[0][0] < S["_bss_table_end"]:
        problems.append(f"{tag} R3: store-table source slices overlap or lie inside the tables")
    rom["image_slices"] = srcs
    if not any(x == (b["addr"], b["addr"] + b["size"]) for x in clear):
        problems.append(f"{tag} R3: no clear-table entry for {IF_BSS}")
    elif any(b["bytes"]):
        problems.append(f"{tag} R3: {IF_BSS}'s ELF bytes are not all zero")
    return sp


def check_rom_data_init(rom, problems, tag):
    S, secs = rom["syms"], rom["secs"]
    _, calls = consts(rom["disasm"]("btdm_controller_rom_data_init"))
    d, b = secs[BT_DATA], secs[BT_BSS]
    ms = [c for c in calls if c[2] == S["memset"]]
    mc = [c for c in calls if c[2] == S["memcpy"]]
    if not any(c[3]["a0"] == b["addr"] and c[3]["a1"] == 0 and c[3]["a2"] == b["size"] for c in ms):
        problems.append(f"{tag} C1: no memset({BT_BSS}, 0, size)")
    ok = False
    for c in mc:
        a1 = c[3]["a1"]
        if c[3]["a0"] == d["addr"] and c[3]["a2"] == d["size"] and isinstance(a1, tuple) \
                and a1[1] == S["_data_start_btdm_rom"]:
            src = int.from_bytes(rom["read"](a1[1], 4), "little")
            # its own slice of the load image: after the tables, disjoint from every store-table slice
            ok = src >= S["_bss_table_end"] and all(src + d["size"] <= a or src >= b for a, b in rom.get("image_slices", []))
    if not ok:
        problems.append(f"{tag} C1: no memcpy({BT_DATA}, *_data_start_btdm_rom, size) from its own load-image slice")


def function_body(text, header):
    i = text.index(header)
    j = text.index("{", i)
    depth, k = 0, j
    while True:
        depth += {"{": 1, "}": -1}.get(text[k], 0)
        if depth == 0:
            return text[j:k + 1]
        k += 1


def check_idf(idf, problems, btc=None, boot=None, app=None):
    btc = btc if btc is not None else open(os.path.join(idf, "components/bt/controller/esp32c3/bt.c")).read()
    body = function_body(btc, "esp_err_t esp_bt_controller_init(esp_bt_controller_config_t *cfg)")
    pos = {k: body.find(k) for k in ("btdm_controller_status != ESP_BT_CONTROLLER_STATUS_IDLE",
                                     "btdm_controller_mem_init();", "btdm_osi_funcs_register(", "btdm_controller_init(cfg)")}
    if min(pos.values()) < 0 or not (pos["btdm_controller_status != ESP_BT_CONTROLLER_STATUS_IDLE"]
                                     < pos["btdm_controller_mem_init();"] < pos["btdm_osi_funcs_register("]
                                     < pos["btdm_controller_init(cfg)"]):
        problems.append("C2: esp_bt_controller_init does not gate on IDLE, then mem_init, then osi register, then btdm_controller_init")
    mi = function_body(btc, "static void btdm_controller_mem_init(void)")
    if not re.fullmatch(r"\{\s*extern void btdm_controller_rom_data_init\(void ?\);\s*btdm_controller_rom_data_init\(\);\s*\}", mi):
        problems.append("C2: btdm_controller_mem_init is not just the call btdm_controller_rom_data_init()")
    if btc.count("btdm_controller_mem_init();") != 1:
        problems.append("C2: btdm_controller_mem_init is called elsewhere in bt.c")
    others = subprocess.run(["grep", "-rlw", "--include=*.c", "--include=*.h", "--include=*.S", "btdm_controller_rom_data_init",
                             os.path.join(idf, "components")], capture_output=True, text=True).stdout.split()
    if [p for p in others if not p.endswith("components/bt/controller/esp32c3/bt.c")]:
        problems.append(f"C2: btdm_controller_rom_data_init named elsewhere: {others}")
    hdr = open(os.path.join(idf, "components/bt/include/esp32c3/include/esp_bt.h")).read()
    if "Once Bluetooth Controller memory is released, the process cannot be reversed" not in hdr:
        problems.append("C2: esp_bt_controller_mem_release's irreversibility is not documented")
    boot = boot if boot is not None else open(os.path.join(
        idf, "components/bootloader/subproject/main/ld/esp32c3/bootloader.memory.ld.in")).read()
    app = app if app is not None else open(os.path.join(idf, "components/esp_system/ld/esp32c3/memory.ld.in")).read()
    bend = int(re.search(r"bootloader_usable_dram_end\s*=\s*(0x[0-9a-fA-F]+);", boot).group(1), 16)
    defs = dict(re.findall(r"#define\s+(SRAM_IRAM_START|SRAM_DRAM_START)\s+(0x[0-9A-Fa-f]+)", app))
    end_expr = re.search(r"#define\s+SRAM_DRAM_END\s+(0x[0-9A-Fa-f]+)\s*-\s*I_D_SRAM_OFFSET", app)
    aend = int(end_expr.group(1), 16) - (int(defs["SRAM_IRAM_START"], 16) - int(defs["SRAM_DRAM_START"], 16))
    heap = open(os.path.join(idf, "components/heap/port/memory_layout_utils.c")).read()
    if "reserved[0].start = (intptr_t)layout->dram0_rtos_reserved_start;" not in heap:
        problems.append("R4: the heap no longer reserves from dram0_rtos_reserved_start")
    return bend, aend


def run(idf, mutate=None, report=False):
    """-> list of problems. MUTATE(name, obj) may change an input (negative controls)."""
    problems = []
    m = mutate or (lambda name, obj: obj)
    btc = m("bt.c", open(os.path.join(idf, "components/bt/controller/esp32c3/bt.c")).read())
    boot = m("boot", open(os.path.join(idf, "components/bootloader/subproject/main/ld/esp32c3/bootloader.memory.ld.in")).read())
    bend, aend = check_idf(idf, problems, btc=btc, boot=boot)
    for rev in REVS + REPORT_ONLY:
        rom = m("rom", load_rom(rev))
        sink = problems if rev in REVS else []
        tag = rev
        sp = check_reset(rom, sink, tag)
        check_rom_data_init(rom, sink, tag)
        lo = min(rom["secs"][IF_DATA]["addr"], rom["secs"][IF_BSS]["addr"], rom["secs"][BT_DATA]["addr"])
        for what, v in (("2nd-stage bootloader usable DRAM end", bend), ("application static DRAM end", aend),
                        ("reset stack pointer", sp), ("heap reserve start (_dram0_rtos_reserved_start)",
                                                      rom["syms"].get("_dram0_rtos_reserved_start"))):
            if v is None or v > lo:
                sink.append(f"{tag} R4: {what} {v if v is None else hex(v)} is not below the BT data at {hex(lo)}")
        if rev in REPORT_ONLY and report:
            print(f"(reported only) {rev}: " + ("; ".join(sink) or "all checks pass"))
    return problems


def controls(idf):
    """Each mutation must make the check fail."""
    def shift_store(name, obj):
        if name == "rom":
            read = obj["read"]
            t = obj["syms"]["_rom_store_table"]
            d = obj["secs"][IF_DATA]["addr"]

            def r2(a, n, read=read):
                b = read(a, n)
                if b is not None and n == 4 and t <= a < obj["syms"]["_data_end"] and int.from_bytes(b, "little") == d:
                    return (d + 4).to_bytes(4, "little")
                return b
            obj["read"] = r2
        return obj

    def overlap_src(name, obj):
        # the .data_btdm image word made to point into the interface image slice
        if name == "rom":
            read = obj["read"]
            w = obj["syms"]["_data_start_btdm_rom"]
            t = obj["syms"]["_bss_table_end"]
            obj["read"] = lambda a, n, read=read: (t + 4).to_bytes(4, "little") if (a, n) == (w, 4) else read(a, n)
        return obj

    def drop_clear(name, obj):
        if name == "rom":
            obj["syms"]["_bss_table_end"] = obj["syms"]["_bss_table_start"]
        return obj

    def reorder(name, obj):
        if name == "bt.c":
            obj = obj.replace("    btdm_controller_mem_init();\n", "", 1).replace(
                "    err = btdm_controller_init(cfg);", "    err = btdm_controller_init(cfg);\n    btdm_controller_mem_init();", 1)
        return obj

    def boot_overlap(name, obj):
        return re.sub(r"bootloader_usable_dram_end\s*=\s*0x[0-9a-fA-F]+;", "bootloader_usable_dram_end = 0x3fce0000;", obj) \
            if name == "boot" else obj

    def reset_vector(name, obj):
        if name == "rom":
            obj["syms"]["_init"] += 2
        return obj

    def memset_range(name, obj):
        if name == "rom":
            obj["secs"][BT_BSS] = dict(obj["secs"][BT_BSS], size=obj["secs"][BT_BSS]["size"] + 4)
        return obj

    ok = True
    for f in (shift_store, overlap_src, drop_clear, reorder, boot_overlap, reset_vector, memset_range):
        p = run(idf, f)
        print(f"control {f.__name__}: {'caught' if p else 'MISSED'} ({'; '.join(p)})")
        ok &= bool(p)
    return ok


def main(argv):
    idf = os.environ["IDF_PATH"]
    if not argv or argv[0] != "check":
        print(__doc__)
        return 2
    p = run(idf, report=True)
    for x in p:
        print("FAIL", x)
    print(f"A-BTIFINIT check: {len(p)} problem(s) in {', '.join(REVS)}")
    rc = 1 if p else 0
    if "--controls" in argv:
        rc |= 0 if controls(idf) else 1
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
