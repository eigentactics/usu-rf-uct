#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Generate tools/rom-survey/rom_functions.json and print survey summaries.

Primary sources:
- ROM ELFs: ~/.espressif/tools/esp-rom-elfs/20260528/esp32c3_{rev0,rev3,rev101}_rom.elf
- IDF ROM linker scripts: ~/esp/esp-idf/components/esp_rom/esp32c3/ld/*.ld
  and ~/esp/esp-idf/components/esp_hal_regi2c/esp32c3/rom.regi2c.ld
- Linked diagnostic ELFs (Wi-Fi retail/removed, BLE retail/removed/retail-flash/removed-flash)
- rom_tables.json (for patch-table override detection)

Usage:
    source ~/esp/esp-idf/export.sh
    python3 -B tools/rom-survey/generate_rom_functions.py
"""
import argparse
import bisect
import collections
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parent.parent.parent
ROM_DIR = Path.home() / ".espressif/tools/esp-rom-elfs/20260528"
DEFAULT_IDF = Path(os.environ.get("IDF_PATH", Path.home() / "esp/esp-idf"))
TOOL = os.environ.get("C3_TOOL_PREFIX", "riscv32-esp-elf-")

CALLER_SAVED = {
    "ra", "t0", "t1", "t2", "t3", "t4", "t5", "t6",
    "a0", "a1", "a2", "a3", "a4", "a5", "a6", "a7",
}


def run(cmd):
    return subprocess.check_output(cmd, text=True, stderr=subprocess.DEVNULL)


def load_rom(rev):
    elf = ROM_DIR / f"esp32c3_{rev}_rom.elf"
    raw = elf.read_bytes()
    secs = {}
    for line in run([TOOL + "readelf", "-SW", str(elf)]).splitlines():
        m = re.match(
            r"^\s*\[\s*(\d+)\]\s+(\S+)\s+(\S+)\s+([0-9a-f]+)\s+([0-9a-f]+)\s+([0-9a-f]+)\s+\S+\s+(\S*)",
            line,
        )
        if m:
            secs[int(m.group(1))] = {
                "name": m.group(2),
                "type": m.group(3),
                "addr": int(m.group(4), 16),
                "off": int(m.group(5), 16),
                "size": int(m.group(6), 16),
                "flags": m.group(7),
            }

    funcs_by_addr = {}
    aliases_by_addr = collections.defaultdict(list)
    funcs_by_name = {}
    tramps = {}
    objs_by_addr = {}

    for line in run([TOOL + "readelf", "-sW", str(elf)]).splitlines():
        m = re.match(
            r"^\s*\d+:\s+([0-9a-f]+)\s+(\d+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(.*)$",
            line,
        )
        if not m:
            continue
        val, size = int(m.group(1), 16), int(m.group(2))
        stype, bind, ndx, name = m.group(3), m.group(4), m.group(6), m.group(7).strip()
        if not name:
            continue
        if stype == "FUNC" and ndx.isdigit():
            sec = secs[int(ndx)]
            off = sec["off"] + (val - sec["addr"])
            body = raw[off : off + size]
            sha = hashlib.sha256(body).hexdigest()[:12]
            aliases_by_addr[val].append(name)
            funcs_by_name[name] = {"addr": val, "size": size, "sec": sec["name"], "bind": bind, "sha": sha}
            if val not in funcs_by_addr or (bind == "GLOBAL" and funcs_by_addr[val]["bind"] != "GLOBAL"):
                funcs_by_addr[val] = {"addr": val, "size": size, "sec": sec["name"], "bind": bind, "name": name, "sha": sha}
        elif stype == "NOTYPE" and name.startswith("__call_"):
            tramps[val] = name[7:]
        elif stype == "OBJECT" and ndx.isdigit():
            objs_by_addr.setdefault(val, []).append((name, size, secs[int(ndx)]["name"]))

    return {
        "rev": rev,
        "elf": elf,
        "secs": secs,
        "funcs_by_addr": funcs_by_addr,
        "aliases_by_addr": aliases_by_addr,
        "funcs_by_name": funcs_by_name,
        "tramps": tramps,
        "objs_by_addr": objs_by_addr,
    }


def classify_subsystem(addr, sec, name):
    """Assign each rev3 ROM function to a subsystem using section, address band, and prefix."""
    if sec in (".fixed.text", ".init.text"):
        return "boot_and_vectors"
    if sec == ".bt_text":
        if addr < 0x40031800:
            return "ble_controller"
        if name.startswith(("tdefl_", "tinfl_")):
            return "miniz"
        if name.startswith("__") and not name.startswith(("__sw", "__sf", "__sm", "__sr", "__se", "__sb", "__sc", "__sv", "__ss", "__sd", "__si", "__st", "__sp", "__sl", "__sn", "__sa", "__so")):
            if addr >= 0x40036800:
                return "libgcc"
        if addr >= 0x40036800:
            return "libgcc"
        return "newlib_stdio_stdlib"

    # .text bands in rev3 (contiguous object-file link order)
    if addr < 0x4003c800:
        return "phy_rf"
    if addr < 0x40043880:
        return "wifi_pp_lmac"
    if addr < 0x40045a40:
        return "wifi_net80211"
    if addr < 0x40045f60:
        return "coexist"
    if addr < 0x4004c980:
        # Refine ETS / crypto / efuse / boot / crc / tjpgd / uart / usb_serial
        if name.startswith(("ets_aes_", "ets_bigint_", "ets_ds_", "ets_hmac_", "ets_sha_", "ets_rsa_", "ets_emsa_", "ets_mgf1_", "ets_secure_boot", "ets_sb_", "sb_", "verify_")):
            return "crypto_and_secboot"
        if name.startswith(("ets_efuse_", "efuse_")) or "key_rd_dis" in name or "efuse" in name:
            return "efuse"
        if name.startswith(("crc", "esp_crc", "MD5")):
            return "crc_md5"
        if name.startswith("jd_") or name in ("mcu_output", "mcu_load", "restart", "huffext", "bitext", "create_qt_tbl", "create_huffman_tbl", "block_idct"):
            return "tjpgd"
        if name.startswith(("uart", "Uart", "usb_uart", "GetUart", "RcvMsg", "SendMsg", "send_packet", "recv_packet", "slip_", "multofup")):
            return "uart_usb_serial_loader"
        if name.startswith(("rtc_", "set_rtc_", "cacl_rtc_", "analog_super_wdt", "jtag_cpu_reset", "software_reset", "ets_rtc_")):
            return "rtc_and_reset"
        if name.startswith(("ets_loader_", "ets_run_", "ets_unpack_", "ets_spi_download", "ets_uart_", "main", "ets_get_detected_xtal", "ets_get_xtal", "check_condCOUNTER", "detect_spi_flash", "ets_boot")):
            return "boot_and_vectors"
        return "ets_sys_and_boot"
    if addr < 0x40050e40:
        return "spi_flash"
    if addr < 0x40051a70:
        return "cache_mmu"
    if addr < 0x40052600:
        return "gpio"
    if addr < 0x40052920:
        return "newlib_stubs_and_heap"
    if addr < 0x40052b00:
        return "riscv_intc"
    if addr < 0x40058570:
        return "libgcc"
    return "libc_string_ctype"


def parse_linker_scripts(idf_dir, tramp_to_func, funcs_by_addr):
    ld_dir = idf_dir / "components/esp_rom/esp32c3/ld"
    scripts = sorted(ld_dir.glob("*.ld"))
    regi2c = idf_dir / "components/esp_hal_regi2c/esp32c3/rom.regi2c.ld"
    if regi2c.is_file():
        scripts.append(regi2c)

    exposures = collections.defaultdict(set)     # func_addr -> set(script_name)
    zero_overrides = collections.defaultdict(set) # sym_name -> set(script_name)
    sym_to_addr = {}
    provide_syms = set()
    hard_syms = set()

    for p in scripts:
        txt = p.read_text()
        for m in re.finditer(r"(PROVIDE\s*\(\s*)?([A-Za-z0-9_]+)\s*=\s*(0x[0-9a-fA-F]+|0)\s*\)?\s*;", txt):
            is_provide = m.group(1) is not None
            sym, val_s = m.group(2), m.group(3)
            val = int(val_s, 16)
            if val == 0:
                zero_overrides[sym].add(p.name)
                continue
            sym_to_addr[sym] = val
            if is_provide:
                provide_syms.add(sym)
            else:
                hard_syms.add(sym)
            taddr = tramp_to_func.get(val, val)
            if taddr in funcs_by_addr:
                exposures[taddr].add(p.name)

    api_ld = ld_dir / "esp32c3.rom.api.ld"
    if api_ld.is_file():
        for m in re.finditer(r"PROVIDE\s*\(\s*([A-Za-z0-9_]+)\s*=\s*([A-Za-z0-9_]+)\s*\)", api_ld.read_text()):
            target = m.group(2)
            if target in sym_to_addr:
                val = sym_to_addr[target]
                taddr = tramp_to_func.get(val, val)
                if taddr in funcs_by_addr:
                    exposures[taddr].add(api_ld.name)

    return exposures, zero_overrides, provide_syms, hard_syms


def build_callgraph(rom):
    func_list = sorted(rom["funcs_by_addr"].values(), key=lambda x: x["addr"])
    func_starts = [f["addr"] for f in func_list]

    def addr_to_func(a):
        i = bisect.bisect_right(func_starts, a) - 1
        if i >= 0:
            f = func_list[i]
            if f["addr"] <= a < f["addr"] + f["size"]:
                return f
        return None

    dis = run([TOOL + "objdump", "-d", str(rom["elf"])])
    tramp_to_func = {}
    func_to_tramp = {}
    insns_by_func = collections.defaultdict(list)

    SYM_HDR = re.compile(r"^([0-9a-f]+)\s+<([^>]+)>:$")
    INSN_RE = re.compile(r"^\s*([0-9a-f]+):\s+([0-9a-f]+)\s+(\S+)\s*(.*)$")
    TARGET_RE = re.compile(r"\b([0-9a-f]{8})\s+<([^>]+)>")

    cur_addr = None
    for line in dis.splitlines():
        m = SYM_HDR.match(line)
        if m:
            cur_addr = int(m.group(1), 16)
            continue
        m = INSN_RE.match(line)
        if not m:
            continue
        pc, mnem, ops = int(m.group(1), 16), m.group(3), m.group(4).strip()
        if cur_addr in rom["tramps"] and mnem in ("j", "jal"):
            tm = TARGET_RE.search(ops)
            if tm:
                tgt = int(tm.group(1), 16)
                tramp_to_func[cur_addr] = tgt
                func_to_tramp.setdefault(tgt, cur_addr)
        f = addr_to_func(pc)
        if f:
            insns_by_func[f["addr"]].append((pc, mnem, ops))

    # Build lookup for RAM object symbols
    obj_ranges = []
    for oa, olist in rom["objs_by_addr"].items():
        # Prefer non-alias largest or first name
        name, sz, sec = olist[0]
        obj_ranges.append((oa, oa + max(sz, 4), name, oa))
    obj_ranges.sort()
    obj_starts = [r[0] for r in obj_ranges]

    def resolve_ram_obj(addr):
        i = bisect.bisect_right(obj_starts, addr) - 1
        if i >= 0 and obj_ranges[i][0] <= addr < obj_ranges[i][1]:
            return obj_ranges[i][2], obj_ranges[i][3], addr - obj_ranges[i][3]
        return None, addr, 0

    direct_edges = collections.defaultdict(set)
    direct_callers = collections.defaultdict(set)
    outgoing_slots = collections.defaultdict(list)
    indirect_stats = {"resolved_table": 0, "switch_jump": 0, "dynamic_cb": 0}

    for f in func_list:
        faddr = f["addr"]
        reg_val = {}
        seen_slots = set()
        for pc, mnem, ops in insns_by_func.get(faddr, []):
            if mnem in ("jal", "j"):
                tm = TARGET_RE.search(ops)
                if tm:
                    tgt = int(tm.group(1), 16)
                    tgt = tramp_to_func.get(tgt, tgt)
                    tf = addr_to_func(tgt)
                    if tf and tf["addr"] != faddr and (tgt == tf["addr"] or mnem == "jal"):
                        direct_edges[faddr].add(tf["addr"])
                        direct_callers[tf["addr"]].add(faddr)
                if mnem == "jal":
                    for r in list(reg_val):
                        if r in CALLER_SAVED:
                            del reg_val[r]
                continue

            parts = [p.strip() for p in ops.split("#")[0].split(",")]
            if mnem == "lui" and len(parts) == 2:
                try:
                    reg_val[parts[0]] = ("const", (int(parts[1], 16) << 12) & 0xFFFFFFFF)
                except ValueError:
                    reg_val.pop(parts[0], None)
            elif mnem == "auipc" and len(parts) == 2:
                try:
                    reg_val[parts[0]] = ("const", (pc + (int(parts[1], 16) << 12)) & 0xFFFFFFFF)
                except ValueError:
                    reg_val.pop(parts[0], None)
            elif mnem == "addi" and len(parts) == 3:
                rd, rs = parts[0], parts[1]
                try:
                    imm = int(parts[2], 0)
                    st = reg_val.get(rs)
                    if st and st[0] == "const":
                        reg_val[rd] = ("const", (st[1] + imm) & 0xFFFFFFFF)
                    elif st and st[0] == "ptr":
                        reg_val[rd] = ("ptr", st[1], st[2] + imm)
                    else:
                        reg_val.pop(rd, None)
                except ValueError:
                    reg_val.pop(rd, None)
            elif mnem == "mv" and len(parts) == 2:
                if parts[1] in reg_val:
                    reg_val[parts[0]] = reg_val[parts[1]]
                else:
                    reg_val.pop(parts[0], None)
            elif mnem == "lw" and len(parts) == 2:
                rd = parts[0]
                lm = re.match(r"^(-?\d+)\((\w+)\)$", parts[1])
                if lm and lm.group(2) in reg_val:
                    off, st = int(lm.group(1)), reg_val[lm.group(2)]
                    if st[0] == "const":
                        addr = (st[1] + off) & 0xFFFFFFFF
                        # Distinguish ROM jump table load (0x3ff1xxxx) from RAM pointer load (0x3fcxxxxx)
                        if 0x3FF10000 <= addr < 0x3FF20000:
                            reg_val[rd] = ("rodata_jt", addr, 0)
                        else:
                            reg_val[rd] = ("ptr", addr, 0)
                    elif st[0] == "ptr":
                        reg_val[rd] = ("slot", st[1], st[2] + off)
                    else:
                        reg_val.pop(rd, None)
                else:
                    reg_val.pop(rd, None)
            elif mnem in ("jalr", "jr"):
                target_reg = parts[-1] if parts else ""
                if mnem == "jr" and target_reg == "ra":
                    continue
                lm = re.match(r"^(-?\d+)\((\w+)\)$", target_reg)
                if lm:
                    off, base = int(lm.group(1)), lm.group(2)
                    st = reg_val.get(base)
                    if st and st[0] == "const":
                        tgt = (st[1] + off) & 0xFFFFFFFF
                        tgt = tramp_to_func.get(tgt, tgt)
                        tf = addr_to_func(tgt)
                        if tf and tf["addr"] != faddr:
                            direct_edges[faddr].add(tf["addr"])
                            direct_callers[tf["addr"]].add(faddr)
                            if mnem == "jalr":
                                for r in list(reg_val):
                                    if r in CALLER_SAVED:
                                        del reg_val[r]
                            continue
                st = reg_val.get(target_reg)
                if st and st[0] == "rodata_jt":
                    indirect_stats["switch_jump"] += 1
                elif st and st[0] in ("slot", "ptr"):
                    oname, obase, extra_off = resolve_ram_obj(st[1])
                    if oname:
                        slot_off = st[2] + extra_off
                        key = (oname, slot_off)
                        indirect_stats["resolved_table"] += 1
                        if key not in seen_slots:
                            seen_slots.add(key)
                            outgoing_slots[faddr].append({
                                "table": oname,
                                "offset": f"0x{slot_off:x}",
                                "slot": slot_off // 4 if slot_off % 4 == 0 else None,
                            })
                    else:
                        indirect_stats["dynamic_cb"] += 1
                else:
                    # Check if jr was a switch table jump (typically preceded by slli+add+lw/lhu)
                    if mnem == "jr":
                        indirect_stats["switch_jump"] += 1
                    else:
                        indirect_stats["dynamic_cb"] += 1
                if mnem == "jalr":
                    for r in list(reg_val):
                        if r in CALLER_SAVED:
                            del reg_val[r]
            elif mnem in ("ret", "mret"):
                reg_val.clear()
            else:
                if parts and parts[0] in reg_val and mnem not in ("sw", "sh", "sb", "beq", "bne", "blt", "bge", "bltu", "bgeu", "beqz", "bnez"):
                    reg_val.pop(parts[0], None)

    return tramp_to_func, func_to_tramp, direct_edges, direct_callers, outgoing_slots, indirect_stats


def scan_linked_elf(elf_path, tramp_to_func, funcs_by_addr):
    if not elf_path or not elf_path.is_file():
        return None
    defined = {}
    for line in run([TOOL + "nm", "--defined-only", str(elf_path)]).splitlines():
        parts = line.split()
        if len(parts) == 3:
            defined[parts[2]] = int(parts[0], 16)
    dis = run([TOOL + "objdump", "-d", str(elf_path)])
    called = collections.Counter()
    for m in re.finditer(r"\b(400[0-5][0-9a-f]{4})\s+<([^>]+)>", dis):
        addr = int(m.group(1), 16)
        taddr = tramp_to_func.get(addr, addr)
        if taddr in funcs_by_addr:
            called[taddr] += 1
    return {"defined": defined, "called": called}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--idf", type=Path, default=DEFAULT_IDF)
    parser.add_argument("--tables-json", type=Path, default=Path(__file__).resolve().parent / "rom_tables.json")
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "rom_functions.json")
    args = parser.parse_args()

    roms = {r: load_rom(r) for r in ("rev0", "rev3", "rev101")}
    rev3 = roms["rev3"]
    tramp_to_func, func_to_tramp, direct_edges, direct_callers, outgoing_slots, indirect_stats = build_callgraph(rev3)
    exposures, zero_overrides, provide_syms, hard_syms = parse_linker_scripts(args.idf, tramp_to_func, rev3["funcs_by_addr"])

    # Load rom_tables.json to know which ROM functions live in a patch table (and which are patched out)
    in_patch_table = collections.defaultdict(list)
    patched_out_of_table = collections.defaultdict(list)
    if args.tables_json.is_file():
        tdata = json.loads(args.tables_json.read_text())
        for tbl in tdata["tables"]:
            tname = tbl["pointer_symbol"]
            for s in tbl.get("slots", []):
                rd = s.get("rom_default")
                rt = s.get("retail_target")
                if rd and rd in rev3["funcs_by_name"]:
                    in_patch_table[rev3["funcs_by_name"][rd]["addr"]].append(f"{tname}[{s['slot']}]")
                    if s.get("patched"):
                        patched_out_of_table[rev3["funcs_by_name"][rd]["addr"]].append(f"{tname}[{s['slot']}]->{rt}")
                elif rt and rt in rev3["funcs_by_name"] and s.get("retail_region") == "rom":
                    in_patch_table[rev3["funcs_by_name"][rt]["addr"]].append(f"{tname}[{s['slot']}]")

    # Scan linked ELFs (Wi-Fi + BLE)
    elf_paths = {
        "wifi_retail": Path("$HOME owner/code/local/esp32c3-prime/local/cumulative-check/retail/c3_diagnostic.elf"),
        "wifi_removed": Path("$HOME owner/code/local/esp32c3-prime/local/cumulative-check/removed/c3_diagnostic.elf"),
        "ble_retail": ROOT / "local/ble-check/retail/c3_diagnostic.elf",
        "ble_removed": ROOT / "local/ble-check/removed/c3_diagnostic.elf",
        "ble_retail_flash": ROOT / "local/ble-check/retail-flash/c3_diagnostic.elf",
        "ble_removed_flash": ROOT / "local/ble-check/removed-flash/c3_diagnostic.elf",
    }
    linked = {}
    for k, p in elf_paths.items():
        res = scan_linked_elf(p, tramp_to_func, rev3["funcs_by_addr"])
        if res is not None:
            linked[k] = res

    std_wifi_ble_scripts = {
        "esp32c3.rom.ld", "esp32c3.rom.api.ld", "esp32c3.rom.bt_funcs.ld",
        "esp32c3.rom.eco3.ld", "esp32c3.rom.eco3_bt_funcs.ld",
        "esp32c3.rom.libgcc.ld", "esp32c3.rom.libc.ld", "esp32c3.rom.newlib.ld",
        "esp32c3.rom.libc-suboptimal_for_misaligned_mem.ld", "esp32c3.rom.version.ld",
        "rom.regi2c.ld",
    }

    records = []
    subsys_stats = collections.defaultdict(lambda: {"count": 0, "text_bytes": 0, "zero_rom_callers": 0, "zero_rom_bytes": 0, "rom_internal_only": 0, "rom_internal_bytes": 0, "called_wifi": 0, "called_ble": 0, "called_ble_flash": 0})

    for faddr, f in sorted(rev3["funcs_by_addr"].items()):
        name = f["name"]
        aliases = [a for a in rev3["aliases_by_addr"][faddr] if a != name]
        subsys = classify_subsystem(faddr, f["sec"], name)
        scripts = sorted(exposures.get(faddr, set()))
        zero_scripts = sorted(zero_overrides.get(name, set()))

        present_in = {
            "rev0": name in roms["rev0"]["funcs_by_name"],
            "rev3": True,
            "rev101": name in roms["rev101"]["funcs_by_name"],
        }

        called_by = {}
        overridden_reasons = []
        for img, data in linked.items():
            cnt = data["called"].get(faddr, 0)
            called_by[img] = cnt
            # Check if symbol resolves outside ROM in this linked image
            if name in data["defined"] and not (0x40000000 <= data["defined"][name] < 0x40060000):
                overridden_reasons.append(f"{img}:0x{data['defined'][name]:08x}")

        if not (set(scripts) & std_wifi_ble_scripts):
            overridden_reasons.append("not_exposed_by_std_scripts")
        if faddr in patched_out_of_table:
            overridden_reasons.extend(patched_out_of_table[faddr])

        callers = sorted(rev3["funcs_by_addr"][c]["name"] for c in direct_callers.get(faddr, set()))
        callees = sorted(rev3["funcs_by_addr"][c]["name"] for c in direct_edges.get(faddr, set()))
        in_table = in_patch_table.get(faddr, [])
        called_any_img = any(v > 0 for v in called_by.values())

        # Closed subgraph: every caller is outside ROM or a table slot (i.e., 0 ROM-internal direct callers)
        is_closed = len(callers) == 0
        # Opposite: reachable ONLY from ROM-internal direct calls (has ROM direct callers, not called from outside, not in any table)
        is_rom_internal_only = (len(callers) > 0) and (not called_any_img) and (len(in_table) == 0)

        st = subsys_stats[subsys]
        st["count"] += 1
        st["text_bytes"] += f["size"]
        if is_closed:
            st["zero_rom_callers"] += 1
            st["zero_rom_bytes"] += f["size"]
        if is_rom_internal_only:
            st["rom_internal_only"] += 1
            st["rom_internal_bytes"] += f["size"]
        if called_by.get("wifi_retail", 0) > 0 or called_by.get("wifi_removed", 0) > 0:
            st["called_wifi"] += 1
        if called_by.get("ble_retail", 0) > 0 or called_by.get("ble_removed", 0) > 0:
            st["called_ble"] += 1
        if called_by.get("ble_retail_flash", 0) > 0 or called_by.get("ble_removed_flash", 0) > 0:
            st["called_ble_flash"] += 1

        records.append({
            "name": name,
            "aliases": aliases,
            "address": f"0x{faddr:08x}",
            "trampoline": f"0x{func_to_tramp[faddr]:08x}" if faddr in func_to_tramp else None,
            "size": f["size"],
            "section": f["sec"],
            "subsystem": subsys,
            "present_in": present_in,
            "exposed_by_scripts": scripts,
            "zero_stub_scripts": zero_scripts,
            "overridden_in_wifi_ble_build": len(overridden_reasons) > 0,
            "override_details": overridden_reasons,
            "called_by_linked_images": called_by,
            "in_patch_tables": in_table,
            "direct_callers": callers,
            "direct_callees": callees,
            "outgoing_table_slots": outgoing_slots.get(faddr, []),
            "closed_subgraph": is_closed,
            "rom_internal_only": is_rom_internal_only,
        })

    out_doc = {
        "schema_version": 1,
        "rom_elf": "esp32c3_rev3_rom.elf",
        "function_count": len(records),
        "linked_images_scanned": sorted(linked.keys()),
        "indirect_call_stats": indirect_stats,
        "functions": records,
    }
    args.out.write_text(json.dumps(out_doc, indent=2) + "\n")
    print(f"Wrote {args.out} ({len(records)} functions; images={sorted(linked.keys())})")
    print(f"Indirect call stats: {indirect_stats}")
    print("\n=== Subsystem Inventory (rev3) ===")
    print(f"{'Subsystem':24s} {'Funcs':>5s} {'Text B':>8s} {'Closed':>6s} {'ClosedB':>8s} {'ROMonly':>7s} {'WiFi':>5s} {'BLE':>5s} {'BLE-F':>5s}")
    tot = collections.Counter()
    for s, st in sorted(subsys_stats.items(), key=lambda x: -x[1]["text_bytes"]):
        print(f"{s:24s} {st['count']:5d} {st['text_bytes']:8d} {st['zero_rom_callers']:6d} {st['zero_rom_bytes']:8d} {st['rom_internal_only']:7d} {st['called_wifi']:5d} {st['called_ble']:5d} {st['called_ble_flash']:5d}")
        for k in st:
            tot[k] += st[k]
    print(f"{'TOTAL':24s} {tot['count']:5d} {tot['text_bytes']:8d} {tot['zero_rom_callers']:6d} {tot['zero_rom_bytes']:8d} {tot['rom_internal_only']:7d} {tot['called_wifi']:5d} {tot['called_ble']:5d} {tot['called_ble_flash']:5d}")


if __name__ == "__main__":
    main()
