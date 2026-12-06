#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Generate tools/rom-survey/rom_tables.json from primary sources.

Primary sources:
- ESP32-C3 rev3 ROM ELF (~/.espressif/tools/esp-rom-elfs/20260528/esp32c3_rev3_rom.elf)
- ESP-IDF v6.1.1 ROM linker scripts and headers (~/esp/esp-idf/components/esp_rom/esp32c3/)
- Pinned retail archives (libbtdm_app.a) and linked diagnostic ELFs (Wi-Fi and BLE)
- Project C reconstructions of table initializers (phy_get_romfunc_addr.c,
  wdev_funcs_init.c, net80211_funcs_init.c, coex_rom_osi_funcs_init.c)

Usage:
    source ~/esp/esp-idf/export.sh
    python3 -B tools/rom-survey/generate_rom_tables.py
"""
import argparse
import json
import os
from pathlib import Path
import re
import struct
import subprocess

ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_ROM_ELF = Path.home() / ".espressif/tools/esp-rom-elfs/20260528/esp32c3_rev3_rom.elf"
DEFAULT_IDF = Path(os.environ.get("IDF_PATH", Path.home() / "esp/esp-idf"))
TOOL = os.environ.get("C3_TOOL_PREFIX", "riscv32-esp-elf-")


def run(cmd):
    return subprocess.check_output(cmd, text=True, stderr=subprocess.DEVNULL)


def load_rom_elf(elf_path):
    raw = elf_path.read_bytes()
    secs = {}
    for line in run([TOOL + "readelf", "-SW", str(elf_path)]).splitlines():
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

    syms_by_name = {}
    syms_by_addr = {}
    for line in run([TOOL + "readelf", "-sW", str(elf_path)]).splitlines():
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
        syms_by_name[name] = {"addr": val, "size": size, "type": stype, "bind": bind, "ndx": ndx}
        syms_by_addr.setdefault(val, []).append({"name": name, "size": size, "type": stype, "bind": bind})

    def read_vaddr(addr, length):
        for s in secs.values():
            if s["type"] == "PROGBITS" and s["addr"] <= addr < s["addr"] + s["size"]:
                off = s["off"] + (addr - s["addr"])
                return raw[off : off + length]
        return None

    def sym_at(addr):
        cands = [s for s in syms_by_addr.get(addr, []) if s["type"] in ("FUNC", "NOTYPE") and not s["name"].startswith("RV_STK_")]
        for s in cands:
            if s["type"] == "FUNC" and s["bind"] == "GLOBAL":
                return s["name"]
        return cands[0]["name"] if cands else None

    return {"secs": secs, "syms_by_name": syms_by_name, "syms_by_addr": syms_by_addr, "read_vaddr": read_vaddr, "sym_at": sym_at}


def load_elf_symbols(elf_path):
    if not elf_path or not elf_path.is_file():
        return {}
    out = {}
    for line in run([TOOL + "nm", "--defined-only", str(elf_path)]).splitlines():
        parts = line.split()
        if len(parts) == 3:
            out[parts[2]] = (int(parts[0], 16), parts[1])
    return out


def addr_region(addr):
    if addr == 0:
        return "null"
    if 0x40000000 <= addr < 0x40060000:
        return "rom"
    if 0x4037C000 <= addr < 0x403E0000:
        return "iram"
    if 0x42000000 <= addr < 0x42800000:
        return "flash"
    if 0x3FC7C000 <= addr < 0x3FCE0000:
        return "dram"
    return "other"


def parse_btdm_ro_table(btdm_archive, member, section_name, slot_count, ble_syms):
    out = run([TOOL + "objdump", "-r", str(btdm_archive)])
    in_member = False
    in_sec = False
    relocs = {}
    for line in out.splitlines():
        if line.endswith(":     file format elf32-littleriscv"):
            in_member = line.startswith(member + ":")
            in_sec = False
            continue
        if not in_member:
            continue
        if line.startswith("RELOCATION RECORDS FOR ["):
            in_sec = f"[{section_name}]" in line
            continue
        if in_sec:
            m = re.match(r"^([0-9a-f]+)\s+R_RISCV_32\s+(\S+)", line)
            if m:
                relocs[int(m.group(1), 16)] = m.group(2)

    slots = []
    counts = {"rom": 0, "iram": 0, "flash": 0, "null": 0, "other": 0}
    for idx in range(slot_count):
        off = idx * 4
        sym = relocs.get(off)
        if sym is None:
            counts["null"] += 1
            slots.append({"slot": idx, "offset": f"0x{off:03x}", "rom_default": None, "retail_target": None, "retail_region": "null", "patched": False})
            continue
        addr, _ = ble_syms.get(sym, (0, ""))
        reg = addr_region(addr) if addr else ("rom" if sym.startswith("r_") and not re.search(r"_(hack|eco|new|esp|patch|hook)$", sym) else "unknown")
        counts[reg if reg in counts else "other"] += 1
        is_patched = reg in ("iram", "flash")
        slots.append({
            "slot": idx,
            "offset": f"0x{off:03x}",
            "rom_default": None,  # Pointer is NULL in ROM .bss until btdm_controller_init
            "retail_target": sym,
            "retail_address": f"0x{addr:08x}" if addr else None,
            "retail_region": reg,
            "patched": is_patched,
        })
    return slots, counts


def parse_phy_table(rom, wifi_syms):
    info = rom["syms_by_name"]["g_phyFuns_instance"]
    base_addr, size = info["addr"], info["size"]
    slot_count = size // 4
    words = struct.unpack(f"<{slot_count}I", rom["read_vaddr"](base_addr, size))

    # Parse rev3 patches from targets/esp32c3/baseline/main/rate_helpers/phy_get_romfunc_addr.c
    src = (ROOT / "targets/esp32c3/baseline/main/rate_helpers/phy_get_romfunc_addr.c").read_text()
    # Map struct phy_funcs field names -> slot index using phy_funcs.h or rom_ default names
    rev0_patches = {}
    rev3_patches = {}
    uncond_patches = {}
    mode = "uncond"
    for line in src.splitlines():
        if "if (version == 0)" in line:
            mode = "rev0"
        elif "} else {" in line:
            mode = "rev3"
        elif line.strip() == "}" and mode in ("rev0", "rev3"):
            mode = "uncond"
        m = re.search(r"PATCH\s*\(\s*(\w+)\s*,\s*(\w+)\s*\)", line)
        if m:
            field, target = m.group(1), m.group(2)
            if mode == "rev0":
                rev0_patches[field] = target
            elif mode == "rev3":
                rev3_patches[field] = target
            else:
                uncond_patches[field] = target

    # Load field order from targets/esp32c3/baseline/main/rate_helpers/phy/phy_funcs.h
    phy_h = ROOT / "targets/esp32c3/baseline/main/rate_helpers/phy/phy_funcs.h"
    field_to_slot = {}
    if phy_h.is_file():
        in_struct = False
        idx = 0
        for line in phy_h.read_text().splitlines():
            if "struct phy_funcs {" in line:
                in_struct = True
                continue
            if in_struct and line.strip().startswith("};"):
                break
            if in_struct:
                m = re.search(r"\b(\w+)\s*;\s*(?:/\*|$)", line)
                if m:
                    field_to_slot[m.group(1)] = idx
                    idx += 1

    active_rev3_by_slot = {}
    for field, target in {**rev3_patches, **uncond_patches}.items():
        if field in field_to_slot:
            active_rev3_by_slot[field_to_slot[field]] = target

    slots = []
    patched_count = 0
    for idx, w in enumerate(words):
        def_name = rom["sym_at"](w)
        patch_sym = active_rev3_by_slot.get(idx)
        if patch_sym:
            patched_count += 1
            p_addr, _ = wifi_syms.get(patch_sym, (0, ""))
            reg = addr_region(p_addr) if p_addr else "ram_or_flash"
        else:
            p_addr = w
            reg = "rom"
        slots.append({
            "slot": idx,
            "offset": f"0x{idx*4:03x}",
            "rom_default": def_name,
            "rom_default_address": f"0x{w:08x}",
            "retail_target": patch_sym or def_name,
            "retail_address": f"0x{p_addr:08x}" if p_addr else None,
            "retail_region": reg,
            "patched": patch_sym is not None,
        })
    return base_addr, size, slot_count, slots, patched_count


def parse_wdev_funcs(wifi_syms):
    src = (ROOT / "targets/esp32c3/baseline/main/rate_helpers/wdev_funcs_init.c").read_text()
    entries = {}
    for m in re.finditer(r"\b(?:F|D|K)\(\s*(\d+)u?\s*,\s*(\w+)\s*\)", src):
        entries[int(m.group(1)) // 4] = m.group(2)
    for m in re.finditer(r"\bP\(\s*(\d+)u?\s*,\s*(\w+)\s*,", src):
        entries[int(m.group(1)) // 4] = m.group(2) + " (optional)"
    slots = []
    counts = {"rom": 0, "iram": 0, "flash": 0, "null": 0, "other": 0}
    for idx in range(196):
        sym = entries.get(idx)
        if not sym:
            counts["null"] += 1
            slots.append({"slot": idx, "offset": f"0x{idx*4:03x}", "rom_default": None, "retail_target": None, "retail_region": "null", "patched": False})
            continue
        clean = sym.split()[0]
        addr, _ = wifi_syms.get(clean, (0, ""))
        reg = addr_region(addr) if addr else "unknown"
        counts[reg if reg in counts else "other"] += 1
        slots.append({
            "slot": idx,
            "offset": f"0x{idx*4:03x}",
            "rom_default": None,
            "retail_target": sym,
            "retail_address": f"0x{addr:08x}" if addr else None,
            "retail_region": reg,
            "patched": reg in ("iram", "flash"),
        })
    return slots, counts


def parse_net80211_funcs(wifi_syms):
    src = (ROOT / "targets/esp32c3/baseline/main/rate_helpers/net80211_funcs_init.c").read_text()
    # Read slot order from net80211_funcs_init SET_SLOT calls (statements only: the
    # `#define SET_SLOT(field, fn)` line is not a slot; matching it shifted every label one word)
    pairs = re.findall(r"^\s*SET_SLOT\s*\(\s*(\w+)\s*,\s*(\w+)\s*\)\s*;", src, re.M)
    slots = []
    counts = {"rom": 0, "iram": 0, "flash": 0, "null": 0, "other": 0}
    for idx, (field, sym) in enumerate(pairs):
        addr, _ = wifi_syms.get(sym, (0, ""))
        reg = addr_region(addr) if addr else "unknown"
        counts[reg if reg in counts else "other"] += 1
        slots.append({
            "slot": idx,
            "offset": f"0x{idx*4:03x}",
            "field": field,
            "rom_default": None,
            "retail_target": sym,
            "retail_address": f"0x{addr:08x}" if addr else None,
            "retail_region": reg,
            "patched": reg in ("iram", "flash"),
        })
    return slots, counts


def parse_coexist_funcs(wifi_syms):
    src = (ROOT / "targets/esp32c3/baseline/main/rate_helpers/coex_rom_osi_funcs_init.c").read_text()
    pairs = re.findall(r"coexist_funcs->(\w+)\s*=\s*\(void \*\)\s*(\w+)\s*;", src)
    slots = []
    counts = {"rom": 0, "iram": 0, "flash": 0, "null": 0, "other": 0}
    for idx, (field, sym) in enumerate(pairs):
        addr, _ = wifi_syms.get(sym, (0, ""))
        reg = addr_region(addr) if addr else "unknown"
        counts[reg if reg in counts else "other"] += 1
        slots.append({
            "slot": idx,
            "offset": f"0x{idx*4:03x}",
            "field": field,
            "rom_default": None,
            "retail_target": sym,
            "retail_address": f"0x{addr:08x}" if addr else None,
            "retail_region": reg,
            "patched": reg in ("iram", "flash"),
        })
    return slots, counts


def dump_rom_const_table(rom, sym_name):
    info = rom["syms_by_name"][sym_name]
    addr, size = info["addr"], info["size"]
    words = struct.unpack(f"<{size // 4}I", rom["read_vaddr"](addr, size))
    slots = []
    for idx, w in enumerate(words):
        t = rom["sym_at"](w)
        slots.append({
            "slot": idx,
            "offset": f"0x{idx*4:03x}",
            "rom_default": t,
            "rom_default_address": f"0x{w:08x}",
            "retail_target": t,
            "retail_address": f"0x{w:08x}",
            "retail_region": "rom" if w >= 0x40000000 else "non_func",
            "patched": False,
        })
    return addr, size, slots


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom-elf", type=Path, default=DEFAULT_ROM_ELF)
    parser.add_argument("--idf", type=Path, default=DEFAULT_IDF)
    parser.add_argument("--wifi-elf", type=Path, default=Path("$HOME owner/code/local/esp32c3-prime/local/cumulative-check/retail/c3_diagnostic.elf"))
    parser.add_argument("--ble-elf", type=Path, default=ROOT / "local/ble-check/retail/c3_diagnostic.elf")
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "rom_tables.json")
    args = parser.parse_args()

    rom = load_rom_elf(args.rom_elf)
    wifi_syms = load_elf_symbols(args.wifi_elf)
    ble_syms = load_elf_symbols(args.ble_elf)
    btdm_a = args.idf / "components/bt/controller/lib_esp32c3_family/esp32c3/libbtdm_app.a"

    tables = []

    # 1. g_phyFuns_instance / rom_phyFuns
    phy_addr, phy_size, phy_n, phy_slots, phy_patched = parse_phy_table(rom, wifi_syms)
    tables.append({
        "name": "g_phyFuns_instance (rom_phyFuns)",
        "subsystem": "PHY / RF",
        "pointer_symbol": "rom_phyFuns",
        "pointer_address": f"0x{rom['syms_by_name']['rom_phyFuns']['addr']:08x}",
        "table_address": f"0x{phy_addr:08x}",
        "section": ".data_phyrom",
        "size_bytes": phy_size,
        "slot_count": phy_n,
        "initialized_by": "ROM _init (unpackloop from 0x400597dc), then patched in-place by phy_get_romfunc_addr() (libphy.a)",
        "summary": {
            "rom_slots": phy_n - phy_patched,
            "patched_slots_rev3": phy_patched,
            "null_slots": 0,
        },
        "notes": "On rev3/ECO3+ (chip726_phyrom_version_num() != 0), libphy.a overwrites 28 of 174 slots in RAM (5 version-specific + 23 unconditional). On rev0 it overwrites 34 slots (11 + 23). In rev101/ECO7 ROM, 21 of the always-overridden ROM bodies were deleted to reclaim mask ROM space.",
        "slots": phy_slots,
    })

    # 2-4. BLE controller tables: r_ip_funcs_p, r_modules_funcs_p, r_plf_funcs_p
    for ptr_sym, member, ro_sec, n_slots, desc in [
        ("r_ip_funcs_p", "ip_funcs.o", ".rodata.r_ip_funcs_ro", 633, "BLE Link Layer (LLD/LLC/LLM/HCI/SCH) dispatch table"),
        ("r_modules_funcs_p", "modules_funcs.o", ".rodata.r_modules_funcs_ro", 244, "BLE kernel, AES/ECC crypto, H4TL, RWIP, RF dispatch table"),
        ("r_plf_funcs_p", "plf_funcs.o", ".rodata.r_plf_funcs_ro", 70, "BLE platform, asserts, EM mapping, task-post, SDK config dispatch table"),
    ]:
        slots, counts = parse_btdm_ro_table(btdm_a, member, ro_sec, n_slots, ble_syms)
        tables.append({
            "name": ptr_sym,
            "subsystem": "BLE controller",
            "pointer_symbol": ptr_sym,
            "pointer_address": f"0x{rom['syms_by_name'][ptr_sym]['addr']:08x}",
            "table_address": "heap-allocated at runtime (copied from " + ro_sec + ")",
            "section": ".bss.interface.bluetooth",
            "size_bytes": n_slots * 4,
            "slot_count": n_slots,
            "initialized_by": f"btdm_controller_init() (libbtdm_app.a) allocates {n_slots*4}B via r_osi_funcs_p and copies {ro_sec}; flash-only build leaves NULL in retail (our flash build installs btdm_flash_rom_tables.c shim)",
            "summary": {
                "rom_slots": counts["rom"],
                "iram_patched_slots": counts["iram"],
                "flash_patched_slots": counts["flash"],
                "null_slots": counts["null"],
            },
            "notes": desc,
            "slots": slots,
        })

    # 5-8. Other BT interface pointers (OS adapter, HLI, H4TL, Coex hooks)
    for ptr_sym, init_by, desc in [
        ("r_osi_funcs_p", "btdm_osi_funcs_register() called from IDF components/bt/controller/esp32c3/bt.c (osi_funcs_ro)", "BT controller OS-adapter table (alloc, semaphores, queues, mutexes, interrupts, PHY/RF enable). All slots point to IDF/FreeRTOS wrappers in IRAM/flash."),
        ("r_hli_funcs_p", "btdm_hli_funcs_register() (libbtdm_app.a)", "High-level interrupt (HLI) wrapper table for BT ISR queue/deferral."),
        ("r_h4tl_eif_p", "r_h4tl_eif_register() (libbtdm_app.a)", "HCI H4 transport external interface (read/write/flow_on/flow_off)."),
        ("bt_rf_coex_hooks_p", "bt_rf_coex_hook_register() (libbtdm_app.a)", "BT-to-Wi-Fi RF coexistence hook table (bt_rf_coex_hooks, 60B)."),
    ]:
        tables.append({
            "name": ptr_sym,
            "subsystem": "BLE controller",
            "pointer_symbol": ptr_sym,
            "pointer_address": f"0x{rom['syms_by_name'][ptr_sym]['addr']:08x}",
            "table_address": "IDF/blob static struct (pointer in .bss.interface.bluetooth)",
            "section": ".bss.interface.bluetooth",
            "size_bytes": None,
            "slot_count": None,
            "initialized_by": init_by,
            "summary": {"rom_slots": 0, "external_table": True},
            "notes": desc,
            "slots": [],
        })

    # 9-11. Wi-Fi ROM dispatch tables: pp_wdev_funcs, net80211_funcs, coexist_funcs
    wdev_slots, wdev_counts = parse_wdev_funcs(wifi_syms)
    tables.append({
        "name": "pp_wdev_funcs",
        "subsystem": "Wi-Fi PP / LMAC / WDev",
        "pointer_symbol": "pp_wdev_funcs",
        "pointer_address": f"0x{rom['syms_by_name']['pp_wdev_funcs']['addr']:08x}",
        "table_address": "heap-allocated (784B) at runtime",
        "section": ".bss.interface.rom_pp",
        "size_bytes": 784,
        "slot_count": 196,
        "initialized_by": "wdev_funcs_init() (libpp.a / targets/esp32c3/baseline/main/rate_helpers/wdev_funcs_init.c)",
        "summary": {
            "rom_slots": wdev_counts["rom"],
            "iram_patched_slots": wdev_counts["iram"],
            "flash_patched_slots": wdev_counts["flash"],
            "null_slots": wdev_counts["null"],
        },
        "notes": "Live in IDF v6.1.1 Wi-Fi builds! ROM's ppTask, lmacRxDone, pm_*, rc* call back into libpp/reconstructed C through this 196-slot table.",
        "slots": wdev_slots,
    })

    n8_slots, n8_counts = parse_net80211_funcs(wifi_syms)
    tables.append({
        "name": "net80211_funcs",
        "subsystem": "Wi-Fi net80211",
        "pointer_symbol": "net80211_funcs",
        "pointer_address": f"0x{rom['syms_by_name']['net80211_funcs']['addr']:08x}",
        "table_address": f"heap-allocated ({len(n8_slots)*4}B) at runtime",
        "section": ".bss.interface.rom_net80211",
        "size_bytes": len(n8_slots) * 4,
        "slot_count": len(n8_slots),
        "initialized_by": "net80211_funcs_init() (libnet80211.a / targets/esp32c3/baseline/main/rate_helpers/net80211_funcs_init.c)",
        "summary": {
            "rom_slots": n8_counts["rom"],
            "iram_patched_slots": n8_counts["iram"],
            "flash_patched_slots": n8_counts["flash"],
            "null_slots": n8_counts["null"],
        },
        "notes": "Live in IDF v6.1.1 Wi-Fi builds! Mixes ROM net80211 helpers (e.g. ieee80211_crypto_encap, ic_ebuf_alloc) with RAM/flash functions (sta_input, ieee80211_output_process, ieee80211_crypto_decap).",
        "slots": n8_slots,
    })

    coex_slots, coex_counts = parse_coexist_funcs(wifi_syms)
    tables.append({
        "name": "coexist_funcs",
        "subsystem": "Coexistence",
        "pointer_symbol": "coexist_funcs",
        "pointer_address": f"0x{rom['syms_by_name']['coexist_funcs']['addr']:08x}",
        "table_address": f"heap-allocated ({len(coex_slots)*4}B) at runtime",
        "section": ".bss.interface.rom_coexist",
        "size_bytes": len(coex_slots) * 4,
        "slot_count": len(coex_slots),
        "initialized_by": "coex_rom_osi_funcs_init() (libcoexist.a / targets/esp32c3/baseline/main/rate_helpers/coex_rom_osi_funcs_init.c)",
        "summary": {
            "rom_slots": coex_counts["rom"],
            "iram_patched_slots": coex_counts["iram"],
            "flash_patched_slots": coex_counts["flash"],
            "null_slots": coex_counts["null"],
        },
        "notes": "Live in IDF v6.1.1 Wi-Fi/BLE builds! 12-slot dispatch table for ROM coexistence core.",
        "slots": coex_slots,
    })

    # 12-13. Wi-Fi & Coex OS adapters
    for ptr_sym, sec, init_by, desc in [
        ("g_osi_funcs_p", ".bss.interface.rom_pp", "wifi_osi_funcs_register() called from IDF esp_wifi_init() with g_wifi_osi_funcs", "Wi-Fi OS-adapter table (locks, queues, timers, malloc/free, NVS, crypto, logging). All slots point to IDF wrappers."),
        ("g_coa_funcs_p", ".bss.interface.rom_coexist", "esp_coex_adapter_register() called from IDF esp_coex with g_coex_adapter_funcs", "Coexistence OS-adapter table (mutexes, semaphores, malloc, interrupts)."),
    ]:
        tables.append({
            "name": ptr_sym,
            "subsystem": "Wi-Fi / Coex OS adapter",
            "pointer_symbol": ptr_sym,
            "pointer_address": f"0x{rom['syms_by_name'][ptr_sym]['addr']:08x}",
            "table_address": "IDF static struct",
            "section": sec,
            "size_bytes": None,
            "slot_count": None,
            "initialized_by": init_by,
            "summary": {"rom_slots": 0, "external_table": True},
            "notes": desc,
            "slots": [],
        })

    # 14-18. System / Cache / Flash / ETS / Newlib tables
    c_addr, c_size, c_slots = dump_rom_const_table(rom, "rom_default_cache_internal_table")
    tables.append({
        "name": "rom_cache_internal_table_ptr",
        "subsystem": "Cache / MMU",
        "pointer_symbol": "rom_cache_internal_table_ptr",
        "pointer_address": f"0x{rom['syms_by_name']['rom_cache_internal_table_ptr']['addr']:08x}",
        "table_address": f"0x{c_addr:08x} (rom_default_cache_internal_table)",
        "section": ".data.interface.cache",
        "size_bytes": c_size,
        "slot_count": len(c_slots),
        "initialized_by": "ROM _init (unpackloop from 0x4005964c); left at ROM default on ESP32-C3 in IDF v6.1.1",
        "summary": {"rom_slots": len(c_slots), "patched_slots": 0},
        "notes": "15 internal ICache helper slots (line size, invalidate, lock, preload, freeze, Cache_Op_Addr).",
        "slots": c_slots,
    })

    ef_addr, ef_size, ef_slots = dump_rom_const_table(rom, "esp_flash_default_api_funcs")
    # IDF patches slots 0 and 1 in esp_flash_init_os_functions (components/spi_flash/esp_flash_api.c)
    ef_slots[0]["retail_target"] = "spiflash_start_prog (patched by IDF if CONFIG_SPI_FLASH_ROM_IMPL)"
    ef_slots[0]["patched"] = True
    ef_slots[1]["retail_target"] = "flash_end_flush_cache (patched by IDF if CONFIG_SPI_FLASH_ROM_IMPL)"
    ef_slots[1]["patched"] = True
    tables.append({
        "name": "esp_flash_api_funcs",
        "subsystem": "SPI Flash",
        "pointer_symbol": "esp_flash_api_funcs",
        "pointer_address": f"0x{rom['syms_by_name']['esp_flash_api_funcs']['addr']:08x}",
        "table_address": f"0x{ef_addr:08x} (esp_flash_default_api_funcs)",
        "section": ".data.interface.esp_flash",
        "size_bytes": ef_size,
        "slot_count": len(ef_slots),
        "initialized_by": "ROM _init (unpackloop from 0x40059650); optionally copied & patched by esp_flash_init_os_functions() in components/spi_flash/esp_flash_api.c",
        "summary": {"rom_slots": 1, "patched_slots": 2},
        "notes": "3-slot hook table (start, end, chip_check) wrapping ROM esp_flash_* calls with cache disable/flush and OS locks.",
        "slots": ef_slots,
    })

    ets_addr, ets_size, ets_slots = dump_rom_const_table(rom, "ets_ops_default_table")
    tables.append({
        "name": "ets_ops_table_ptr",
        "subsystem": "ETS / Boot / System",
        "pointer_symbol": "ets_ops_table_ptr",
        "pointer_address": f"0x{rom['syms_by_name']['ets_ops_table_ptr']['addr']:08x}",
        "table_address": f"0x{ets_addr:08x} (ets_ops_default_table)",
        "section": ".data.interface.common",
        "size_bytes": ets_size,
        "slot_count": len(ets_slots),
        "initialized_by": "ROM _init (unpackloop from 0x40059660); left at ROM default on ESP32-C3 (only patched on C5/C61 TEE)",
        "summary": {"rom_slots": 1, "patched_slots": 0},
        "notes": "Single-slot table holding ets_delay_us.",
        "slots": ets_slots,
    })

    tables.append({
        "name": "syscall_table_ptr",
        "subsystem": "Newlib / libc",
        "pointer_symbol": "syscall_table_ptr",
        "pointer_address": f"0x{rom['syms_by_name']['syscall_table_ptr']['addr']:08x}",
        "table_address": "IDF static struct s_stub_table (components/esp_libc/src/newlib_init.c)",
        "section": ".bss.interface.newlib",
        "size_bytes": 168,
        "slot_count": 42,
        "initialized_by": "esp_libc_init() in components/esp_libc/src/newlib_init.c:137",
        "summary": {"rom_slots": 0, "external_table": True},
        "notes": "Syscall & retargetable-locking vtable (struct syscall_stub_table in rom/libc_stubs.h) called by ROM newlib/printf/malloc wrappers.",
        "slots": [],
    })

    tables.append({
        "name": "g_flash_guard_ops / rom_spiflash_legacy_funcs",
        "subsystem": "SPI Flash",
        "pointer_symbol": "g_flash_guard_ops / rom_spiflash_legacy_funcs",
        "pointer_address": f"0x{rom['syms_by_name']['g_flash_guard_ops']['addr']:08x} / 0x{rom['syms_by_name']['rom_spiflash_legacy_funcs']['addr']:08x}",
        "table_address": "IDF guard ops / 0x3ff1e1ac (rom_default_spiflash_legacy_funcs)",
        "section": ".bss.interface.spiflash_legacy / .data.interface.spiflash_legacy",
        "size_bytes": 44,
        "slot_count": 11,
        "initialized_by": "ROM _init + IDF spi_flash_guard_set()",
        "summary": {"rom_slots": 0, "external_table": True},
        "notes": "Legacy SPI flash guard callbacks (start/end/op_lock/is_safe_write) and legacy flash struct.",
        "slots": [],
    })

    out_doc = {
        "schema_version": 1,
        "rom_elf": args.rom_elf.name,
        "table_count": len(tables),
        "tables": tables,
    }
    args.out.write_text(json.dumps(out_doc, indent=2) + "\n")
    print(f"Wrote {args.out} ({len(tables)} tables)")
    for t in tables:
        print(f"  {t['name']:42s} ptr={t['pointer_address']:10s} slots={str(t['slot_count']):>4s} summary={t['summary']}")


if __name__ == "__main__":
    main()
