#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""Search for fixture cases that reach unreached retail branch outcomes (any archive).

Generalises the libmesh search (mesh_cases.py) to every archive with a per-archive
configuration (ArchiveConfig below):

  * which families and stored-case directory it covers;
  * which arena ranges hold the fixed ABI (callback and function-table pointers) and
    must never be mutated;
  * which values a mutation may never write (pointers into code/rodata or into the
    callback stubs and function tables: the images differ there, or the value would
    re-point a callback);
  * which callback return slots a run consumed (libmesh: one slot per callback;
    libbtdm_app: the single shared RET_SLOT, or per-callback RET_MAP for wave53);
  * which fixture regions outside the arena a case may overlay (libbtdm_app keeps
    controller state in its big-BSS block, ENV_BUF and the 0x3fcX0000 RAM block);
  * extra in-domain checks applied to every candidate case on the retail body.

The method is unchanged: run the pinned retail body under Unicorn (the verifier's
Machine), mutate the arena words, out-of-arena overlay words, argument registers and
callback return slots that a run actually reads, and keep a mutated case only when
retail returns cleanly, stays inside the domain checks, and reaches a branch outcome
no earlier case reached. Comparison operands seen at each branch are fed back as
mutation values (a CmpLog-style dictionary).

The retail body is the only oracle used to choose cases. The candidate C is run on
each accepted case only to report divergences; it never decides whether a case is kept.

  uv run --script oracle/rv32/case_search.py NAME [--source FILE.c] [--write]
"""
import argparse
import json
import random
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location("rv32_verify", HERE / "verify.py")
V = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(V)
from targets import TARGETS  # noqa: E402
import targets as T  # noqa: E402

shared = V.shared
uc = shared.uc
rv = shared.rv
ARENA = shared.ARENA
ARENA_BYTES = 0x4000
STALE = [8000]
INTERESTING = (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 15, 16, 31, 32, 63, 64, 100, 127, 128, 200, 255, 256,
               1000, 0x7fff, 0x8000, 0xffff, 0x40000, 0x7fffffff, 0x80000000, 0xfffffffe, 0xffffffff)


class ArchiveConfig:
    """Per-archive search configuration. Subclasses override what differs."""
    label = ""
    families = ()
    directory = ""
    generator = "case_search.py"
    state_prefixes = ()
    overlay = False

    def callbacks(self, name):
        import importlib
        return importlib.import_module(f"{TARGETS[name][3]}_callbacks")

    def protected(self, name, base):
        """Arena offset ranges [lo, hi) a mutation never touches."""
        return []

    def forbidden(self, name):
        """Value ranges [lo, hi) a mutation never writes (it writes 0 instead)."""
        return [(0x10000, 0x2B000)]

    def called_slots(self, machine, cb):
        return []

    def bufs(self, name):
        return [ARENA + 0x2800 + i * 0x180 for i in range(6)] + [ARENA + 0x2f80, ARENA + 0x3900]

    def pre_mutate(self, rng, mem):
        pass

    def overlay_regions(self, name):
        """Absolute [lo, hi) fixture regions outside the arena that a case may overlay."""
        return []

    def exec_ok(self, name):
        """Absolute [lo, hi) ranges where retail may execute (others are data)."""
        return None

    def held(self, name):
        """Base case indexes the verifier holds out of grading (targets): skipped, not counted."""
        return ()

    def base_cases(self, name):
        return list(T.cases(name, ARENA, V.NVS, V.IC, V.case, base_only=True))

    def stored_cases(self, name, base):
        return T.searched_cases(self.directory, name, base)

    def fixed_args(self, name, base):
        """Argument indices a mutation never changes."""
        return set()

    def nullable(self, name, base):
        """Arena word offsets holding a pointer in the base cases that a mutation may set to
        NULL (and pointer arguments may then be NULL too); empty: pointers stay fixed."""
        return set()

    def seed_cases(self, searcher, base):
        """Extra candidate cases (base index, args, memory, overlay, ret_by_cb) tried before
        the random search; overlay configurations only."""
        return []


class MeshConfig(ArchiveConfig):
    """libmesh (wave50/wave51): behaviour identical to the original mesh_cases.py."""
    label = "libmesh"
    families = ("wave50", "wave51")
    directory = "mesh_cases"
    generator = "mesh_cases.py"
    state_prefixes = ("_w5",)

    def protected(self, name, base):
        """The g_wifi_nvs and g_osi_funcs_p pointers, the OS adapter jump table and the
        mesh function-pointer tables. Mutating them would re-point callbacks (outside the
        supported input domain)."""
        cb = self.callbacks(name)
        osi = 0x2500 if TARGETS[name][3] == "wave50" else 0x2600
        ranges = [(0x810, 0x814), (0x840, 0x844), (osi, osi + 0x200), (0x37c0, 0x3800)]
        if "esp_mesh_quick_funcs" in cb.LAYOUT:
            _, off, size = cb.LAYOUT["esp_mesh_quick_funcs"]
            ranges.append((off, off + size))
        return ranges

    def called_slots(self, machine, cb):
        return sorted({cb.RET_MAP[c[0]] for c in machine.band_calls if isinstance(c, tuple) and c and c[0] in cb.RET_MAP})

    def pre_mutate(self, rng, mem):
        if rng.random() < 0.02:
            # The one OS-adapter value inside the domain besides the table: no adapter registered.
            mem[0x840:0x844] = bytes(4)


TABLES = (0x420000, 0x425000)  # IP/MOD/OSI/PLF/COEX function tables of the btdm fixtures


class BtdmConfig(ArchiveConfig):
    """libbtdm_app (wave53..wave57).

    Protected (never mutated): every arena word that holds a callback-stub or
    function-table address in any base case (r_ip_funcs_p, r_modules_funcs_p,
    r_osi_funcs_p, r_plf_funcs_p, the coex hook table, rwip_rf, con_evt_func_cb,
    the ACL data callbacks, g_phyFuns and its table, ...): those are the ESP-IDF/ROM
    ABI, and re-pointing them re-routes callbacks. The same rule applies to overlay
    words, and the function tables themselves (0x420000..0x425000) are never overlaid.
    Mutated values never point into code/rodata, the stubs or the tables.
    A case is rejected if retail executes outside code and stubs (a made-up code pointer)."""
    label = "libbtdm_app"
    families = T.BTDM_SEARCH_FAMILIES
    directory = "btdm_cases"
    overlay = True

    def stubs(self, name):
        cb = self.callbacks(name)
        return cb.CALLBACK_BASE, cb.CALLBACK_BASE + cb.STUB_STRIDE * len(cb.CALLBACKS)

    def is_abi(self, name, value):
        lo, hi = self.stubs(name)
        return lo <= value < hi or TABLES[0] <= value < TABLES[1]

    def protected(self, name, base):
        words = set()
        for _, memory in base:
            for off in range(0, ARENA_BYTES, 4):
                if self.is_abi(name, int.from_bytes(memory[off:off + 4], "little")):
                    words.add(off)
        if TARGETS[name][3] == "wave53":
            words |= set(range(0x2600, 0x2800, 4))  # the g_phyFuns slot table
        return [(w, w + 4) for w in sorted(words)]

    def forbidden(self, name):
        lo, hi = self.stubs(name)
        return [(0x10000, max(hi, 0x2B000) + 0x1000), TABLES]

    def called_slots(self, machine, cb):
        calls = [c for c in machine.band_calls if isinstance(c, tuple) and c]
        if hasattr(cb, "RET_MAP"):
            return sorted({cb.RET_MAP[c[0]] for c in calls if c[0] in cb.RET_MAP})
        return [cb.RET_SLOT] if calls else []

    def bufs(self, name):
        cb = self.callbacks(name)
        env = getattr(cb, "ENV_BUF", None)
        extra = [env, env + 0x400, env + 0x800] if env else []
        return [ARENA + 0x2800 + i * 0x180 for i in range(6)] + extra

    def overlay_regions(self, name):
        fam = TARGETS[name][3]
        regions = [(0x410000, 0x420000), (TABLES[1], 0x450000)]
        if fam in ("wave56", "wave57"):
            regions.append((0x3fca0000, 0x3fd00000))
        else:
            regions.append((0x3fcb0000, 0x3fd00000))
        if fam == "wave53":
            regions = [(0x410000, 0x450000), (0x3fcb0000, 0x3fd00000), (0x3ffb0000, 0x3ffc0000)]
        return regions

    def exec_ok(self, name):
        return [(0x10000, 0x30000)]

    # --strict-domain (search round 2, fixtures/search-btapp/README.md), as btdm_flash_search.py
    # does for libbtdm_app_flash: per-callback results, no forged pointers, and new cases on
    # which retail asserts or loads data from .text are rejected. Stored cases replay as is.
    strict_ok = True
    asserts = frozenset({"plf_slot_8", "plf_slot_12", "r_assert_err", "r_assert_param", "r_rwip_assert_hack"})
    fixed_callees = frozenset({"__popcountsi2", "__clzsi2", "esp_log_write", "esp_log_writev", "ets_printf",
                               "printf", "puts", "putchar", "snprintf", "vsnprintf", "plf_slot_188",
                               "r_llm_adv_hdl_to_id", "ip_slot_1348",
                               # Allocators and table getters: never NULL in firmware (ke_malloc asserts).
                               "r_ke_msg_alloc", "r_ke_malloc", "r_ke_check_malloc", "r_emi_get_mem_addr_by_offset",
                               "r_ble_ll_qa_config_get", "r_rf_pwr_tbl_get", "r_btdm_vnd_ol_task_env_get"})
    # A value that would point into a mapped region (code, stubs, arena and fixture blocks,
    # the RAM blocks, stack, MMIO): a strict mutation never writes one.
    pointer_ranges = ((0x2000, 0x3000), (0x10000, 0x40000), (0x400000, 0x460000), (0x700000, 0x900000),
                      (0x3f000000, 0x40000000), (0x60000000, 0x60100000))
    # The generic cases' argument buffers (HCI parameters, PDUs): host or air data, any value.
    arg_buffers = ((ARENA + 0x2800, ARENA + 0x3100),)

    rom_constant_symbols = frozenset({"bigHexP256", "maxSecretKey_256", "veryBigHexP256"})

    def is_ptr_value(self, value):
        return any(lo <= value < hi for lo, hi in self.pointer_ranges)

    def callee_ok(self, callee):
        return callee not in self.fixed_callees and callee not in self.asserts and "alloc" not in callee


class ScanBeaconConfig(ArchiveConfig):
    """libnet80211 scan_parse_beacon / scan_add_ssid / scan_add_ssid_do (scan_beacon_callbacks.py).

    Protected (never mutated): every arena word that holds an arena address or a callback
    stub address in any base case (g_wifi_nvs, g_scan, g_chm, g_osi_funcs_p and its slots,
    g_ic.sta_vif and the callback tables, the RX descriptor chain, element pointers of the
    parsed record, queue links and node pointers), the heap cursor and the per-callback call
    counters. Pointers keep the supported domain (elements inside the frame, a well-formed
    queue); the search mutates the data they point at and the callee results."""
    label = "libnet80211 scan_beacon"
    families = ("scan_beacon",)
    directory = "scan_beacon_cases"

    def protected(self, name, base):
        import scan_beacon_callbacks as sb
        words = set()
        lo_stub, hi_stub = sb.CALLBACK_BASE, sb.CALLBACK_BASE + sb.STUB_STRIDE * len(sb.CALLBACKS)
        for _, memory in base:
            for off in range(0, ARENA_BYTES, 4):
                v = int.from_bytes(memory[off:off + 4], "little")
                if ARENA <= v < ARENA + ARENA_BYTES or lo_stub <= v < hi_stub:
                    words.add(off)
        ranges = [(w, w + 4) for w in sorted(words)]
        ranges += [(sb.CFG + 16 * i, sb.CFG + 16 * i + 4) for i in range(len(sb.CALLBACKS))]
        ranges += [(sb.HEAP_NEXT, sb.HEAP_NEXT + 4), (sb.PARSE_SEQ, sb.PARSE_SEQ + 4)]
        return ranges

    def forbidden(self, name):
        import scan_beacon_callbacks as sb
        return [(0x10000, 0x30000), (ARENA, ARENA + ARENA_BYTES)]

    def called_slots(self, machine, cb):
        called = {c[0] for c in machine.band_calls if isinstance(c, tuple) and c and c[0] in cb.INDEX}
        slots = []
        for name in sorted(called):
            base = ARENA + cb.CFG + 16 * cb.INDEX[name]
            slots += [base + 4, base + 8]
        return slots

    def bufs(self, name):
        return [0, 1, 0xff, 0x80]


class PhyConfig(ArchiveConfig):
    """libphy (wave43/wave44) and librftest (wave52).

    Supported input domain, as the hand-written fixture cases already exercise it: any
    32-bit scalar argument, any initial value of the PHY/RF/I2C registers the body reads
    (the fixture fills MMIO from a per-case seed; a case may overlay single register words),
    any callee result (one RET_MAP slot per callback), and any value of the non-pointer
    globals the body reads.

    Protected (never mutated): every arena word holding an arena address or a callback stub
    address in any base case (g_phyFuns and its slot table, phy_param_rom, the RX/TX buffer
    start pointers of librftest, ...), and every argument that is a pointer in a base case.
    Mutated values never point into code, rodata or the stubs, and a case is rejected if
    retail executes outside code and stubs (a made-up code pointer)."""
    overlay = True

    def __init__(self, label, families, directory, regions):
        self.label, self.families, self.directory, self._regions = label, families, directory, regions

    def stubs(self, name):
        cb = self.callbacks(name)
        return cb.CALLBACK_BASE, cb.CALLBACK_BASE + cb.STUB_STRIDE * len(cb.CALLBACKS)

    def is_abi(self, name, value):
        lo, hi = self.stubs(name)
        return lo <= value < hi

    def is_pointer(self, name, value):
        return self.is_abi(name, value) or ARENA <= value < ARENA + ARENA_BYTES or \
            any(lo <= value < hi for lo, hi in self._regions)

    def protected(self, name, base):
        words = set()
        for _, memory in base:
            for off in range(0, ARENA_BYTES, 4):
                if self.is_pointer(name, int.from_bytes(memory[off:off + 4], "little")):
                    words.add(off)
        return [(w, w + 4) for w in sorted(words)]

    def fixed_args(self, name, base):
        return {i for args, _ in base for i, v in enumerate(args) if self.is_pointer(name, v & 0xffffffff)}

    def forbidden(self, name):
        return [(0x10000, 0x30000)]

    def called_slots(self, machine, cb):
        return sorted({cb.RET_MAP[c[0]] for c in machine.band_calls if isinstance(c, tuple) and c and c[0] in cb.RET_MAP})

    def bufs(self, name):
        if TARGETS[name][3] in ("wave43", "wave44"):
            return T.phy_bufs(TARGETS[name][3], ARENA)
        return [ARENA + 0x2800 + i * 0x180 for i in range(6)]

    def overlay_regions(self, name):
        return list(self._regions)

    def exec_ok(self, name):
        return [(0x10000, 0x30000)]


    def seed_cases(self, s, base):
        """librftest command dispatchers (run_rftest_case, esp_phy_getstopcmd) compare the
        command string against many literals with strcmp, which the fixture stubs. One seed
        per distinct literal L: the command buffer (argument 0) holds L, and strcmp returns
        what the C library would for each call, strcmp(L, literal), so the case stays inside
        the domain (one real command string). Sequences are refined until they match the
        literals actually compared on that path."""
        cb = s.cb
        if TARGETS[s.name][3] != "wave52" or "strcmp" not in cb.ADDR_MAP or not base or not base[0][0]:
            return []
        seen = []

        def grab(cpu, address, size, _):
            seen.append(cstr(cpu, cpu.reg_read(rv.UC_RISCV_REG_A1)))
        hook = s.m.cpu.hook_add(uc.UC_HOOK_CODE, grab, begin=cb.ADDR_MAP["strcmp"], end=cb.ADDR_MAP["strcmp"])

        def probe(args, memory, rbc):
            seen.clear()
            before = {pc: set(e) for pc, e in s.m.edges.items()}
            saved = s.state(s.m)
            try:
                s.m.run(args, with_overlay(memory, {}, rbc), 0)
            except (ValueError, uc.UcError):
                pass
            s.m.edges = before
            s.restore(s.m, saved)
            return list(seen)
        try:
            args, memory = base[0]
            lits = probe(args, memory, {"strcmp": 1})
            if not lits:
                return []
            out = []
            for lit in dict.fromkeys(lits):
                if not lit or len(lit) >= 0x100:
                    continue
                mem = bytearray(memory)
                off = args[0] - ARENA
                if not 0 <= off < ARENA_BYTES - len(lit) - 1:
                    continue
                mem[off:off + len(lit) + 1] = lit + b"\0"
                mem = bytes(mem)
                seq = [c_strcmp(lit, x) for x in lits]
                for _ in range(6):
                    got = probe(args, mem, {"strcmp": seq})
                    new = [c_strcmp(lit, x) for x in got]
                    if new == seq[:len(new)] and len(new) <= len(seq):
                        seq = new
                        break
                    seq = new
                out.append((0, args, mem, {}, {"strcmp": seq or [1]}))
            return out
        finally:
            s.m.cpu.hook_del(hook)


def cstr(cpu, address, limit=256):
    try:
        data = bytes(cpu.mem_read(address, limit))
    except uc.UcError:
        return b""
    return data.split(b"\0", 1)[0]


def c_strcmp(a, b):
    """newlib strcmp: the difference of the first differing bytes (as unsigned char)."""
    a, b = a + b"\0", b + b"\0"
    for x, y in zip(a, b):
        if x != y or not x:
            return (x - y) & 0xffffffff
    return 0


PHY43 = PhyConfig("libphy", ("wave43",), "phy_cases", [(0x60006000, 0x60041000), (0x600C0000, 0x600C1000)])
PHY44 = PhyConfig("libphy", ("wave44",), "phy_cases", [(0x60000000, 0x60041000), (0x600C0000, 0x600C1000)])
RFTEST = PhyConfig("librftest", ("wave52",), "rftest_cases",
                   [(0x60000000, 0x60041000), (0x600C0000, 0x600C4000), (0x410000, 0x450000),
                    (0x3fcb0000, 0x3fcf0000)])



class MacConfig(PhyConfig):
    """libpp (wave31, wave39..wave42) and libcoexist (wave45).

    Same domain as PhyConfig: any scalar argument, any initial word of the MMIO window
    the family maps (the verifier fills it per case; a case may overlay single words),
    any callee result (one RET_MAP slot per callback) and any non-pointer arena word.
    Protected besides the pointer words: the fixture's own mode words, which the Python
    callbacks read and the body never does (wave41 RESORT_FLAG / TXFRAG_FLAG, wave45's
    per-call return-sequence block at SEQ_OFFSET). Mutating those would switch the
    fixture's model, not the body's input."""

    def mode_words(self, name):
        family = TARGETS[name][3]
        cb = self.callbacks(name)
        if family == "wave41":
            return [(cb.RESORT_FLAG_OFF, cb.RESORT_FLAG_OFF + 4), (cb.TXFRAG_FLAG, cb.TXFRAG_FLAG + 4)]
        if family == "wave45":
            return [(cb.SEQ_OFFSET, cb.SEQ_OFFSET + 0x100)]
        return []

    def protected(self, name, base):
        return sorted(super().protected(name, base) + self.mode_words(name))

    def nullable(self, name, base):
        """Pointer words (arena, region or callback-stub addresses) may become NULL, and
        pointer arguments likewise: an unset global or hook, an empty link, a callee that
        returned NULL. A NULL the body dereferences or calls faults on retail (nothing is
        mapped below 0x10000), so such a case is never kept. Every kept NULL case is checked
        against the body's own NULL test in evidence/search-pp/README.md."""
        mode = self.mode_words(name)
        return {lo for lo, hi in super().protected(name, base) if not any(a <= lo < b for a, b in mode)}

    def bufs(self, name):
        if TARGETS[name][3] == "wave45":
            # wave45's free buffers (case_families/wave45.py); 0x2800.. holds its tables.
            return [ARENA + 0x1000 + 0x180 * i for i in range(4)]
        return ArchiveConfig.bufs(self, name)

    def seed_cases(self, s, base):
        """esp_coex_adapter_register: ESP-IDF's own registration, an esp_coex_adapter_funcs_t
        with _version COEX_ADAPTER_VERSION (2) at +0 and _magic COEX_ADAPTER_MAGIC
        (0xDEADBEAF) at +76 (esp_coexist_adapter.h), into a free buffer, with nothing
        registered yet (g_coa_funcs_p, arena + 0x2300, NULL)."""
        if s.name != "esp_coex_adapter_register" or not base:
            return []
        args, memory = base[0]
        mem = bytearray(memory)
        buf = 0x1000
        mem[buf:buf + 0x80] = bytes(0x80)
        mem[buf:buf + 4] = (2).to_bytes(4, "little")
        mem[buf + 76:buf + 80] = (0xDEADBEAF).to_bytes(4, "little")
        mem[0x2300:0x2304] = bytes(4)
        return [(0, (ARENA + buf,) + tuple(args[1:]), bytes(mem), {}, None)]


PP = [MacConfig("libpp", ("wave31", "wave39"), "pp_cases", [(0x60033000, 0x60036000), (0x6001c000, 0x6001e000)]),
      MacConfig("libpp", ("wave40",), "pp_cases", [(0x60032000, 0x60036000), (0x6001c000, 0x6001e000)]),
      MacConfig("libpp", ("wave41",), "pp_cases", [(0x60035000, 0x60036000)]),
      MacConfig("libpp", ("wave42",), "pp_cases", [(0x60033000, 0x60036000)])]
COEX = MacConfig("libcoexist", ("wave45",), "coex_cases", [(0x60000000, 0x60041000)])


class EspnowConfig(MacConfig):
    """libespnow (wave48; evidence/c3-snowball-02).

    Same domain as MacConfig (wave48 maps no MMIO): any scalar argument, any callee result
    (one RET_MAP slot per callback), any non-pointer arena word; a pointer word may become
    NULL where ESP-IDF itself can leave it NULL: the ESP-NOW lock before esp_now_init
    creates it, an empty peer list or link, an unregistered send/receive callback, a
    failed allocation.

    Never NULL (a NULL there is outside the input domain: esp_wifi_init always installs
    them, and wave49 labels such cases beyond-domain): the g_osi_funcs_p and g_wifi_nvs
    pointers, the OS adapter jump table they point to, and the fixture's CCMP function
    tables. Mutations never write wave48's model tags (ALLOC_SEQ_TAG, FETCH_SEQ_TAG, CALLBITS_TAG, PEERFILL_TAG):
    those values switch the fixture's callback model, not the body's input."""

    ABI_NEVER_NULL = [(0x810, 0x814), (0x840, 0x844), (0x2400, 0x2600), (0x37c0, 0x3800), (0x3f40, 0x3f80)]
    SEQ_TAGS = [(0xa55a0000, 0xa55e0000)]  # ALLOC_SEQ_TAG .. PEERFILL_TAG (wave48_callbacks)

    def forbidden(self, name):
        return super().forbidden(name) + self.SEQ_TAGS

    def protected(self, name, base):
        return sorted(set(super().protected(name, base)) | set(self.ABI_NEVER_NULL))

    def nullable(self, name, base):
        return {lo for lo in super().nullable(name, base)
                if not any(a <= lo < b for a, b in self.ABI_NEVER_NULL)}


ESPNOW = EspnowConfig("libespnow", ("wave48",), "espnow_cases", [])

CONFIGS = [MeshConfig(), BtdmConfig(), ScanBeaconConfig(), PHY43, PHY44, RFTEST, *PP, COEX, ESPNOW]


def config_for(name):
    family = TARGETS[name][3]
    for cfg in CONFIGS:
        if family in cfg.families:
            return cfg
    raise SystemExit(f"{name}: no case-search configuration for family {family}")


def decode_branch(insn, size):
    """(rs1, rs2) register numbers for a conditional branch; rs2 0 for compare-with-zero."""
    if size == 2:
        return 8 + ((insn >> 7) & 7), 0
    return (insn >> 15) & 31, (insn >> 20) & 31


BLE_ACTIVITY_MAX = 6  # CONFIG_BT_CTRL_BLE_MAX_ACT default
# Argument classes by C parameter name (as btdm_flash_search.py): --strict-domain only.
NAME_CLASSES = (
    (r"^(src_id|dest_id|opcode|msgid|msg_id|task\w*)$", ("id16",)),
    (r"^(callback|cb|func\w*|handler)$", ("keep",)),
    (r"(link_id|activity|actv|act_?id|act_?idx|sync_id|^id$|^idx$|^index$|^link$|conidx|con_?idx|conhdl|con_?hdl|handle)",
     ("idx",)),
    (r"(length|^len$|_len$|size|offset)", ("len",)),
    (r"(status|reason|error|mode|enable|type|state|proc_id|role|phy|flag)", ("bits", 8, False)),
    (r"(ptr|addr|buf|param|data|packet|indication|^ind$|cmd|desc|hdr|pkt|env|list|elt|event_p)", ("keep",)),
)


def arg_classes(source, fn):
    """Per-argument class from the candidate's C prototype, or None when it does not parse
    (the arguments then keep their base values)."""
    import re
    if not source:
        return None
    m = re.search(r"\b" + re.escape(fn) + r"\s*\(([^)]*)\)\s*\{", Path(source).read_text(errors="ignore"))
    if not m:
        return None
    params = [p.strip() for p in m.group(1).replace("\n", " ").split(",") if p.strip()]
    if params in ([], ["void"]):
        return []
    names = [re.sub(r"\[.*\]", "", p).split()[-1].lstrip("*") for p in params if p != "..."]
    if fn.endswith("_handler") and len(params) == 4 and all(re.fullmatch(r"arg\d", n) for n in names):
        # A kernel message handler (ke_msg_func_t) under generic names: (msgid, param, dest_id,
        # src_id); the ids are 16-bit ke_msg_id_t/ke_task_id_t, zero-extended by the caller.
        return [("id16",), ("keep",), ("id16",), ("id16",)]
    out = []
    for p in params:
        if p == "...":
            return None
        name = re.sub(r"\[.*\]", "", p).split()[-1].lstrip("*")
        named = next((c for rx, c in NAME_CLASSES if re.search(rx, name)), None)
        if "*" in p:
            out.append(("keep",))
        elif named:
            out.append(named)
        elif re.search(r"\b(bool|_Bool)\b", p):
            out.append(("bits", 1, False))
        elif re.search(r"\b(u?int8_t|(un)?signed char|char)\b", p):
            out.append(("bits", 8, p.lstrip().startswith(("int8_t", "signed"))))
        elif re.search(r"\b(u?int16_t|(unsigned )?short)\b", p):
            out.append(("bits", 16, p.lstrip().startswith(("int16_t", "short"))))
        else:
            out.append(("u32",))
    return out


def clamp(cls, v):
    v &= 0xffffffff
    if cls[0] == "idx":
        return v % BLE_ACTIVITY_MAX
    if cls[0] == "len":
        return v & 0xff
    if cls[0] == "id16":
        return v & 0xffff
    if cls[0] == "bits":
        n, signed = cls[1], cls[2]
        v &= (1 << n) - 1
        if signed and v >> (n - 1):
            v = (v - (1 << n)) & 0xffffffff
    return v


def rom_constants(elf, names):
    """[lo, hi) of each named absolute symbol, up to the next symbol (at most 0x100 bytes)."""
    from elftools.elf.elffile import ELFFile
    with open(elf, "rb") as f:
        syms = sorted({s["st_value"] for s in ELFFile(f).get_section_by_name(".symtab").iter_symbols()
                       if s.name and s["st_value"]} | set())
    with open(elf, "rb") as f:
        named = {s.name: s["st_value"] for s in ELFFile(f).get_section_by_name(".symtab").iter_symbols() if s.name in names}
    out = []
    for lo in named.values():
        nxt = min([a for a in syms if a > lo] + [lo + 0x100])
        out.append((lo, min(nxt, lo + 0x100)))
    return out


def text_range(elf):
    from elftools.elf.elffile import ELFFile
    with open(elf, "rb") as f:
        sec = ELFFile(f).get_section_by_name(".text")
        return sec["sh_addr"], sec["sh_addr"] + sec["sh_size"]


def with_overlay(memory, overlay, ret_by_cb=None):
    """Case memory carrying overlay writes {address: byte} and optional ret_by_cb."""
    if not overlay and not ret_by_cb:
        return bytes(memory)
    m = T.CaseMemory(memory)
    if overlay:
        m.overlay = tuple((a, bytes.fromhex(h)) for a, h in runs(overlay))
    if ret_by_cb:
        m.ret_by_cb = ret_by_cb
    return m


def runs(overlay):
    out = []
    for a in sorted(overlay):
        if out and out[-1][0] + len(out[-1][1]) == a:
            out[-1][1].append(overlay[a])
        else:
            out.append([a, bytearray([overlay[a]])])
    return [[a, bytes(b).hex()] for a, b in out]


class Searcher:
    def __init__(self, elf, name, cfg, cand_elf=None, strict=False):
        self.name = name
        self.cfg = cfg
        self.strict = strict
        self.m = V.Machine(elf, name, track=True)
        self.cand = V.Machine(cand_elf, name) if cand_elf else None
        self.cb = cfg.callbacks(name)
        self.reads = {}
        self.ov_reads = {}
        self.cmpvals = set()
        self.fill = None
        self.bad_exec = False
        self.m.cpu.hook_add(uc.UC_HOOK_MEM_READ, self._read, begin=ARENA, end=ARENA + ARENA_BYTES - 1)
        self.regions = cfg.overlay_regions(name) if cfg.overlay else []
        for lo, hi in self.regions:
            self.m.cpu.hook_add(uc.UC_HOOK_MEM_READ, self._ov_read, begin=lo, end=hi - 1)
        if self.regions:
            self.m.cpu.hook_add(uc.UC_HOOK_CODE, self._entry, begin=self.m.entry, end=self.m.entry)
        if cfg.exec_ok(name):
            for lo, hi in ((ARENA, 0x450000), (0x3f000000, 0x40000000), (0x60000000, 0x60100000)):
                self.m.cpu.hook_add(uc.UC_HOOK_CODE, self._exec, begin=lo, end=hi - 1)
        self.branch_ops = {}
        for pc in self.m.edges:
            raw = bytes(self.m.cpu.mem_read(pc, 4))
            insn = int.from_bytes(raw, "little")
            size = 2 if (insn & 3) != 3 else 4
            self.branch_ops[pc] = decode_branch(insn, size)
            self.m.cpu.hook_add(uc.UC_HOOK_CODE, self._cmp, begin=pc, end=pc)
        self.text_read = False
        self.rom_constants = []
        if strict:
            lo, hi = text_range(elf)
            self.m.cpu.hook_add(uc.UC_HOOK_MEM_READ, self._text, begin=lo, end=hi - 1)
            self.rom_constants = rom_constants(elf, cfg.rom_constant_symbols)

    def _text(self, cpu, access, address, size, value, _):
        # A data load from .text: a made-up pointer that lands in code (the images differ there).
        self.text_read = True

    def _read(self, cpu, access, address, size, value, _):
        self.reads[address] = max(size, self.reads.get(address, 0))

    def _ov_read(self, cpu, access, address, size, value, _):
        self.ov_reads[address] = max(size, self.ov_reads.get(address, 0))

    def _exec(self, cpu, address, size, _):
        self.bad_exec = True
        cpu.emu_stop()

    def _entry(self, cpu, address, size, _):
        if self.fill is None:
            # The fixture's out-of-arena fill as the body sees it (first base case, no overlay).
            self.fill = {lo: bytes(cpu.mem_read(lo, hi - lo)) for lo, hi in self.regions}

    def fill_byte(self, address):
        for lo, data in self.fill.items():
            if lo <= address < lo + len(data):
                return data[address - lo]
        return 0

    def _cmp(self, cpu, address, size, _):
        r1, r2 = self.branch_ops[address]
        for r in (r1, r2):
            v = cpu.reg_read(rv.UC_RISCV_REG_X0 + r) if r else 0
            self.cmpvals.add(v & 0xffffffff)

    def state(self, machine):
        return {k: v for k, v in machine.__dict__.items() if k.startswith(self.cfg.state_prefixes)} \
            if self.cfg.state_prefixes else {}

    def restore(self, machine, saved):
        if not self.cfg.state_prefixes:
            return
        for k in [k for k in machine.__dict__ if k.startswith(self.cfg.state_prefixes)]:
            del machine.__dict__[k]
        machine.__dict__.update(saved)

    def try_case(self, args, memory, index, found=False):
        """Run retail; return (new_outcomes, edges_before, state_before, result) or None if
        retail does not return cleanly or leaves the domain. With --strict-domain, a newly
        found case (found=True) is also rejected when retail asserts or loads from .text."""
        before = {pc: set(e) for pc, e in self.m.edges.items()}
        saved = self.state(self.m)
        self.reads = {}
        self.ov_reads = {}
        self.bad_exec = False
        self.text_read = False
        try:
            result = self.m.run(args, memory, index)
            if self.bad_exec:
                raise ValueError("retail executed outside code (case-made code pointer)")
            if found and self.strict:
                if self.text_read:
                    raise ValueError("retail loads data from .text (case-made pointer)")
                if any(isinstance(c, tuple) and c and c[0] in self.cfg.asserts for c in self.m.band_calls):
                    raise ValueError("retail asserts (input outside the controller's invariants)")
        except (ValueError, uc.UcError):
            self.m.edges = before
            self.restore(self.m, saved)
            return None
        new = sum(len(self.m.edges[pc] - before[pc]) for pc in before)
        return new, before, saved, result

    def commit_candidate(self, args, memory, index, expected):
        if not self.cand:
            return None
        try:
            actual = self.cand.run(args, memory, index)
        except (ValueError, uc.UcError) as exc:
            return f"candidate error: {exc}"
        if actual != expected:
            d = shared.difference(expected, actual)
            e, a = expected[2], actual[2]
            k = next((i for i in range(min(len(e), len(a))) if e[i] != a[i]), min(len(e), len(a)))
            d["first_call_difference"] = k
            d["retail_calls"] = [str(c) for c in e[max(0, k - 2):k + 3]]
            d["candidate_calls"] = [str(c) for c in a[max(0, k - 2):k + 3]]
            if d["first_arena_difference"] is not None:
                o = d["first_arena_difference"] & ~3
                d["arena_at"] = [hex(o), expected[1][o:o + 8].hex(), actual[1][o:o + 8].hex()]
            return d
        return None


def mutate(rng, s, memory, args, reads, called_slots, nargs, bufs, guard=(), overlay=None, ov_reads=None,
           rbc=None, callees=None, pick_base=0):
    cfg = s.cfg
    mem = bytearray(memory)
    args = list(args)
    # Base cases of one body can differ in argument count (wave48's targeted cases): mutate
    # only arguments this case has.
    nargs = min(nargs, len(args))
    overlay = dict(overlay or {})
    rbc = {k: (list(v) if isinstance(v, list) else v) for k, v in (rbc or {}).items()}
    strict = s.strict
    targets = [(a, n) for a, n in reads.items()
               if not any(lo <= a - ARENA + k < hi for lo, hi in guard for k in (0, n - 1, 3 - ((a - ARENA) & 3)))]
    if strict:
        # No forged pointers: a word holding a pointer in the base cases only becomes NULL.
        targets = [(a, n) for a, n in targets if not any((a + k - ARENA) & ~3 in s.ptr_words for k in range(n))]
    ov_targets = [(a, n) for a, n in (ov_reads or {}).items() if a not in s.ov_guard] if ov_reads else []
    forbidden = s.forbidden
    cfg.pre_mutate(rng, mem)
    for _ in range(rng.choice((1, 1, 1, 2, 2, 3, 4, 6))):
        choice = rng.random()
        pool = list(s.cmpvals)

        def value(cur):
            v = raw_value(cur)
            if strict and cfg.is_ptr_value(v):
                return 0
            # Never point into code or read-only data: retail and candidate images differ there.
            return 0 if any(lo <= v < hi for lo, hi in forbidden) else v

        def raw_value(cur):
            r = rng.random()
            if r < 0.35 and pool:
                v = rng.choice(pool)
                return (v + rng.choice((0, 0, 0, 1, -1))) & 0xffffffff
            if r < 0.6:
                return rng.choice(INTERESTING)
            if r < 0.75:
                return rng.choice(bufs)
            if r < 0.85:
                return (cur + rng.choice((1, -1, 2, -2))) & 0xffffffff
            if r < 0.92:
                return cur ^ (1 << rng.randrange(32))
            return rng.getrandbits(32)
        if strict and choice < 0.12:
            # Arguments by class from the C prototype; pointers and unparsed prototypes keep theirs.
            classes = s.arg_cls or []
            free = [i for i in range(min(nargs, len(classes))) if classes[i][0] != "keep" and i not in s.fixed_args]
            if free:
                i = rng.choice(free)
                args[i] = clamp(classes[i], value(args[i]))
        elif strict and choice < 0.16:
            # A pointer word the run read (arena or overlay) becomes NULL: an idle environment,
            # an empty link, an unregistered hook. Retail faults if it dereferences it.
            read = [o for o in s.ptr_words if any(ARENA + o + k in reads for k in range(4))]
            ov_read = [a for a in s.ov_ptr_words if ov_reads and any(a + k in ov_reads for k in range(4))]
            if read and (not ov_read or rng.random() < 0.5):
                off = rng.choice(read)
                mem[off:off + 4] = bytes(4)
            elif ov_read:
                a0 = rng.choice(ov_read)
                for k in range(4):
                    overlay[a0 + k] = 0
        elif strict and choice < 0.36 and callees:
            # Per-callback results (ret_by_cb): 0..0xffff, one value or one per call.
            names = [c for c in callees if cfg.callee_ok(c)]
            if names:
                c = rng.choice(names)
                v = value(0) & 0xffff
                n = callees[c]
                if n > 1 and rng.random() < 0.4:
                    cur = rbc.get(c)
                    seq = list(cur) if isinstance(cur, list) else [cur if cur is not None else s.ret_default] * n
                    seq += [seq[-1]] * (n - len(seq))
                    seq[rng.randrange(n)] = v
                    rbc[c] = seq[:max(n, 1)]
                else:
                    rbc[c] = v
        elif choice < 0.12 and nargs:
            i = rng.randrange(nargs)
            if i not in s.fixed_args:  # pointer arguments keep their base value
                args[i] = value(args[i])
            elif s.null_words:  # ... or, where the config allows it, become NULL
                args[i] = 0
        elif choice < 0.16 and s.null_words:
            # A pointer word the run read becomes NULL (an unset global, an empty list
            # link, a callee that returned NULL). Retail faults if it dereferences it, and
            # a faulting case is never kept.
            read = [o for o in s.null_words if any(ARENA + o + k in reads for k in range(4))]
            if read:
                off = rng.choice(read)
                mem[off:off + 4] = bytes(4)
        elif choice < 0.30 and called_slots:
            slot = rng.choice(called_slots) - ARENA
            cur = int.from_bytes(mem[slot:slot + 4], "little")
            mem[slot:slot + 4] = (value(cur) & (0xffff if strict else 0xffffffff)).to_bytes(4, "little")
        elif ov_targets and choice < 0.60:
            addr, size = rng.choice(ov_targets)
            if rng.random() < 0.3:
                size = 4
                addr &= ~3
            if any(a in s.ov_guard for a in range(addr, addr + size)):
                continue
            cur = int.from_bytes(bytes(overlay.get(a, s.fill_byte(a)) for a in range(addr, addr + size)), "little")
            v = value(cur) & ((1 << (8 * size)) - 1)
            for k, b in enumerate(v.to_bytes(size, "little")):
                if s.fill_byte(addr + k) == b:
                    overlay.pop(addr + k, None)
                else:
                    overlay[addr + k] = b
        elif targets:
            addr, size = rng.choice(targets)
            off = addr - ARENA
            if rng.random() < 0.3:
                size = 4
                off &= ~3
            size = min(size, ARENA_BYTES - off)
            cur = int.from_bytes(mem[off:off + size], "little")
            v = value(cur) & ((1 << (8 * size)) - 1)
            mem[off:off + size] = v.to_bytes(size, "little")
    if strict:
        # Checked against the base case (not the parent, which may be a stored case found under
        # the round-1 rules): a word that differs from the base and holds a pointer (a sub-word
        # write can assemble one) reverts to the base; so does an overlay word that does, and
        # any overlay byte of a ROM constant table. Arguments are re-clamped to their class.
        base_mem = s.base_mem[pick_base]
        for w in range(0, ARENA_BYTES, 4):
            if mem[w:w + 4] != base_mem[w:w + 4] and cfg.is_ptr_value(int.from_bytes(mem[w:w + 4], "little")):
                mem[w:w + 4] = base_mem[w:w + 4]
        for a in [a for a in overlay if a in s.rom_guard]:
            del overlay[a]
        for a0 in {a & ~3 for a in overlay}:
            word = bytes(overlay.get(a0 + k, s.fill_byte(a0 + k)) for k in range(4))
            fill = bytes(s.fill_byte(a0 + k) for k in range(4))
            if word != fill and cfg.is_ptr_value(int.from_bytes(word, "little")):
                for k in range(4):
                    overlay.pop(a0 + k, None)
        for i, cls in enumerate((s.arg_cls or [])[:len(args)]):
            if cls[0] != "keep" and i not in s.fixed_args:
                args[i] = clamp(cls, args[i])
                if cfg.is_ptr_value(args[i]):
                    args[i] = 0
        return tuple(args), bytes(mem), overlay, rbc or None
    if cfg.overlay:
        return tuple(args), bytes(mem), overlay
    return tuple(args), bytes(mem)


def diff(base, mem):
    out, i = [], 0
    while i < len(mem):
        if mem[i] != base[i]:
            j = i
            while j < len(mem) and (mem[j] != base[j] or (j + 1 < len(mem) and mem[j + 1] != base[j + 1])):
                j += 1
            out.append([i, mem[i:j].hex()])
            i = j
        else:
            i += 1
    return out


def overlay_guard(s):
    """Overlay bytes never mutated: the function tables and every fill word holding a
    callback-stub or table address."""
    guard = set()
    if not s.fill:
        return guard
    for lo, data in s.fill.items():
        for off in range(0, len(data) - 3, 4):
            v = int.from_bytes(data[off:off + 4], "little")
            if s.cfg.is_abi(s.name, v):
                guard.update(range(lo + off, lo + off + 4))
    return guard


def entry_overlay(entry):
    out = {}
    for address, data in entry.get("overlay", ()):
        for k, b in enumerate(bytes.fromhex(data)):
            out[address + k] = b
    return out


def callee_counts(machine):
    return Counter(c[0] for c in machine.band_calls if isinstance(c, tuple) and c and isinstance(c[0], str))


def search(name, source, iters, seed, time_limit, replay=False, resume=None, cfg=None, strict=False, target=None):
    cfg = cfg or config_for(name)
    if strict and not getattr(cfg, "strict_ok", False):
        raise SystemExit(f"{name}: --strict-domain is only defined for libbtdm_app")
    rng = random.Random(seed)
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        code, error = V.build(work, name, Path(source) if source else None)
        if code:
            raise SystemExit(f"build failed: {error}")
        s = Searcher(work / "retail.elf", name, cfg, work / "candidate.elf" if source else None, strict)
        base = cfg.base_cases(name)
        callees = {}  # id(corpus entry) -> Counter of the callees its run called (--strict-domain)
        cb = s.cb
        base_divergences = []
        corpus = []  # (base_index, args, memory, reads, called_slots[, overlay, ov_reads])
        index = 0
        base_faults = []
        held = set(cfg.held(name))
        for bi, (args, memory) in enumerate(base):
            if bi in held:
                continue
            got = s.try_case(args, memory, index)
            if got is None:
                if not cfg.overlay:
                    raise SystemExit(f"base case {bi} fails on retail")
                # The verifier will reject this body on the base case itself; still
                # search from the clean base cases (the replay keeps the order).
                base_faults.append(bi)
                index += 1
                continue
            d = s.commit_candidate(args, memory, index, got[3]) if s.cand else None
            if d:
                base_divergences.append(dict(case=index, diagnostic=d))
            called = cfg.called_slots(s.m, cb)
            if cfg.overlay:
                corpus.append((bi, args, memory, dict(s.reads), called, {}, dict(s.ov_reads), None))
            else:
                corpus.append((bi, args, memory, dict(s.reads), called))
            callees[id(corpus[-1])] = callee_counts(s.m)
            index += 1
        if not corpus:
            raise SystemExit("every base case fails on retail")
        s.ov_guard = overlay_guard(s)
        s.fixed_args = cfg.fixed_args(name, base)
        s.null_words = cfg.nullable(name, base)
        s.forbidden = cfg.forbidden(name)
        if strict:
            s.arg_cls = arg_classes(source, name)
            s.fixed_args = {i for i, v in enumerate(base[0][0]) if any(cfg.is_ptr_value(b[0][i]) for b in base)
                            or cfg.is_ptr_value(v)}
            abi = {lo for lo, _ in cfg.protected(name, base)}
            s.ptr_words = {off for _, memory in base for off in range(0, ARENA_BYTES, 4)
                           if cfg.is_ptr_value(int.from_bytes(memory[off:off + 4], "little"))
                           and not any(lo <= ARENA + off < hi for lo, hi in cfg.arg_buffers)} - abi
            s.ov_ptr_words = set()
            for lo, data in (s.fill or {}).items():
                for off in range(0, len(data) - 3, 4):
                    v = int.from_bytes(data[off:off + 4], "little")
                    if cfg.is_ptr_value(v) and not cfg.is_abi(name, v):
                        s.ov_ptr_words.add(lo + off)
            s.ov_guard |= {a + k for a in s.ov_ptr_words for k in range(4)}
            # ROM constant tables the fixture places in the overlay region (the P-256 modulus and
            # its length word, ...): read-only in firmware, so never mutated.
            s.rom_guard = {a for lo, hi in s.rom_constants for a in range(lo, hi)}
            s.ov_guard |= s.rom_guard
            s.base_mem = [m for _, m in base]
            slot = getattr(cb, "RET_SLOT", None)
            s.ret_default = int.from_bytes(base[0][1][slot - ARENA:slot - ARENA + 4], "little") if slot else 0
        total = len(s.m.edges)
        start_both = sum(len(e) == 2 for e in s.m.edges.values())
        bufs = cfg.bufs(name)
        nargs = len(base[0][0])
        guard = cfg.protected(name, base)
        accepted, divergences = [], []
        rejected = 0
        if replay:
            # Re-run the stored cases (after the base cases, as the verifier does).
            for args, memory in cfg.stored_cases(name, base):
                got = s.try_case(args, memory, index)
                if got is None:
                    divergences.append(dict(case=index, diagnostic="retail does not return cleanly"))
                else:
                    d = s.commit_candidate(args, memory, index, got[3]) if s.cand else None
                    if d:
                        divergences.append(dict(case=index, diagnostic=d))
                index += 1
            iters = 0
        if resume is not None and resume.is_file():
            # Continue an earlier search: replay its cases in order, then keep searching.
            for entry in json.loads(resume.read_text())["cases"]:
                memory = bytearray(base[entry["base"]][1])
                for offset, data in entry["diff"]:
                    chunk = bytes.fromhex(data)
                    memory[offset:offset + len(chunk)] = chunk
                ov = entry_overlay(entry)
                rbc = entry.get("ret_by_cb")
                args, memory = tuple(entry["args"]), bytes(memory)
                rmem = with_overlay(memory, ov, rbc) if cfg.overlay else memory
                got = s.try_case(args, rmem, index)
                if got is None:
                    break
                d = s.commit_candidate(args, rmem, index, got[3]) if s.cand else None
                if d:
                    divergences.append(dict(case=index, diagnostic=d))
                called = cfg.called_slots(s.m, cb)
                if cfg.overlay:
                    corpus.append((entry["base"], args, memory, dict(s.reads), called, ov, dict(s.ov_reads), rbc))
                else:
                    corpus.append((entry["base"], args, memory, dict(s.reads), called))
                callees[id(corpus[-1])] = callee_counts(s.m)
                accepted.append(entry)
                index += 1
        if not replay:
            # Archive-specific seed cases (e.g. one per command string), kept like found cases.
            for bi, args2, mem2, ov2, rbc2 in cfg.seed_cases(s, base):
                run_mem = with_overlay(mem2, ov2, rbc2)
                got = s.try_case(args2, run_mem, index)
                if got is None or not got[0]:
                    if got is not None:
                        s.restore(s.m, got[2])
                    continue
                corpus.append((bi, args2, mem2, {**corpus[0][3], **s.reads}, cfg.called_slots(s.m, cb), ov2,
                               dict(s.ov_reads), rbc2))
                d = s.commit_candidate(args2, run_mem, index, got[3]) if s.cand else None
                if d:
                    divergences.append(dict(case=index, diagnostic=d))
                entry = dict(base=bi, args=list(args2), diff=diff(base[bi][1], mem2))
                if ov2:
                    entry["overlay"] = runs(ov2)
                if rbc2:
                    entry["ret_by_cb"] = rbc2
                accepted.append(entry)
                index += 1
        resumed_both = sum(len(e) == 2 for e in s.m.edges.values())
        resumed = len(accepted)
        t0 = time.monotonic()
        stale = 0
        it = -1
        last_gain = -1   # calibration: the last iteration that accepted a case
        stop = "iterations"  # why the search ended: iterations, complete, stale or time
        for it in range(iters):
            if time.monotonic() - t0 > time_limit:
                stop = "time"
                break
            if all(len(e) == 2 for e in s.m.edges.values()) or stale > STALE[0]:
                stop = "complete" if stale <= STALE[0] else "stale"
                break
            if target is not None and target <= {pc - s.m.entry for pc, e in s.m.edges.items() if len(e) == 2}:
                stop = "target"  # calibration only (--until-covered): never used for a pinned pool
                break
            # Prefer recent finds: they tend to sit deeper in the body.
            pick = corpus[-1 - min(int(rng.expovariate(0.15)), len(corpus) - 1)] if rng.random() < 0.6 else rng.choice(corpus)
            if strict:
                bi, args, memory, reads, called, ov, ovr, rbc0 = pick
                args2, mem2, ov2, rbc = mutate(rng, s, memory, args, reads, called, nargs, bufs, guard, ov, ovr,
                                               rbc0, callees.get(id(pick)), bi)
                run_mem = with_overlay(mem2, ov2, rbc)
            elif cfg.overlay:
                bi, args, memory, reads, called, ov, ovr, rbc = pick
                args2, mem2, ov2 = mutate(rng, s, memory, args, reads, called, nargs, bufs, guard, ov, ovr)
                run_mem = with_overlay(mem2, ov2, rbc)
            else:
                bi, args, memory, reads, called = pick
                args2, mem2 = mutate(rng, s, memory, args, reads, called, nargs, bufs, guard)
                run_mem = mem2
            got = s.try_case(args2, run_mem, index, found=True)
            if got is None:
                rejected += 1
                continue
            new, before, saved, result = got
            if not new:
                s.restore(s.m, saved)
                stale += 1
                continue
            stale = 0
            last_gain = it
            called2 = cfg.called_slots(s.m, cb)
            reads2 = {**reads, **s.reads}
            if cfg.overlay:
                corpus.append((bi, args2, mem2, reads2, called2, ov2, {**ovr, **s.ov_reads}, rbc))
            else:
                corpus.append((bi, args2, mem2, reads2, called2))
            if strict:
                callees[id(corpus[-1])] = callee_counts(s.m) | Counter(callees.get(id(pick), {}))
            d = s.commit_candidate(args2, run_mem, index, result) if s.cand else None
            if d:
                divergences.append(dict(case=index, diagnostic=d))
            entry = dict(base=bi, args=list(args2), diff=diff(base[bi][1], mem2))
            if cfg.overlay and ov2:
                entry["overlay"] = runs(ov2)
            if cfg.overlay and rbc:
                entry["ret_by_cb"] = rbc
            accepted.append(entry)
            index += 1
        both = sum(len(e) == 2 for e in s.m.edges.values())
        unreached = sorted(hex(pc - s.m.entry) for pc, e in s.m.edges.items() if len(e) != 2)
        out = dict(function=name, base_cases=len(base), total=total, both_before=start_both, both_after=both,
                   resumed_cases=resumed, both_resumed=resumed_both,
                   cases=accepted, unreached=unreached, divergences=base_divergences + divergences,
                   iterations=it + 1, last_gain_iteration=last_gain, seconds=round(time.monotonic() - t0, 1), stop=stop)
        if cfg.overlay:
            out.update(rejected=rejected, base_faults=base_faults)
        return out


def main(argv=None, cfg=None, out_default=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("name", choices=TARGETS)
    p.add_argument("--source")
    p.add_argument("--iters", type=int, default=20000)
    p.add_argument("--seconds", type=float, default=120)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--out", type=Path, default=out_default)
    p.add_argument("--resume", action="store_true", help="replay --out/<name>.json first and append to it")
    p.add_argument("--stale", type=int, default=8000)
    p.add_argument("--divergences", type=Path, help="write every divergence (case index, diagnostic) here")
    p.add_argument("--summary", type=Path, help="write the run summary (JSON) here")
    p.add_argument("--replay", action="store_true", help="only re-run the stored cases and report divergences")
    p.add_argument("--write", action="store_true", help="write <out>/<name>.json when cases were found")
    p.add_argument("--strict-domain", action="store_true",
                   help="libbtdm_app round 2: per-callback results, no forged pointers, argument classes; "
                        "reject new cases on which retail asserts or loads from .text")
    p.add_argument("--until-covered", help="calibration only: stop once these offsets (comma-separated hex) "
                                           "are reached both ways, and report the iteration count")
    p.add_argument("--require-iteration-bound", action="store_true",
                   help="fail (exit 2, write no pool) if the --seconds cap ends the search before its iteration "
                        "budget, stale limit or full coverage: such a pool would depend on host speed")
    a = p.parse_args(argv)
    cfg = cfg or config_for(a.name)
    out = a.out or HERE / cfg.directory
    STALE[0] = a.stale
    target = {int(x, 16) for x in a.until_covered.split(",") if x} if a.until_covered else None
    r = search(a.name, a.source, a.iters, a.seed, a.seconds, a.replay, (out / f"{a.name}.json") if a.resume else None, cfg,
               a.strict_domain, target)
    summary = {k: v for k, v in r.items() if k != "cases"}
    summary["new_cases"] = len(r["cases"])
    summary["divergences"] = len(r["divergences"])
    print(json.dumps(summary))
    if a.summary:
        a.summary.write_text(json.dumps(summary) + "\n")
    if r["divergences"]:
        print(json.dumps(r["divergences"][:3], default=str)[:3000], file=sys.stderr)
    if a.divergences:
        a.divergences.write_text(json.dumps(r["divergences"], default=str) + "\n")
    if a.require_iteration_bound and r.get("stop") == "time":
        print(f"{a.name}: the {a.seconds:g} s cap ended the search after {r['iterations']} of "
              f"{a.iters} iterations; no pool written (--require-iteration-bound)", file=sys.stderr)
        raise SystemExit(2)
    if a.write and r["cases"]:
        out.mkdir(exist_ok=True)
        (out / f"{a.name}.json").write_text(json.dumps(
            dict(function=a.name, seed=a.seed, generator=cfg.generator, cases=r["cases"]), separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
