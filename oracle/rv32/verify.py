#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""Preflight a retail fixture or grade a candidate independently on RV32."""
import argparse
from functools import partial
import hashlib
import importlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

import chm_callbacks
import candidate_input
import image_addrs
import member_callbacks
import scan_lock
import wave5_callbacks
import wave6_callbacks
import wave7_callbacks
import wave8_callbacks
import wave9_callbacks
import wave10_callbacks
import wave11_callbacks
import wave13_callbacks
import wave14_callbacks
import wave15_callbacks
import wave16_callbacks
import wave17_callbacks
import wave18_callbacks
import wave19_callbacks
import wave20_callbacks
import wave21_callbacks
import wave22_callbacks
import wave23_callbacks
import wave24_callbacks
import wave25_callbacks
import wave26_callbacks
import wave27_callbacks
import wave28_callbacks
import wave29_callbacks
import wave30_callbacks
import wave31_callbacks
import wave39_callbacks
import wave40_callbacks
import wave41_callbacks
import wave42_callbacks
import wave43_callbacks
import wave44_callbacks
import phy_hooks
import phy_hook_cases
import wave45_callbacks
import wave46_callbacks
import wave47_callbacks
import wave48_callbacks
import wave49_callbacks
import wave50_callbacks
import wave51_callbacks
import wave52_callbacks
import wave53_callbacks
import wave54_callbacks
import wave55_callbacks
import wave56_callbacks
import wave57_callbacks
import wave58_callbacks
import scan_beacon_callbacks
import rom_real
import altfill
import hiword
import gret
import calleeargs
import imgref
import log_reentry
import mmiow
import spmem
import spmem_extent
from catalog import archive_for
from ret_width import pair_return
from scan_storage import SCAN_STORAGE
from targets import TARGETS, cases, BTDM_SEARCH_FAMILIES, btdm_stub_conditions, btdm_screen_active, btdm_ptr_rows
# libmesh domain screen (iv) (image_load.py; coordinator ruling 2026-12-20)
IMAGE_LOAD_FAMILIES = ("wave50", "wave51")
_PHY_PTR = None


def phy_ptr_fields(name):
    """The libphy pointer-field screen rows of NAME (phy_ptr_fields.json "bodies"), or None."""
    global _PHY_PTR
    if _PHY_PTR is None:
        _PHY_PTR = json.loads((Path(__file__).resolve().parent / "phy_ptr_fields.json").read_text())["bodies"]
    if TARGETS.get(name, (None,) * 4)[3] not in ("wave43", "wave44"):
        return None
    return _PHY_PTR.get(name)
import btdm_app_fixtures

HERE = Path(__file__).resolve().parent
# Two-register results (uint64_t, int64_t, rwip_time_t, ...): the run also compares a1, the
# high word, whenever ret_width.pair_return() finds a pair type in the catalog prototype or
# the ledger's C. RET64 is only an override for a body neither can describe; it is empty
# because every known pair-returning body now has a pair type in catalog.py
# (evidence/ret64/README.md).
RET64 = set()
sys.path.insert(0, str(HERE.parents[1] / "tools" / "leaf-campaign"))
import verify as shared
from cases import case, IC, NVS, NVS_PTR
sys.path.pop(0)
import domain_label

# --case-edges (opt-in diagnostic): per-case retail branch outcomes, or None when off.
CASE_EDGES = None

REMOVE = HERE.parents[1] / "tools" / "remove-getter-bodies.py"
COUNTRY = "ieee80211_regdomain_get_country"
OUTCOMES = {0: "accepted", 1: "infrastructure_failure", 20: "compile_failure",
            21: "link_failure", 22: "behavior_failure"}


# MMIO load trace (verifier-tighten-01; evidence/verifier-audit-01 class E): every
# load from the peripheral window is recorded as (address, width, value) in program order
# and the candidate's trace must equal retail's on every case. The fixtures give every
# register in a family the same seed word, so without this a load of the wrong register
# (mutant E1: 0x60031008 for 0x6003100c) returns the same value and passes. The value is
# the word the load sees after the family's own read models ran (they are registered
# first), so it is a deterministic function of the case and the trace.
MMIO_LOAD_LO, MMIO_LOAD_HI = 0x60000000, 0x600fffff

# Opt-in per-case read sequences at any address (C3 snowball 07, libpp): for these targets only, a
# case may carry `read_seq` = {address: [value, ...]}; the k-th read of that exact address in a run
# returns the k-th value (the last one repeats), written with the access size. It models a register
# a poll loop waits on, a global a concurrent task changes between two reads, or a stub return slot
# read once per call. Every other target installs nothing and reads exactly as before
# (tools/test_read_seq.py).
READ_SEQ_TARGETS = frozenset({
    # libpp MAC poll loops: the register's ready/busy bit is not yet in its final state on the
    # first poll (real hardware), so the loop's back edge runs.
    "hal_init", "hal_deinit", "hal_mac_deinit",
    # A global another task changes between two reads in the body: pm_allow_tx's
    # g_mesh_is_root (esp_mesh_set_parent/set_type's caller, before the mesh network task runs).
    "pm_allow_tx",
    # pp_create_task's s_wifi_queue re-read (0xea): the rev101 mask-ROM ppTask exit tail.
    "pp_create_task",
    # ppRxFragmentProc's fragment age-out (0x46): the MAC timer at 0x60035000 pinned per case.
    "ppRxFragmentProc",
    # pm_coex_tbtt_process's on_channel (g_pm+15) re-read at 0x60/0x68: ppTask blocks in the coex
    # getters (coex_schm_lock) between 0x46 and 0x68 and the esp_timer task's pm_off_channel clears
    # +15 meanwhile (strength/DOMAINS.md).
    "pm_coex_tbtt_process",
    # esf_buf_alloc_dynamic's used counter (g_eb_list_desc[type]+14), read at 0x3c and again at 0x1ca:
    # esf_buf_free_static (Wi-Fi deinit, after esp_wifi_stop) resets it to 0 while another task's TX
    # allocation is between its increment and its failure undo (coordinator ruling 2026-12-19: in
    # domain; the outcome is a skipped decrement only).
    "esf_buf_alloc_dynamic",
    # wDev_AppendRxBlocks's rx-descriptor reload poll (0xb4..0xc0): the MAC never reports the reload
    # within the 100001-poll budget (register values unconstrained by the C3 TRM: hardware ruling,
    # coordinator 2026-12-18), so the budget runs out and 0xc0 falls through to the list dump.
    "wDev_AppendRxBlocks",
})
# Opt-in hang outcome (coordinator ruling 2026-12-18, COORDINATOR-NOTES.md): for these bodies a
# case may end at an assert's self-jump (`j .`, c.j 0 or jal x0,0). The run stops there and records
# a ("hang",) marker as its terminal outcome (tools/leaf-campaign/verify.py), so retail and the
# candidate must both reach a hang, after the same calls (the wifi_log assert line included).
# Every other body runs exactly as before (tools/test_hang_outcome.py).
HANG_TARGETS = frozenset({
    # 0xae's fall-through (osi+472 NULL after osi+400 != 0): wifi_log line 89, then `j .`. In domain
    # by the xTaskAbortDelay ruling (review 21).
    "pm_coex_recalculate_wifi_time_slice",
    # Peer counters (g_mt+36/+40) and the libnet80211 key masks can disagree with the peer list
    # after concurrent esp_now_* calls (coordinator ruling 2026-12-18): each check logs, then `j .`.
    "mt_deinit",
    # The insert path checks head, tail and both counters against each other; concurrent esp_now_*
    # writers can leave each mismatch (coordinator ruling 2026-12-18): log, then `j .`.
    "mt_add_peer",
})
# Opt-in fault outcome (coordinator ruling 2026-12-18), per body: a load or store whose data address
# is in the NULL region (below FAULT_REGION; nothing is mapped below 0x3c000000 on the ESP32-C3, so
# such an access raises a load/store access fault on silicon) ends the run with a
# ("fault", "load"|"store", data address) marker (tools/leaf-campaign/verify.py). The access kind
# comes from the Unicorn hook type, never from the instruction. Retail and the candidate must fault
# with the same kind at the same data address, after the same calls. Instruction-fetch faults are not
# admitted. Any other unmapped access still raises (a fixture gap). tools/test_fault_outcome.py.
FAULT_TARGETS = frozenset({
    # gWapiSm is cleared (wapi_sm_deinit +0x64) before the WAI rx callback is unregistered (+0x6c);
    # a frame on the Wi-Fi task in between takes the NULL arm (0x12), logs, then loads 4(NULL) at
    # +0x2c. In domain (coordinator ruling 2026-12-18).
    "wapi_sm_rx_pkt",
    # libsmartconfig allocation failure (coordinator approval 2026-12-18): _wifi_calloc returns NULL
    # and the body stores through it before its re-check, sc_init_sniffer_glob +0x2e
    # (sw zero,88(a0)) and TOUCH_Init_guide_glob +0x5e (sw zero,12(a0)). Cases:
    # targets.w49_alloc_fail_cases (evidence/c3-snowball-07/smartconfig/proofs/PROOF-glob-null-rechecks.md).
    "sc_init_sniffer_glob",
    "TOUCH_Init_guide_glob",
    # AirKiss allocation failure reached on legal pipeline chains (coordinator approval 2026-12-18,
    # review 28's fault material). KISS_Find_channel_end +0xb8 (sb s0,24(s1)) stores through
    # pAkTrans after KISS_Init_Glob_Trans's calloc(216) failed. KISS_Find_channel_trans +0x40
    # (lbu a5,30(s0)) loads through pAKGuideGlob when KISS_Init_guide_glob's calloc(34) failed and
    # the restart it posted only re-armed the delay timer (sc_restart_flag set by TOUCH_Deal_with).
    # Cases: stored sc_chains captures with fault_at (sc_pipeline.py; strict replay requires the fault).
    "KISS_Find_channel_end",
    "KISS_Find_channel_trans",
    # KISS_Find_channel_direct +0x184 (sb zero,24(s0)) stores through pAkDiret after
    # KISS_Init_Glob_Diret's calloc failed; reached with the phone's ToDS uplink frames (addr3 the
    # AirKiss group address). sc_channel_timer_cb_local +0x74 (lbu 25 of pETGuideGlob) and +0xf6
    # (lbu 28 of pAKGuideGlob) load through a guide block left NULL by a failed guide calloc whose
    # restart only re-armed the delay timer. Coordinator approval 2026-12-19. Cases: stored
    # sc_chains captures with fault_at.
    "KISS_Find_channel_direct",
    "sc_channel_timer_cb_local",
    # An application log hook (osi _log_write, enabled by SnifGlob+24) that stops smartconfig inside
    # sc_recv_callback_broadcast's region frees the decode table and leaves g_config_data NULL; the
    # region then loads through it (review 33: that path stays outside PROOF-broadcast-slot-flag.md's
    # basis). Cases: stored sc_chains captures with log_hook and fault_at (coordinator 2026-12-19).
    "sc_recv_callback_broadcast",
    # A public esp_now_* call before esp_wifi_init: g_osi_funcs_p and g_espnow_lock are both NULL, and
    # the entry loads the mutex-create slot from 76(NULL) = 0x4c. On the C3 that load is a precise
    # load access fault (locked PMP entry 0, no permissions below 0x20000000; [P-abort] citation:
    # evidence/c3-snowball-08/audit-a1222/libespnow/PROOF-P-abort-pmp-null.md). Audit A-1222.
    "esp_now_add_peer",
    "esp_now_unregister_send_cb",
})
FAULT_REGION = 0x10000
# Opt-in instruction bounds above the default 500000, per body (tools/leaf-campaign/verify.py): a
# poll loop whose budget runs out in a case needs the whole budget emulated.
INSTRUCTION_BOUNDS = {
    # wDev_AppendRxBlocks: 100001 reload polls (0xb4..0xc0) in the budget-exhausted read_seq case.
    "wDev_AppendRxBlocks": 2_000_000,
}
# Opt-out only: body name -> (written reason, ((lo, hi), ...) inclusive address ranges whose
# loads are left out of the comparison for that body). Empty: the whole-ledger survey found
# no body whose MMIO load trace differs. An entry may only mask a nondeterministic or
# time-dependent register and must argue why in its reason.
MMIO_LOAD_EXEMPT = {}


def mmio_load_exempt_ranges(name):
    entry = MMIO_LOAD_EXEMPT.get(name)
    if entry is None:
        return ()
    reason, ranges = entry
    if not (isinstance(reason, str) and reason.strip()) or not ranges:
        raise ValueError(f"MMIO_LOAD_EXEMPT[{name!r}] needs a written reason and at least one range")
    for lo, hi in ranges:
        if not MMIO_LOAD_LO <= lo <= hi <= MMIO_LOAD_HI:
            raise ValueError(f"MMIO_LOAD_EXEMPT[{name!r}]: range {lo:#x}..{hi:#x} outside the MMIO window")
    return tuple(ranges)


def mmio_load_difference(expected, actual):
    """None if the two traces are equal, else where they first differ (for the receipt)."""
    if expected == actual:
        return None
    n = next((i for i, (x, y) in enumerate(zip(expected, actual)) if x != y), min(len(expected), len(actual)))
    def show(seq):
        if n >= len(seq):
            return None
        *ordinal, address, size, value = seq[n]  # (call ordinal,) address, size, value
        return [*ordinal, hex(address), size, hex(value)]
    return dict(position=n, retail_loads=len(expected), candidate_loads=len(actual),
                retail=show(expected), candidate=show(actual))


# Varied-fill second pass (altfill.py; verifier-audit-01 class F). Every case runs again
# with the period-4 ENV_BUF and pointer-argument fills replaced by non-periodic ones, on
# both retail and candidate, compared exactly as in the main pass. It adds comparisons
# only: its retail runs record no branch edges and never serve as the negative control.
# A case where retail faults, runs past the bound or asserts under the varied fill is
# skipped (receipt["altfill"]["skipped"]); a candidate difference is a behavior_failure.
# Opt-out only: body name -> written reason. Empty.
ALTFILL_EXEMPT = {}


# High-word second pass (hiword.py; verifier-audit-01 class H). Every case in which retail or
# the candidate called a 64-bit-result stub (a TSF getter, r_rwip_time_get, __divdi3 and
# relatives) runs again with those calls answered with a varied high word (true 64-bit results
# for division), on both sides, compared like the main pass. Comparisons only, as altfill.
# Opt-out only: body name -> written reason. Empty.
HIWORD_EXEMPT = {}
_hiword = hiword


# Distinct-return second pass (gret.py; verifier-audit-01 class G, section-g.md). In wave53..57
# every stubbed callee without a ret_by_cb entry returns the same RET_SLOT (wave53: RET_MAP) word;
# every case in which retail or the candidate reached such a fallback runs again with each call
# answered with a word of its own (per callee, call and case; map-checked), on both sides,
# compared like the main pass. Comparisons only, as altfill and hiword.
# Opt-out only: body name -> written reason. Empty.
GRET_EXEMPT = {}
# Cost: about +100% CPU on wave53..57 bodies and +146% on the 544-body sample (section-g.md,
# results/g/cost.json), over the +20% bar, so the pass runs in strict mode only
# (C3_STRICT_LOGS=1, part of verify_tip). Normal mode keeps the counting trackers only.


def gret_enabled():
    return os.environ.get("C3_STRICT_LOGS") == "1"
# Bodies the pass cannot compare soundly: every case that would run is Skip, with this reason in
# receipt["gret"]["skipped"]. body -> written reason (20+ characters). Integrator ruling #1023.
GRET_SKIP = {
    "llm_hci_env_init": (
        "Its handler-table copy lands at the allocator address the pass moves: osi_slot_120's "
        "word is the table, and the 608 bytes copied there differ between the images by "
        "construction (retail's own .rodata table versus the candidate's fixture-placed extern). "
        "WIDEMEM_EXEMPT masks them only at the main pass's allocator addresses "
        "(0x425800..0x425d5f), and is argued for those only, so the pass would compare them."),
}
_gret = gret


def gret_skip(name):
    reason = GRET_SKIP.get(name)
    if reason is None:
        return None
    if name not in TARGETS:
        raise ValueError(f"GRET_SKIP[{name!r}] is not a verify.py target")
    if not (isinstance(reason, str) and len(reason.strip()) >= 20):
        raise ValueError(f"GRET_SKIP[{name!r}] needs a written reason")
    return reason


def gret_exempt(name):
    reason = GRET_EXEMPT.get(name)
    if reason is None:
        return None
    if name not in TARGETS:
        raise ValueError(f"GRET_EXEMPT[{name!r}] is not a verify.py target")
    if not (isinstance(reason, str) and len(reason.strip()) >= 20):
        raise ValueError(f"GRET_EXEMPT[{name!r}] needs a written reason")
    return reason


def hiword_exempt(name):
    reason = HIWORD_EXEMPT.get(name)
    if reason is None:
        return None
    if name not in TARGETS:
        raise ValueError(f"HIWORD_EXEMPT[{name!r}] is not a verify.py target")
    if not (isinstance(reason, str) and len(reason.strip()) >= 20):
        raise ValueError(f"HIWORD_EXEMPT[{name!r}] needs a written reason")
    return reason


def altfill_exempt(name):
    reason = ALTFILL_EXEMPT.get(name)
    if reason is None:
        return None
    if name not in TARGETS:
        raise ValueError(f"ALTFILL_EXEMPT[{name!r}] is not a verify.py target")
    if not (isinstance(reason, str) and len(reason.strip()) >= 20):
        raise ValueError(f"ALTFILL_EXEMPT[{name!r}] needs a written reason")
    return reason


# Machine attributes that family callbacks set during a run and must not carry into the next.
RUN_STATE = ("_w47_bump", "_w48_bump", "_w49_bump", "_w49_alloc_n", "_w50_bump", "_w51_bump",
             "_nwk_frame", "_w48_txinfo", "_w50_ret_hi", "beacon_alloc_len")


class Machine(shared.Machine):
    def __init__(self, image, name, rom_real=None, altfill=False, hiword=False, gret=False, image_loads=False,
                 realize=False, **kwargs):
        self.name = name
        self.altfill = altfill
        self.void = TARGETS[name][1] == "void"
        super().__init__(image, name, **kwargs)
        # Opt-in re-entrant app log hook: addresses of the retail functions a nested API call runs
        # (log_reentry.NESTED; empty and inert for every other body).
        log_reentry.attach(self, image)
        # libmesh domain screen (iv) (image_load.py): on the retail machine only, a data load
        # into the image's code or read-only data through a case-supplied pointer labels the case
        self.image_loads = None
        if image_loads:
            import image_load
            from unicorn import riscv_const
            self.image_loads = image_load.ImageLoads.from_elf(image, window=(shared.CODE, shared.CODE + 0x20000))
            self.image_loads.attach(self.cpu, shared.uc, riscv_const)
        # BT families: only real addresses into this image's window become "RODATA" in the
        # callback trace (image_addrs.py); other values in 0x10000..0x2B000 compare exactly.
        if TARGETS[name][3] in BTDM_SEARCH_FAMILIES:
            self.image_addrs = image_addrs.ImageAddrs(image, 0x10000, 0x2B000)
        # libmesh (wave50/wave51) likewise: its window is [0x10000, 0x20000), and
        # wave51_callbacks._arg_class leaves non-addresses there exact (timer periods such
        # as 100000 ms, malloc sizes, packed quick-IE words 0x10002; libmesh-rodata-01).
        elif TARGETS[name][3] in ("wave50", "wave51"):
            self.image_addrs = image_addrs.ImageAddrs(image, 0x10000, 0x2B000)
        # Opt-in ROM-real pass only (rom_real.py): its pre-hooks go in before the family's.
        self._rom = None
        if rom_real is not None:
            import rom_image
            self._rom = rom_image.Attachment(self, image, rom_real)
        # libbtdm_app opt-in hand fixtures (btdm_app_fixtures/<name>.py): callback-memory
        # snapshots and extra compared memory. None/() for every other body.
        btdm = TARGETS[name][3] in BTDM_SEARCH_FAMILIES
        self._btdm_cbmem = btdm_app_fixtures.callback_hooks(name) if btdm else None
        self._btdm_extra = btdm_app_fixtures.extra_compare(name) if btdm else ()
        self._btdm_mmio = btdm_app_fixtures.mmio_model(name) if btdm else None
        self._btdm_mmio_n = {}
        # Strict logs also cover ESP_LOG, which the blobs route through the OS adapter's
        # _log_write (slot +0x14c); waves that stub that slot record only its name.
        family_stubs = globals().get(f"{TARGETS[name][3]}_callbacks")
        log_write = getattr(family_stubs, "ADDR_MAP", {}).get("osi_slot_332")
        if os.environ.get("C3_STRICT_LOGS") == "1" and log_write is not None:
            self.cpu.hook_add(shared.uc.UC_HOOK_CODE, self.observe_log_write, begin=log_write, end=log_write)
        # Strict logs also compare libmesh's mesh_printf(fmt, ...) (scan_result_print): the
        # wave50/wave51 stubs record only its name.
        printf_stub = getattr(family_stubs, "ADDR_MAP", {}).get("mesh_printf")
        if os.environ.get("C3_STRICT_LOGS") == "1" and printf_stub is not None:
            self.cpu.hook_add(shared.uc.UC_HOOK_CODE, self.observe_printf, begin=printf_stub, end=printf_stub)
        # Strict logs also compare wifi_assert(cond, file, func, line): the wave stubs record
        # only cond and line, so swapped or wrong file/function strings would otherwise pass.
        assert_stub = getattr(family_stubs, "ADDR_MAP", {}).get("wifi_assert")
        if os.environ.get("C3_STRICT_LOGS") == "1" and assert_stub is not None:
            self.cpu.hook_add(shared.uc.UC_HOOK_CODE, self.observe_assert, begin=assert_stub, end=assert_stub)
        if TARGETS[name][3] == "scan_lock":
            for index, callback in enumerate(scan_lock.CALLBACKS):
                address = scan_lock.CALLBACK_BASE + 4 * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.scan_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] in ("phy", "regdomain_cb"):
            for index, callback in enumerate(member_callbacks.CALLBACKS):
                address = member_callbacks.CALLBACK_BASE + member_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.member_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "chm_cb":
            for index, callback in enumerate(chm_callbacks.CALLBACKS):
                address = chm_callbacks.CALLBACK_BASE + chm_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.chm_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave5":
            for index, callback in enumerate(wave5_callbacks.CALLBACKS):
                address = wave5_callbacks.CALLBACK_BASE + wave5_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave5_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave6":
            for index, callback in enumerate(wave6_callbacks.CALLBACKS):
                address = wave6_callbacks.CALLBACK_BASE + wave6_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave6_callback, callback),
                                  begin=address, end=address)
        self.wave7 = TARGETS[name][3] in ("wave7", "wave16", "wave21", "wave22")
        if TARGETS[name][3] == "wave7":
            self.cpu.mem_map(wave7_callbacks.MMIO_BASE, 0x1000,
                             shared.uc.UC_PROT_READ | shared.uc.UC_PROT_WRITE)
            for index, callback in enumerate(wave7_callbacks.CALLBACKS):
                address = wave7_callbacks.CALLBACK_BASE + wave7_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave7_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave8":
            for index, callback in enumerate(wave8_callbacks.CALLBACKS):
                address = wave8_callbacks.CALLBACK_BASE + wave8_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave8_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave9":
            for index, callback in enumerate(wave9_callbacks.CALLBACKS):
                address = wave9_callbacks.CALLBACK_BASE + wave9_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave9_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave10":
            for index, callback in enumerate(wave10_callbacks.CALLBACKS):
                address = wave10_callbacks.CALLBACK_BASE + wave10_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave10_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave11":
            for index, callback in enumerate(wave11_callbacks.CALLBACKS):
                address = wave11_callbacks.CALLBACK_BASE + wave11_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave11_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave13":
            for index, callback in enumerate(wave13_callbacks.CALLBACKS):
                address = wave13_callbacks.CALLBACK_BASE + wave13_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave13_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave14":
            for index, callback in enumerate(wave14_callbacks.CALLBACKS):
                address = wave14_callbacks.CALLBACK_BASE + wave14_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave14_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave15":
            for index, callback in enumerate(wave15_callbacks.CALLBACKS):
                address = wave15_callbacks.CALLBACK_BASE + wave15_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave15_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave16":
            self.cpu.mem_map(wave7_callbacks.MMIO_BASE, 0x1000,
                             shared.uc.UC_PROT_READ | shared.uc.UC_PROT_WRITE)
            for index, callback in enumerate(wave16_callbacks.CALLBACKS):
                address = wave16_callbacks.CALLBACK_BASE + wave16_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave16_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave17":
            for index, callback in enumerate(wave17_callbacks.CALLBACKS):
                address = wave17_callbacks.CALLBACK_BASE + wave17_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave17_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave18":
            for index, callback in enumerate(wave18_callbacks.CALLBACKS):
                address = wave18_callbacks.CALLBACK_BASE + wave18_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave18_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave19":
            for index, callback in enumerate(wave19_callbacks.CALLBACKS):
                address = wave19_callbacks.CALLBACK_BASE + wave19_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave19_callback, callback),
                                  begin=address, end=address)
            if name in wave19_callbacks.HIGH_TARGETS:
                # Opt-in scratch region with a nonzero address top byte (wave19_callbacks.HIGH_BASE).
                self.cpu.mem_map(wave19_callbacks.HIGH_BASE, wave19_callbacks.HIGH_BYTES,
                                 shared.uc.UC_PROT_READ | shared.uc.UC_PROT_WRITE)
        if TARGETS[name][3] == "wave20":
            for index, callback in enumerate(wave20_callbacks.CALLBACKS):
                address = wave20_callbacks.CALLBACK_BASE + wave20_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave20_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave21":
            self.cpu.mem_map(wave7_callbacks.MMIO_BASE, 0x1000,
                             shared.uc.UC_PROT_READ | shared.uc.UC_PROT_WRITE)
            for index, callback in enumerate(wave21_callbacks.CALLBACKS):
                address = wave21_callbacks.CALLBACK_BASE + wave21_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave21_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave22":
            self.cpu.mem_map(wave7_callbacks.MMIO_BASE, 0x1000,
                             shared.uc.UC_PROT_READ | shared.uc.UC_PROT_WRITE)
            for index, callback in enumerate(wave22_callbacks.CALLBACKS):
                address = wave22_callbacks.CALLBACK_BASE + wave22_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave22_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "scan_beacon":
            for index, callback in enumerate(scan_beacon_callbacks.CALLBACKS):
                address = scan_beacon_callbacks.CALLBACK_BASE + scan_beacon_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.scan_beacon_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave23":
            for index, callback in enumerate(wave23_callbacks.CALLBACKS):
                address = wave23_callbacks.CALLBACK_BASE + wave23_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave23_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave24":
            self.cpu.mem_map(wave7_callbacks.MMIO_BASE, 0x1000,
                             shared.uc.UC_PROT_READ | shared.uc.UC_PROT_WRITE)
            for index, callback in enumerate(wave24_callbacks.CALLBACKS):
                address = wave24_callbacks.CALLBACK_BASE + wave24_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave24_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave26":
            self.cpu.mem_map(wave7_callbacks.MMIO_BASE, 0x1000,
                             shared.uc.UC_PROT_READ | shared.uc.UC_PROT_WRITE)
            for index, callback in enumerate(wave26_callbacks.CALLBACKS):
                address = wave26_callbacks.CALLBACK_BASE + wave26_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave26_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave27":
            self.cpu.mem_map(wave7_callbacks.MMIO_BASE, 0x1000,
                             shared.uc.UC_PROT_READ | shared.uc.UC_PROT_WRITE)
            for index, callback in enumerate(wave27_callbacks.CALLBACKS):
                address = wave27_callbacks.CALLBACK_BASE + wave27_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave27_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave28":
            self.cpu.mem_map(wave7_callbacks.MMIO_BASE, 0x1000,
                             shared.uc.UC_PROT_READ | shared.uc.UC_PROT_WRITE)
            self.cpu.mem_write(wave7_callbacks.MMIO_BASE, (0x3000000).to_bytes(4, "little"))
            for index, callback in enumerate(wave28_callbacks.CALLBACKS):
                address = wave28_callbacks.CALLBACK_BASE + wave28_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave28_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave29":
            self.cpu.mem_map(wave7_callbacks.MMIO_BASE, 0x1000,
                             shared.uc.UC_PROT_READ | shared.uc.UC_PROT_WRITE)
            self.cpu.mem_map(0x60033000, 0x1000,
                             shared.uc.UC_PROT_READ | shared.uc.UC_PROT_WRITE)
            self.cpu.mem_write(wave7_callbacks.MMIO_BASE, (0x3000000).to_bytes(4, "little"))
            self.cpu.mem_write(0x60033ca0, (0x12345678).to_bytes(4, "little"))
            for index, callback in enumerate(wave29_callbacks.CALLBACKS):
                address = wave29_callbacks.CALLBACK_BASE + wave29_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave29_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave30":
            self.cpu.mem_map(wave7_callbacks.MMIO_BASE, 0x1000,
                             shared.uc.UC_PROT_READ | shared.uc.UC_PROT_WRITE)
            self.cpu.mem_map(0x60033000, 0x1000,
                             shared.uc.UC_PROT_READ | shared.uc.UC_PROT_WRITE)
            self.cpu.mem_write(wave7_callbacks.MMIO_BASE, (0x3000000).to_bytes(4, "little"))
            self.cpu.mem_write(0x60033084, (0x12345678).to_bytes(4, "little"))
            for index, callback in enumerate(wave30_callbacks.CALLBACKS):
                address = wave30_callbacks.CALLBACK_BASE + wave30_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave30_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave31":
            self.cpu.mem_map(0x60033000, 0x3000,
                             shared.uc.UC_PROT_READ | shared.uc.UC_PROT_WRITE)
            self.cpu.mem_map(0x6001c000, 0x2000,
                             shared.uc.UC_PROT_READ | shared.uc.UC_PROT_WRITE)
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_WRITE, self.wave31_mmio_write,
                              begin=0x60033000, end=0x60035fff)
            for index, callback in enumerate(wave31_callbacks.CALLBACKS):
                address = wave31_callbacks.CALLBACK_BASE + wave31_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave31_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave39":
            self.cpu.mem_map(0x60033000, 0x3000,
                             shared.uc.UC_PROT_READ | shared.uc.UC_PROT_WRITE)
            self.cpu.mem_map(0x6001c000, 0x2000,
                             shared.uc.UC_PROT_READ | shared.uc.UC_PROT_WRITE)
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_WRITE, self.wave31_mmio_write,
                              begin=0x60033000, end=0x60035fff)
            for index, callback in enumerate(wave39_callbacks.CALLBACKS):
                address = wave39_callbacks.CALLBACK_BASE + wave39_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave39_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave40":
            self.cpu.mem_map(0x60032000, 0x4000,
                             shared.uc.UC_PROT_READ | shared.uc.UC_PROT_WRITE)
            self.cpu.mem_map(0x6001c000, 0x2000,
                             shared.uc.UC_PROT_READ | shared.uc.UC_PROT_WRITE)
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_WRITE, self.wave31_mmio_write,
                              begin=0x60032000, end=0x60035fff)
            for index, callback in enumerate(wave40_callbacks.CALLBACKS):
                address = wave40_callbacks.CALLBACK_BASE + wave40_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave40_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave41":
            self.cpu.mem_map(0x60035000, 0x1000,
                             shared.uc.UC_PROT_READ | shared.uc.UC_PROT_WRITE)
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_WRITE, self.wave31_mmio_write,
                              begin=0x60035000, end=0x60035fff)
            for index, callback in enumerate(wave41_callbacks.CALLBACKS):
                address = wave41_callbacks.CALLBACK_BASE + wave41_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave41_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave42":
            self.cpu.mem_map(0x60033000, 0x3000,
                             shared.uc.UC_PROT_READ | shared.uc.UC_PROT_WRITE)
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_WRITE, self.wave31_mmio_write,
                              begin=0x60033000, end=0x60035fff)
            for index, callback in enumerate(wave42_callbacks.CALLBACKS):
                address = wave42_callbacks.CALLBACK_BASE + wave42_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave42_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] in ("wave43", "wave44"):
            is_w44 = TARGETS[name][3] == "wave44"
            mmio_base = 0x60000000 if is_w44 else 0x60006000
            mmio_size = 0x41000 if is_w44 else 0x3B000
            self.cpu.mem_map(mmio_base, mmio_size,
                             shared.uc.UC_PROT_READ | shared.uc.UC_PROT_WRITE)
            self.cpu.mem_map(0x600C0000, 0x1000,
                             shared.uc.UC_PROT_READ | shared.uc.UC_PROT_WRITE)
            self.cpu.mem_map(0x3FC00000, 0x101000,
                             shared.uc.UC_PROT_READ | shared.uc.UC_PROT_WRITE)
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_WRITE, self.wave31_mmio_write,
                              begin=mmio_base, end=mmio_base + mmio_size - 1)
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_WRITE, self.wave31_mmio_write,
                              begin=0x600C0000, end=0x600C0fff)
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_WRITE, self.wave31_mmio_write,
                              begin=0x3FC00000, end=0x3FD00fff)
            def _w43_mmio_read(uc, access, address, size, value, user_data):
                if address == 0x6000e050:
                    cur = int.from_bytes(uc.mem_read(0x6000e050, 4), "little")
                    st = ((cur >> 24) & 7)
                    nxt = (cur & ~0x07000000) | (((st + 1) & 7) << 24)
                    uc.mem_write(0x6000e050, nxt.to_bytes(4, "little"))
                elif address == 0x6000e04c:
                    cur = int.from_bytes(uc.mem_read(0x6000e04c, 4), "little")
                    uc.mem_write(0x6000e04c, (cur ^ 0x01000000).to_bytes(4, "little"))
                elif address == 0x6001c08c and self.name == "ram_iq_est_enable":
                    cur = int.from_bytes(uc.mem_read(0x6001c08c, 4), "little")
                    cnt = (cur >> 12) & 0x7f
                    nxt = (cur & ~(0x7f << 12)) | ((max(0, cnt - 16)) << 12)
                    uc.mem_write(0x6001c08c, nxt.to_bytes(4, "little"))
                elif address == 0x60006174 and self.name == "ram_iq_est_enable":
                    cur = int.from_bytes(uc.mem_read(0x60006174, 4), "little")
                    uc.mem_write(0x60006174, (cur ^ 0x00010000).to_bytes(4, "little"))
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_READ, _w43_mmio_read,
                              begin=0x6000e04c, end=0x6000e053)
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_READ, _w43_mmio_read,
                              begin=0x6001c08c, end=0x6001c08f)
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_READ, _w43_mmio_read,
                              begin=0x60006174, end=0x60006177)
            if is_w44 and self.name in ("rom1_chip_i2c_writeReg", "set_chan_freq_sw_start", "ram_check_noise_floor", "wait_freq_set_busy"):
                def _w44_poll_read(uc, access, address, size, value, user_data):
                    if size != 4 or (address & 3): return
                    cur = int.from_bytes(uc.mem_read(address, 4), "little")
                    if self.name == "rom1_chip_i2c_writeReg":
                        nxt = cur ^ 0x02000000
                    elif self.name == "set_chan_freq_sw_start":
                        nxt = cur ^ 0x80000000
                    else:
                        nxt = (cur + 0x10000) & 0xffffffff
                    uc.mem_write(address, nxt.to_bytes(4, "little"))
                self.cpu.hook_add(shared.uc.UC_HOOK_MEM_READ, _w44_poll_read,
                                  begin=mmio_base, end=mmio_base + mmio_size - 1)
            if phy_hook_cases.mmio_target(name):
                # Opt-in per-read register sequences (phy_hooks.py): a no-op unless
                # the case wrote phy_hooks.HOOK_MAGIC. Installed last, so it wins.
                def _phy_hook_read(uc, access, address, size, value, user_data):
                    phy_hooks.mmio_read(uc, shared.ARENA, address, size)
                self.cpu.hook_add(shared.uc.UC_HOOK_MEM_READ, _phy_hook_read,
                                  begin=mmio_base, end=mmio_base + mmio_size - 1)
                self.cpu.hook_add(shared.uc.UC_HOOK_MEM_READ, _phy_hook_read,
                                  begin=0x600C0000, end=0x600C0fff)
            cb_mod = wave44_callbacks if is_w44 else wave43_callbacks
            cb_fn = self.wave44_callback if is_w44 else self.wave43_callback
            for index, callback in enumerate(cb_mod.CALLBACKS):
                address = cb_mod.CALLBACK_BASE + cb_mod.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(cb_fn, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave45":
            self.cpu.mem_map(0x60000000, 0x41000,
                             shared.uc.UC_PROT_READ | shared.uc.UC_PROT_WRITE)
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_WRITE, self.wave31_mmio_write,
                              begin=0x60000000, end=0x60040fff)
            for index, callback in enumerate(wave45_callbacks.CALLBACKS):
                address = wave45_callbacks.CALLBACK_BASE + wave45_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave45_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave46":
            self.cpu.mem_map(0x60000000, 0x41000,
                             shared.uc.UC_PROT_READ | shared.uc.UC_PROT_WRITE)
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_WRITE, self.wave31_mmio_write,
                              begin=0x60000000, end=0x60040fff)
            if name == "bt_get_channel_pwr_set":
                poll_cnt = self._w46_poll_cnt = {}  # cleared by run(): reads per case, not per machine
                def _w46_poll_read(cpu, access, addr, size, value, user_data):
                    if addr == 0x6000e0c4:
                        c = poll_cnt.get(addr, 0) + 1
                        poll_cnt[addr] = c
                        if c >= 6:
                            cur = int.from_bytes(cpu.mem_read(addr, 4), "little")
                            cpu.mem_write(addr, (cur | 0x80000000).to_bytes(4, "little"))
                self.cpu.hook_add(shared.uc.UC_HOOK_MEM_READ, _w46_poll_read,
                                  begin=0x6000e0c4, end=0x6000e0c7)
            for index, callback in enumerate(wave46_callbacks.CALLBACKS):
                address = wave46_callbacks.CALLBACK_BASE + wave46_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave46_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave47":
            for index, callback in enumerate(wave47_callbacks.CALLBACKS):
                address = wave47_callbacks.CALLBACK_BASE + wave47_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave47_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave48":
            for index, callback in enumerate(wave48_callbacks.CALLBACKS):
                address = wave48_callbacks.CALLBACK_BASE + wave48_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave48_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave49":
            for index, callback in enumerate(wave49_callbacks.CALLBACKS):
                address = wave49_callbacks.CALLBACK_BASE + wave49_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave49_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave50":
            for index, callback in enumerate(wave50_callbacks.CALLBACKS):
                address = wave50_callbacks.CALLBACK_BASE + wave50_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave50_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave51":
            for index, callback in enumerate(wave51_callbacks.CALLBACKS):
                address = wave51_callbacks.CALLBACK_BASE + wave51_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave51_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave52":
            self.cpu.mem_map(0x2000, 0x1000)
            self.cpu.mem_map(0x410000, 0x40000)
            self.cpu.mem_map(0x3fcb0000, 0x40000)
            self.cpu.mem_map(0x60000000, 0x41000)
            self.cpu.mem_map(0x600C0000, 0x4000)
            self._w52_mmio_rd = {}
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_WRITE, self.wave31_mmio_write, begin=0x60000000, end=0x60040fff)
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_WRITE, self.wave31_mmio_write, begin=0x600C0000, end=0x600C3fff)
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_READ, self.wave52_mmio_read, begin=0x60000000, end=0x60040fff)
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_READ, self.wave52_mmio_read, begin=0x600C0000, end=0x600C3fff)
            self._w52_hooked = phy_hook_cases.mmio_target(name)
            if self._w52_hooked:
                # Opt-in per-read register sequences and timers (phy_hooks.py MMIO/TICK/BITS):
                # a no-op unless the case wrote phy_hooks.HOOK_MAGIC.  Installed after
                # wave52_mmio_read, so its value wins for registers with an entry.
                def _w52_hook_read(uc, access, address, size, value, user_data):
                    phy_hooks.mmio_read(uc, shared.ARENA, address, size)
                self.cpu.hook_add(shared.uc.UC_HOOK_MEM_READ, _w52_hook_read, begin=0x60000000, end=0x60040fff)
                self.cpu.hook_add(shared.uc.UC_HOOK_MEM_READ, _w52_hook_read, begin=0x600C0000, end=0x600C3fff)
            # Opt-in per body (phy_hook_cases module DUMP = byte count): the 0x3fcb0000
            # sample/DAC buffer is appended to the observation (dactrig writes it).
            self._w52_dump = phy_hook_cases.dump_bytes(name)
            for index, callback in enumerate(wave52_callbacks.CALLBACKS):
                address = wave52_callbacks.CALLBACK_BASE + wave52_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave52_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave53":
            self.cpu.mem_map(0x410000, 0x40000)
            self.cpu.mem_map(0x3fcb0000, 0x50000)
            self.cpu.mem_map(0x3ffb0000, 0x10000)
            self.cpu.mem_map(0x60000000, 0x41000)
            self.cpu.mem_map(0x600C0000, 0x4000)
            self._w52_mmio_rd = {}
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_WRITE, self.wave31_mmio_write, begin=0x60000000, end=0x60040fff)
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_WRITE, self.wave31_mmio_write, begin=0x600C0000, end=0x600C3fff)
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_READ, self.wave52_mmio_read, begin=0x60000000, end=0x60040fff)
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_READ, self.wave52_mmio_read, begin=0x600C0000, end=0x600C3fff)
            for index, callback in enumerate(wave53_callbacks.CALLBACKS):
                address = wave53_callbacks.CALLBACK_BASE + wave53_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave53_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "wave54":
            self.cpu.mem_map(0x410000, 0x40000)
            self.cpu.mem_map(0x3fcb0000, 0x50000)
            self.cpu.mem_map(0x60000000, 0x41000)
            self._w52_mmio_rd = {}
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_WRITE, self.wave31_mmio_write, begin=0x60000000, end=0x60040fff)
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_READ, self.wave52_mmio_read, begin=0x60000000, end=0x60040fff)
            cb_end = wave54_callbacks.CALLBACK_BASE + wave54_callbacks.STUB_STRIDE * len(wave54_callbacks.CALLBACKS) - 1
            self.cpu.hook_add(shared.uc.UC_HOOK_CODE, self.wave54_callback_range,
                              begin=wave54_callbacks.CALLBACK_BASE, end=cb_end)
        if TARGETS[name][3] == "wave58":
            self.cpu.mem_map(0x410000, 0x40000)
            cb_end = wave58_callbacks.CALLBACK_BASE + wave58_callbacks.STUB_STRIDE * len(wave58_callbacks.CALLBACKS) - 1
            self.cpu.hook_add(shared.uc.UC_HOOK_CODE, self.wave58_callback_range,
                              begin=wave58_callbacks.CALLBACK_BASE, end=cb_end)
        if TARGETS[name][3] == "wave57":
            self.cpu.mem_map(0x410000, 0x40000)
            self.cpu.mem_map(0x3fca0000, 0x60000)
            self.cpu.mem_map(0x3f600000, 0x4000)
            self.cpu.mem_map(0x60000000, 0x44000)
            self.cpu.mem_map(0x600c0000, 0x4000)
            if name == "r_dump_data":
                self.cpu.mem_map(0x1000d000, 0x1000)
            self._w52_mmio_rd = {}
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_WRITE, self.wave31_mmio_write, begin=0x60000000, end=0x60040fff)
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_READ, self.wave52_mmio_read, begin=0x60000000, end=0x60040fff)
            cb_end = wave57_callbacks.CALLBACK_BASE + wave57_callbacks.STUB_STRIDE * len(wave57_callbacks.CALLBACKS) - 1
            self.cpu.hook_add(shared.uc.UC_HOOK_CODE, self.wave57_callback_range,
                              begin=wave57_callbacks.CALLBACK_BASE, end=cb_end)
        if TARGETS[name][3] == "wave56":
            self.cpu.mem_map(0x410000, 0x40000)
            self.cpu.mem_map(0x3fca0000, 0x60000)
            self.cpu.mem_map(0x60000000, 0x44000)
            self._w52_mmio_rd = {}
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_WRITE, self.wave31_mmio_write, begin=0x60000000, end=0x60040fff)
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_READ, self.wave52_mmio_read, begin=0x60000000, end=0x60040fff)
            cb_end = wave56_callbacks.CALLBACK_BASE + wave56_callbacks.STUB_STRIDE * len(wave56_callbacks.CALLBACKS) - 1
            self.cpu.hook_add(shared.uc.UC_HOOK_CODE, self.wave56_callback_range,
                              begin=wave56_callbacks.CALLBACK_BASE, end=cb_end)
        if TARGETS[name][3] == "wave55":
            self.cpu.mem_map(0x410000, 0x40000)
            self.cpu.mem_map(0x3fcb0000, 0x50000)
            self.cpu.mem_map(0x60000000, 0x44000)
            self._w52_mmio_rd = {}
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_WRITE, self.wave31_mmio_write, begin=0x60000000, end=0x60040fff)
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_READ, self.wave52_mmio_read, begin=0x60000000, end=0x60040fff)
            cb_end = wave55_callbacks.CALLBACK_BASE + wave55_callbacks.STUB_STRIDE * len(wave55_callbacks.CALLBACKS) - 1
            self.cpu.hook_add(shared.uc.UC_HOOK_CODE, self.wave55_callback_range,
                              begin=wave55_callbacks.CALLBACK_BASE, end=cb_end)
        if TARGETS[name][3] == "wave25":
            self.cpu.mem_map(wave7_callbacks.MMIO_BASE, 0x1000,
                             shared.uc.UC_PROT_READ | shared.uc.UC_PROT_WRITE)
            for index, callback in enumerate(wave25_callbacks.CALLBACKS):
                address = wave25_callbacks.CALLBACK_BASE + wave25_callbacks.STUB_STRIDE * index
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self.wave25_callback, callback),
                                  begin=address, end=address)
        if TARGETS[name][3] == "country" and name != COUNTRY:
            with image.open("rb") as elf:
                symbols = shared.ELFFile(elf).get_section_by_name(".symtab")
                found = symbols.get_symbol_by_name(COUNTRY)
            # A candidate that no longer references COUNTRY links without it: install no hook,
            # so it records no band calls and is graded against retail's trace.  The retail
            # image always links it; its absence there is a setup error.
            if found:
                address = found[0]["st_value"]
                self.cpu.hook_add(shared.uc.UC_HOOK_CODE, self.observe_band, begin=address, end=address)
            elif Path(image).name == "retail.elf":
                raise RuntimeError(f"{image}: retail image has no {COUNTRY} symbol")
        if self._rom:
            self._rom.finish()
        self.read_seq, self._read_seq_n = None, {}
        if name in INSTRUCTION_BOUNDS:
            self.instruction_bound = INSTRUCTION_BOUNDS[name]
        self.hang_at = None
        if name in HANG_TARGETS:
            self.cpu.hook_add(shared.uc.UC_HOOK_CODE, self.hang_check, begin=1, end=0)
        self.fault_at = None
        if name in FAULT_TARGETS:
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_READ_UNMAPPED | shared.uc.UC_HOOK_MEM_WRITE_UNMAPPED
                              | shared.uc.UC_HOOK_MEM_READ_PROT | shared.uc.UC_HOOK_MEM_WRITE_PROT,
                              self.fault_check)
        if name in READ_SEQ_TARGETS:
            # After every family read model, before record_mmio_load: the sequence wins.
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_READ, self.read_seq_read, begin=1, end=0)
        # Registered last so the recorded value is the one the family's read models produced.
        self.mmio_loads = []
        self._mmio_exempt = mmio_load_exempt_ranges(name)
        self.cpu.hook_add(shared.uc.UC_HOOK_MEM_READ, self.record_mmio_load,
                          begin=MMIO_LOAD_LO, end=MMIO_LOAD_HI)
        # Store/call order (callmem): hash the arena at every recorded callee call.
        self.callmem = []
        self._callmem_on = callmem_exempt_reason(name) is None
        # Contents behind a stack-pointer argument (spmem.py): bytes the body wrote there.
        self.spmem = (spmem.Tracker(self.cpu, shared.uc, shared.rv, record_registers_of(TARGETS[name][3], name))
                      if spmem.exempt_reason(name) is None else None)
        # Every store into the peripheral window, with the count of recorded calls before it (mmiow.py).
        self.mmiow = mmiow.Tracker(self.cpu, shared.uc) if mmiow.exempt_reason(name) is None else None
        # The registers each callee provably reads, at every recorded call (calleeargs.py).
        self.calleeargs = None
        if calleeargs.exempt_reason(name) is None:
            family = TARGETS[name][3]
            if family in calleeargs.DROPPED_ONLY_FAMILIES:
                # Observers with their own live tables: only the registers their records drop.
                self.calleeargs = calleeargs.Tracker(self.cpu, shared.rv, image_of(image),
                                                     calleeargs.linked_table(calleeargs_dropped_table(family), family, name),
                                                     record_registers_of(family, name), RECORD_UNALIGNED)
            else:
                self.calleeargs = calleeargs.Tracker(self.cpu, shared.rv, image_of(image),
                                                     calleeargs.linked_table(calleeargs_table(), family, name))
        # Which image object a "RODATA" argument names, and what it holds (imgref.py).
        self.imgref = None
        if imgref.exempt_reason(name) is None:
            self.imgref = imgref.Tracker(self.cpu, shared.rv, image_of(image), imgref_live(TARGETS[name][3]),
                                         record_registers_of(TARGETS[name][3], name))
        if (self._callmem_on or self.spmem is not None or self.mmiow is not None or self.calleeargs is not None
                or self.imgref is not None):
            self.band_calls = CallTrace(self, self.band_calls)
        # Stores outside the compared memory (widemem): checked here so a bad table entry fails
        # at construction; the parts themselves depend on each case's stack arguments.
        self.widemem = []
        self._widemem_exempt = widemem_exempt_ranges(name)
        widemem_check_window(name, self._widemem_exempt, widemem_parts(self.cpu.mem_regions(), 0))
        # High-word pass (hiword.py): the 64-bit-result stubs linked into this image, hooked
        # last. Main-pass machines only count calls to them; hiword=True machines vary a1.
        self.hiword = None
        self.hiword_real = []
        if TARGETS[name][3] not in _hiword.SKIP_FAMILIES:
            found, self.hiword_real = _hiword.stubs(image)
            if found:
                self.hiword = _hiword.Tracker(self.cpu, shared.uc, shared.rv, found, active=hiword)
        # Distinct-return pass (gret.py): the family fallback sites ask this tracker for their
        # word. Main-pass machines only count those calls; gret=True machines vary the word.
        self.gret = (_gret.Tracker(self.cpu, active=gret, write_prot=shared.uc.UC_PROT_WRITE)
                     if TARGETS[name][3] in _gret.FAMILIES else None)
        # Path-sensitive labels (label_realize.py; review 45 R1), on the retail machine only. Installed
        # last, so a stub's hook here sees the a0 the family hook delivered.
        self._conds = None
        if realize and TARGETS[name][3] in ("wave43", "wave44"):
            self._install_phy_realize(name)
        elif realize:
            self._install_realize(name, image)

    def _install_realize(self, name, image):
        import label_realize
        # libmesh (wave50/51), or a libbtdm_app family with BT screen (i) conditions (bt-audit)
        module = (wave50_callbacks if TARGETS[name][3] == "wave50" else wave51_callbacks) \
            if TARGETS[name][3] in IMAGE_LOAD_FAMILIES else importlib.import_module(f"{TARGETS[name][3]}_callbacks")
        for cb, address in module.ADDR_MAP.items():
            self.cpu.hook_add(shared.uc.UC_HOOK_CODE, partial(self._cond_stub, cb), begin=address, end=address)
        self.cpu.hook_add(shared.uc.UC_HOOK_MEM_READ, self._cond_read, begin=shared.ARENA,
                          end=shared.ARENA + shared.ARENA_BYTES - 1)
        if TARGETS[name][3] in BTDM_SEARCH_FAMILIES:
            # BT screen (iii) (bt-screen2): ROM-bound objects also live in the big-BSS block at arena + 0x10000
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_READ, self._cond_read, begin=shared.ARENA + 0x10000,
                              end=shared.ARENA + 0x20000 - 1)
            if btdm_ptr_rows(name):
                # BT pointer-field screen (bt-ptrscreen): loads and stores over the arena and the stack, as libphy's
                for lo, hi in ((shared.ARENA, shared.ARENA + shared.ARENA_BYTES), (shared.STACK, shared.STACK + 0x4000)):
                    self.cpu.hook_add(shared.uc.UC_HOOK_MEM_READ, self._cond_read_abs, begin=lo, end=hi - 1)
                    self.cpu.hook_add(shared.uc.UC_HOOK_MEM_WRITE, self._cond_write_abs, begin=lo, end=hi - 1)
        begin, end = label_realize.step_range(self.entry, self.size)
        self.cpu.hook_add(shared.uc.UC_HOOK_CODE, self._cond_step, begin=begin, end=end)
        self._log_targets = {module.ADDR_MAP[c] for c in label_realize.LOG_CALLEES if c in module.ADDR_MAP}
        # review 47 R-B: the registers each callee reads (mesh_live_args.json) and the body's returned ones.
        # Review 49: a register the fixture records for a callee is graded, so it is a use too (2); a callee
        # in the image itself (memset, strnlen, ...) is found through the image's function symbols (5)
        live = json.loads((HERE / "mesh_live_args_conservative.json").read_text())   # what a callee may read
        recorded = getattr(module, "recorded_args", None)
        from elftools.elf.elffile import ELFFile
        with open(image, "rb") as stream:
            table = ELFFile(stream).get_section_by_name(".symtab")
            symbols = [(s["st_value"], s.name) for s in (table.iter_symbols() if table else ())
                       if s["st_info"]["type"] == "STT_FUNC"]
        self._arity = label_realize.arity_map(module.ADDR_MAP, live,
                                              (lambda cb: recorded(self, cb)) if recorded else None, symbols)
        self._callee_names = {**{a: n for a, n in symbols}, **{address: cb for cb, address in module.ADDR_MAP.items()}}
        self._arity.update({module.ADDR_MAP[cb]: label_realize.ARG_REGS for cb in label_realize.VARIADIC_CALLEES
                            if cb in module.ADDR_MAP})
        # Review 49 (4): every libmesh body's return is compared (catalog types), so a0 at `ret` stays a use;
        # mesh_ret_unused.json only shapes the argument live sets (mesh_live_args.py)
        self._returns = label_realize.returns_of(TARGETS[name][1])
        # 64-bit results: the callees whose a1 some retail caller reads (mesh_wide_results.json), and the OS
        # adapter's esp_timer_get_time slot (review 49 (3))
        wide = set(json.loads((HERE / "mesh_wide_results.json").read_text())) | set(label_realize.WIDE_STUBS)
        self._wide = tuple(sorted(cb for cb in module.ADDR_MAP if cb in wide))
        self._lr = label_realize
        self._session = None

    def _install_phy_realize(self, name):
        """libphy pointer-field conditions (label_realize "ptrfield"; phy_ptr_fields.json): loads and stores
        over the arena and the stack, and the body's instructions for use tracking. Every callee counts as
        reading a0..a7 (no live-argument table for libphy callees: conservative, a use is never missed)."""
        import label_realize
        for lo, hi in ((shared.ARENA, shared.ARENA + shared.ARENA_BYTES), (shared.STACK, shared.STACK + 0x4000)):
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_READ, self._cond_read_abs, begin=lo, end=hi - 1)
            self.cpu.hook_add(shared.uc.UC_HOOK_MEM_WRITE, self._cond_write_abs, begin=lo, end=hi - 1)
        first, last = label_realize.step_range(self.entry, self.size)
        self.cpu.hook_add(shared.uc.UC_HOOK_CODE, self._cond_step, begin=first, end=last)
        self._log_targets, self._arity, self._wide = set(), None, ()
        self._callee_names = {}
        self._returns = label_realize.returns_of(TARGETS[name][1])
        self._lr = label_realize
        self._session = None

    def _cond_read_abs(self, cpu, access, address, size, value, user_data):
        if self._session is not None:
            pc = cpu.reg_read(shared.rv.UC_RISCV_REG_PC)  # the loading instruction
            self._session.on_read_abs(address, size, lambda a: cpu.mem_read(a, 1)[0], pc, bytes(cpu.mem_read(pc, 4)))

    def _cond_write_abs(self, cpu, access, address, size, value, user_data):
        if self._session is not None:
            self._session.on_write_abs(address, size)

    def conditions_begin(self, memory):
        """Start a case: its attached conditions (domain_label.conditions_of) become the ones to realize."""
        if not hasattr(self, "_lr"):
            return
        conds = domain_label.conditions_of(memory)
        self._conds = conds
        self._session = (self._lr.Session(conds, (shared.STACK, shared.STACK + 0x4000), self._log_targets,
                                          (self.entry, self.entry + self.size), self._arity, self._returns,
                                          self._wide) if conds else None)

    def conditions_end(self):
        """(the realized labels' reasons in condition order, the unrealized conditions' descriptions, the
        realization's counts: label_realize.Session.stats, with the unknown callees named)."""
        session, self._session, self._conds = getattr(self, "_session", None), None, None
        if session is None:
            return [], [], None
        reasons, unrealized = session.finish()
        stats = session.stats()
        stats["unknown_callee_names"] = sorted({self._callee_names.get(a, f"{a:#x}")
                                                for a in session.realizer.unknown_targets})
        return reasons, unrealized, stats

    # The hooks below only read the machine and report to the Session (label_realize.py), which decides.
    def _cond_stub(self, cb, cpu, address, size, user_data):
        if self._session is not None:
            self._session.on_stub(cb, cpu.reg_read(shared.rv.UC_RISCV_REG_A0), cpu.reg_read(shared.rv.UC_RISCV_REG_RA))

    def _cond_read(self, cpu, access, address, size, value, user_data):
        if self._session is not None:
            pc = cpu.reg_read(shared.rv.UC_RISCV_REG_PC)
            self._session.on_read(address - shared.ARENA, size,
                                  lambda at, w: int.from_bytes(bytes(cpu.mem_read(shared.ARENA + at, w)), "little"),
                                  pc, bytes(cpu.mem_read(pc, 4)))

    def _cond_step(self, cpu, address, size, user_data):
        if self._session is not None:
            self._session.step(address, bytes(cpu.mem_read(address, 4)),
                               lambda n: cpu.reg_read(shared.rv.UC_RISCV_REG_X0 + n))

    def record_mmio_load(self, cpu, access, address, size, value, user_data):
        if any(lo <= address <= hi for lo, hi in self._mmio_exempt):
            return
        # The call ordinal (recorded calls before the load, counted as mmiow counts them) makes a
        # load moved across a callee call differ, e.g. a read after an interrupt-restore call
        # instead of before it (verifier-audit-02 R5, r_rwip_time_get); the load order alone
        # cannot show that.
        ordinal = self.mmiow.calls if getattr(self, "mmiow", None) is not None else -1
        self.mmio_loads.append((ordinal, address, size, int.from_bytes(cpu.mem_read(address, size), "little")))

    def observe_printf(self, cpu, address, size, _):
        """Record mesh_printf(fmt, ...) with the values its conversions consume."""
        regs = [cpu.reg_read(shared.rv.UC_RISCV_REG_A0 + i) for i in range(8)]
        fmt, values = self.decode_log(cpu, regs, 0)
        self.band_calls.append(("mesh_printf", 0, "", 0, fmt, tuple(values)))
        self.log_sites.append(cpu.reg_read(shared.rv.UC_RISCV_REG_RA))

    def observe_assert(self, cpu, address, size, _):
        """Record wifi_assert(cond, file, func, line) with its decoded string arguments."""
        regs = [cpu.reg_read(shared.rv.UC_RISCV_REG_A0 + i) for i in range(4)]
        values = (regs[0], self.c_string(regs[1]), self.c_string(regs[2]), regs[3])
        self.band_calls.append(("wifi_assert", regs[0], values[1], values[2],
                                "wifi_assert(%d, %s, %s, %u)", values))
        self.log_sites.append(cpu.reg_read(shared.rv.UC_RISCV_REG_RA))

    def scan_callback(self, callback, cpu, address, size, user_data):
        scan_lock.observe(self, callback, shared.ARENA, shared.ARENA_BYTES, cpu, shared.rv.UC_RISCV_REG_A0)

    def member_callback(self, callback, cpu, address, size, user_data):
        member_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def chm_callback(self, callback, cpu, address, size, user_data):
        chm_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave5_callback(self, callback, cpu, address, size, user_data):
        wave5_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave6_callback(self, callback, cpu, address, size, user_data):
        wave6_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave7_callback(self, callback, cpu, address, size, user_data):
        wave7_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave8_callback(self, callback, cpu, address, size, user_data):
        wave8_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave9_callback(self, callback, cpu, address, size, user_data):
        wave9_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave10_callback(self, callback, cpu, address, size, user_data):
        wave10_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave11_callback(self, callback, cpu, address, size, user_data):
        wave11_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave13_callback(self, callback, cpu, address, size, user_data):
        wave13_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave14_callback(self, callback, cpu, address, size, user_data):
        wave14_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave15_callback(self, callback, cpu, address, size, user_data):
        wave15_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave16_callback(self, callback, cpu, address, size, user_data):
        wave16_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave17_callback(self, callback, cpu, address, size, user_data):
        wave17_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave18_callback(self, callback, cpu, address, size, user_data):
        wave18_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave19_callback(self, callback, cpu, address, size, user_data):
        wave19_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave20_callback(self, callback, cpu, address, size, user_data):
        wave20_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave21_callback(self, callback, cpu, address, size, user_data):
        wave21_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave22_callback(self, callback, cpu, address, size, user_data):
        wave22_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def scan_beacon_callback(self, callback, cpu, address, size, user_data):
        scan_beacon_callbacks.observe(self, callback, cpu)

    def wave23_callback(self, callback, cpu, address, size, user_data):
        wave23_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave24_callback(self, callback, cpu, address, size, user_data):
        wave24_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave25_callback(self, callback, cpu, address, size, user_data):
        wave25_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave26_callback(self, callback, cpu, address, size, user_data):
        wave26_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave27_callback(self, callback, cpu, address, size, user_data):
        wave27_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave28_callback(self, callback, cpu, address, size, user_data):
        wave28_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave29_callback(self, callback, cpu, address, size, user_data):
        wave29_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave30_callback(self, callback, cpu, address, size, user_data):
        wave30_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave31_callback(self, callback, cpu, address, size, user_data):
        wave31_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave39_callback(self, callback, cpu, address, size, user_data):
        wave39_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave40_callback(self, callback, cpu, address, size, user_data):
        wave40_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave41_callback(self, callback, cpu, address, size, user_data):
        wave41_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave42_callback(self, callback, cpu, address, size, user_data):
        wave42_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave43_callback(self, callback, cpu, address, size, user_data):
        wave43_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave44_callback(self, callback, cpu, address, size, user_data):
        wave44_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave45_callback(self, callback, cpu, address, size, user_data):
        wave45_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave46_callback(self, callback, cpu, address, size, user_data):
        wave46_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave47_callback(self, callback, cpu, address, size, user_data):
        wave47_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave48_callback(self, callback, cpu, address, size, user_data):
        wave48_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave49_callback(self, callback, cpu, address, size, user_data):
        wave49_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave50_callback(self, callback, cpu, address, size, user_data):
        wave50_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave51_callback(self, callback, cpu, address, size, user_data):
        wave51_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave52_callback(self, callback, cpu, address, size, user_data):
        wave52_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)

    def wave53_callback(self, callback, cpu, address, size, user_data):
        pre = btdm_app_fixtures.before_call(self, callback, cpu, shared.rv) if self._btdm_cbmem else None
        wave53_callbacks.observe(self, callback, shared.ARENA, cpu, shared.rv)
        if pre is not None:
            btdm_app_fixtures.after_call(self, callback, cpu, shared.rv, pre)

    def wave54_callback_range(self, cpu, address, size, user_data):
        cb = wave54_callbacks.BY_ADDR.get(address)
        if cb is not None:
            pre = btdm_app_fixtures.before_call(self, cb, cpu, shared.rv) if self._btdm_cbmem else None
            wave54_callbacks.observe(self, cb, shared.ARENA, cpu, shared.rv)
            if pre is not None:
                btdm_app_fixtures.after_call(self, cb, cpu, shared.rv, pre)

    def wave58_callback_range(self, cpu, address, size, user_data):
        cb = wave58_callbacks.BY_ADDR.get(address)
        if cb is not None:
            wave58_callbacks.observe(self, cb, shared.ARENA, cpu, shared.rv)

    def wave57_callback_range(self, cpu, address, size, user_data):
        cb = wave57_callbacks.BY_ADDR.get(address)
        if cb is not None:
            pre = btdm_app_fixtures.before_call(self, cb, cpu, shared.rv) if self._btdm_cbmem else None
            wave57_callbacks.observe(self, cb, shared.ARENA, cpu, shared.rv)
            if pre is not None:
                btdm_app_fixtures.after_call(self, cb, cpu, shared.rv, pre)

    def wave56_callback_range(self, cpu, address, size, user_data):
        cb = wave56_callbacks.BY_ADDR.get(address)
        if cb is not None:
            pre = btdm_app_fixtures.before_call(self, cb, cpu, shared.rv) if self._btdm_cbmem else None
            wave56_callbacks.observe(self, cb, shared.ARENA, cpu, shared.rv)
            if pre is not None:
                btdm_app_fixtures.after_call(self, cb, cpu, shared.rv, pre)

    def wave55_callback_range(self, cpu, address, size, user_data):
        cb = wave55_callbacks.BY_ADDR.get(address)
        if cb is not None:
            pre = btdm_app_fixtures.before_call(self, cb, cpu, shared.rv) if self._btdm_cbmem else None
            wave55_callbacks.observe(self, cb, shared.ARENA, cpu, shared.rv)
            if pre is not None:
                btdm_app_fixtures.after_call(self, cb, cpu, shared.rv, pre)

    def wave52_mmio_read(self, cpu, access, address, size, value, user_data):
        if address == 0x60033094:
            return
        if getattr(self, "_w52_hooked", False) and phy_hooks.has_read_entry(cpu, shared.ARENA, address):
            return  # the case's phy_hooks entry gives this register its reads
        if self._btdm_mmio is not None:
            # libbtdm_app hand fixtures: a body's own register read model (MMIO_READ).
            n = self._btdm_mmio_n.get(address, 0)
            self._btdm_mmio_n[address] = n + 1
            v = self._btdm_mmio(self, address, n)
            if v is not None:
                cpu.mem_write(address, (v & 0xffffffff).to_bytes(4, "little"))
                return
        cnt = self._w52_mmio_rd.get(address, 0) + 1
        self._w52_mmio_rd[address] = cnt
        reads = getattr(self, "mmio_reads", None)
        if reads and address in reads:
            # Opt-in per-case read sequence (wave53 hand cases, bttm_cases/): the k-th
            # read of the register returns the k-th word and the last word after the list,
            # e.g. a timer-expiry bit that sets only after several connection events.
            seq = reads[address]
            cpu.mem_write(address, (seq[cnt - 1] if cnt <= len(seq) else seq[-1]).to_bytes(4, "little"))
            return
        if cnt >= 2:
            val = 0xffffffff if cnt == 2 else (0 if cnt == 3 else (((cnt - 3) & 0xff) * 0x01010101))
            cpu.mem_write(address, val.to_bytes(4, "little"))

    def fault_check(self, cpu, access, address, size, value, user_data):
        """FAULT_TARGETS only: a data access below FAULT_REGION that Unicorn cannot satisfy is a
        modelled load/store access fault. Records (kind, data address, pc) and stops the run; the
        kind comes from the hook's access type. Returning False makes emu_start raise, and the
        shared runner turns that into the fault marker only when fault_at is set."""
        uc_ = shared.uc
        kinds = {uc_.UC_MEM_READ_UNMAPPED: "load", uc_.UC_MEM_READ_PROT: "load",
                 uc_.UC_MEM_WRITE_UNMAPPED: "store", uc_.UC_MEM_WRITE_PROT: "store"}
        if access in kinds and 0 <= address < FAULT_REGION:
            self.fault_at = (kinds[access], address, cpu.reg_read(shared.rv.UC_RISCV_REG_PC))
        return False

    def hang_check(self, cpu, address, size, user_data):
        """HANG_TARGETS only: stop at a self-jump (c.j 0 = 0xa001, jal x0,0 = 0x0000006f)."""
        word = int.from_bytes(cpu.mem_read(address, size), "little")
        if (size == 2 and word == 0xa001) or (size == 4 and word == 0x0000006f):
            self.hang_at = address
            cpu.emu_stop()

    def read_seq_read(self, cpu, access, address, size, value, user_data):
        seq = self.read_seq.get(address) if self.read_seq else None
        if seq is None:
            return
        n = self._read_seq_n.get(address, 0)
        self._read_seq_n[address] = n + 1
        cpu.mem_write(address, (seq[n] if n < len(seq) else seq[-1]).to_bytes(size, "little", signed=False))

    def wave31_mmio_write(self, cpu, access, address, size, value, user_data):
        self.band_calls.append(("mmio_w", address, size, value & ((1 << (8 * size)) - 1)))

    def run(self, *args):
        # Per-run callback state (verifier-audit-02/case-indep.md): the family allocators'
        # bump offsets into the arena (rewritten every case), the wave51 frame base and
        # wave48 tx-info pointer (set by an earlier call of the same run), a pending wave50
        # high word and wave27's beacon length. Left over, a case's allocations and
        # observations depended on the cases run before it on the same machine.
        for key in RUN_STATE:
            self.__dict__.pop(key, None)
        if getattr(self, "_w46_poll_cnt", None) is not None:
            self._w46_poll_cnt.clear()
        self._btdm_mmio_n = {}
        self.mmio_loads = []
        self.callmem = []
        if self.spmem is not None:
            self.spmem.reset(args[2])
        if self.mmiow is not None:
            self.mmiow.reset()
        if self.calleeargs is not None:
            self.calleeargs.reset()
        if self.imgref is not None:
            self.imgref.reset(args[0], args[1][:shared.ARENA_BYTES])
        if self.wave7 or TARGETS[self.name][3] in ("wave24", "wave25", "wave26", "wave27", "wave28", "wave29", "wave30"):
            # Mirror the test case's simulated MAC timer word (ARENA+0x890) into MMIO 0x60035000.
            memory = args[1]
            self.cpu.mem_write(wave7_callbacks.MMIO_BASE, bytes(memory[0x890:0x894]))
            if TARGETS[self.name][3] == "wave39":
                self.cpu.mem_write(0x60034338, bytes(memory[0x890:0x894]))
        if TARGETS[self.name][3] in ("wave31", "wave39"):
            memory = args[1]
            seed = bytes(memory[0x890:0x894])
            self.cpu.mem_write(0x60033000, seed * (0x3000 // 4))
            self.cpu.mem_write(0x6001c000, seed * (0x2000 // 4))
            if TARGETS[self.name][3] == "wave31" and bytes(memory[0x898:0x89c]) == b"MMIO":
                # Opt-in (word "MMIO" at ARENA+0x898): each MAC register word is
                # the seed XOR a per-address hash, so a read or write of the wrong
                # register shows. Cases without the word keep the uniform seed.
                s = int.from_bytes(seed, "little")

                def mix(address):
                    h = (address * 0x9E3779B1) & 0xFFFFFFFF
                    h ^= h >> 16
                    h = (h * 0x85EBCA6B) & 0xFFFFFFFF
                    h ^= h >> 13
                    return h ^ s

                words = b"".join(mix(0x60033000 + 4 * i).to_bytes(4, "little") for i in range(0x3000 // 4))
                self.cpu.mem_write(0x60033000, words)
        if TARGETS[self.name][3] == "wave40":
            memory = args[1]
            seed = bytes(memory[0x890:0x894])
            self.cpu.mem_write(0x60032000, seed * (0x4000 // 4))
            self.cpu.mem_write(0x6001c000, seed * (0x2000 // 4))
        if TARGETS[self.name][3] == "wave41":
            memory = args[1]
            seed = bytes(memory[0x890:0x894])
            self.cpu.mem_write(0x60035000, seed * (0x1000 // 4))
        if TARGETS[self.name][3] == "wave42":
            memory = args[1]
            seed = bytes(memory[0x890:0x894])
            self.cpu.mem_write(0x60033000, seed * (0x3000 // 4))
        if TARGETS[self.name][3] in ("wave43", "wave44"):
            memory = args[1]
            seed = bytes(memory[0x890:0x894])
            # Address-dependent register fill (wave43_callbacks.mmio_fill).
            fill = wave43_callbacks.mmio_fill
            if TARGETS[self.name][3] == "wave44":
                self.cpu.mem_write(0x60000000, fill(self.name, 0x60000000, 0x41000, seed))
            else:
                self.cpu.mem_write(0x60006000, fill(self.name, 0x60006000, 0x3B000, seed))
            self.cpu.mem_write(0x600C0000, fill(self.name, 0x600C0000, 0x1000, seed))
        if TARGETS[self.name][3] == "wave52":
            memory = args[1]
            seed = bytes(memory[0x890:0x894])
            self._w52_mmio_rd.clear()
            self.cpu.mem_write(0x2000, b"\x00" * 0x1000)  # mapped zero in __init__; cases store frames here
            self.cpu.mem_write(0x410000, b"\x00" * 0x40000)
            self.cpu.mem_write(0x3fcb0000, b"\x00" * 0x40000)
            self.cpu.mem_write(0x60000000, seed * (0x41000 // 4))
            self.cpu.mem_write(0x600C0000, seed * (0x4000 // 4))
        if TARGETS[self.name][3] == "wave53":
            memory = args[1]
            seed = bytes(memory[0x890:0x894])
            self._w52_mmio_rd.clear()
            self.cpu.mem_write(0x410000, b"\x00" * 0x40000)
            self.cpu.mem_write(0x3fcb0000, b"\x00" * 0x50000)
            self.cpu.mem_write(0x3ffb0000, b"\x00" * 0x10000)
            self.cpu.mem_write(0x60000000, seed * (0x41000 // 4))
            self.cpu.mem_write(0x600C0000, seed * (0x4000 // 4))
        w58_ext = None
        if TARGETS[self.name][3] == "wave58":
            self.tp = 0x427000
            memory = args[1]
            if len(memory) > shared.ARENA_BYTES:
                w58_ext = wave58_callbacks.decode_ext(memory[shared.ARENA_BYTES:])
                args = (args[0], memory[:shared.ARENA_BYTES], *args[2:])
            self.w58_script = {k: list(v) for k, v in (w58_ext or {}).get("script", {}).items()}
            zero_41 = any(k in self.name for k in ("remove_all_", "FindNextLocalPort", "get_next_icmp_ID", "listener_list", "mcast_filter", "discovery_delegate_deinit", "send_mldv2_report", "multicast_router_init", "handle_mdns_query_notification"))
            stub_41 = self.name == "_ZN3idf11IcmpSession10Forward2V6EPht"
            fill_41 = wave58_callbacks.ADDR_MAP["free"].to_bytes(4, "little") * (0x10000 // 4) if stub_41 else ((b"\x00" * 0x10000) if zero_41 else (wave58_callbacks.ENV_BUF.to_bytes(4, "little") * (0x10000 // 4)))
            self.cpu.mem_write(0x410000, fill_41)
            self.cpu.mem_write(0x420000, b"\x00" * 0x30000)
            self.cpu.mem_write(wave58_callbacks.ENV_BUF, (wave58_callbacks.ENV_BUF + 0x400).to_bytes(4, "little") * 0x100)
            self.cpu.mem_write(wave58_callbacks.ENV_BUF + 0x400, (wave58_callbacks.ENV_BUF + 0x800).to_bytes(4, "little") * 0x100)
            self.cpu.mem_write(wave58_callbacks.ENV_BUF + 0x800, (wave58_callbacks.ENV_BUF + 0xc00).to_bytes(4, "little") * 0x100 if any(k in self.name for k in ("append_to_query", "Forward2", "probe_backbone", "send_mldv2_joinleave")) else b"\x00" * 0x1000)
            self.cpu.mem_write(wave58_callbacks.ENV_BUF + 0xc00, (wave58_callbacks.ENV_BUF + 0x1000).to_bytes(4, "little") * 0x100)
            self.cpu.mem_write(wave58_callbacks.ENV_BUF + 0x1000, b"\x00" * 0x1000)
            if self.name == "_ZN3idf11IcmpSession10Forward2V6EPht":
                for k in range(4):
                    self.cpu.mem_write(wave58_callbacks.ENV_BUF + 0x800 + k * 0x100 + 472, wave58_callbacks.ADDR_MAP["free"].to_bytes(4, "little"))
            for address, data in (w58_ext or {}).get("high", ()):
                self.cpu.mem_write(address, bytes.fromhex(data))
        if TARGETS[self.name][3] == "wave57":
            memory = args[1]
            seed = bytes(memory[0x890:0x894])
            self._w52_mmio_rd.clear()
            coex_41 = self.name.startswith(("r_nvds_", "f_nvds_")) or self.name in ("rw_pre_main", "rw_stop")
            zero_41 = self.name in ("r_esp_vendor_hci_command_handler", "ble_debug_controller_snap")
            self.cpu.mem_write(0x410000, (b"\x00" * 0x10000) if zero_41 else ((wave57_callbacks.ADDR_MAP["coex_slot_0"] if coex_41 else wave57_callbacks.ENV_BUF).to_bytes(4, "little") * (0x10000 // 4)))
            self.cpu.mem_write(0x3f600000, b"\x00" * 0x4000)
            self.cpu.mem_write(0x600c0000, seed * (0x4000 // 4))
            self.cpu.mem_write(0x420000, b"\x00" * 0x30000)
            self.cpu.mem_write(0x3fca0000, b"\x00" * 0x60000)
            self.cpu.mem_write(0x60000000, seed * (0x44000 // 4))
            self.cpu.mem_write(0x60042000, (0x80).to_bytes(4, "little"))
            if self.name in ("r_llc_llcp_send", "r_llc_llcp_tx_check_hack"):
                self.cpu.mem_write(0x20000, b'\x00\x00\x00\x00\x00\x00\x00\x00\x0c\x00\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x08\x00\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x02\x00\x0f\x00\x00\x00\x00\x00\x00\x00\x00\x00\x17\x00\x07\x00\x00\x00\x00\x00\x00\x00\x00\x00\r\x00\x03\x00\x00\x00\x00\x00\x00\x00\x00\x00\x01\x00\x03\x00\x00\x00\x00\x00\x00\x00\x00\x00\x01\x00\x0b\x00\x00\x00\x00\x00\x00\x00\x00\x00\x02\x00\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\t\x00\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\t\x00\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x01\x00\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x01\x00\x05\x00\x00\x00\x00\x00\x00\x00\x00\x00\x06\x00\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x02\x00\x03\x00\x00\x00\x00\x00\x00\x00\x00\x00\t\x00\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x18\x00\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x18\x00\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x03\x00\x03\x00\x00\x00\x00\x00\x00\x00\x00\x00\x01\x00\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x01\x00\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\t\x00\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\t\x00\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x03\x00\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x03\x00\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x05\x00\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x03\x00\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00')
            elif self.name == "r_hci_look_for_le_evt_desc":
                self.cpu.mem_write(0x20000, b'\x01\x00\x00\x00\x00\x00\x00\x00\x02\x00\x01\x00\x00\x00\x00\x00\x03\x01\x00\x00\x00\x00\x00\x00\x04\x01\x00\x00\x00\x00\x00\x00\x05\x01\x00\x00\x00\x00\x00\x00\x06\x01\x00\x00\x00\x00\x00\x00\x07\x01\x00\x00\x00\x00\x00\x00\n\x00\x00\x00\x00\x00\x00\x00\x08\x00\x00\x00\x00\x00\x00\x00\t\x00\x00\x00\x00\x00\x00\x00\x0b\x00\x01\x00\x00\x00\x00\x00\x0c\x01\x00\x00\x00\x00\x00\x00\r\x00\x01\x00\x00\x00\x00\x00\x0e\x00\x00\x00\x00\x00\x00\x00\x0f\x00\x00\x00\x00\x00\x00\x00\x10\x00\x00\x00\x00\x00\x00\x00\x11\x00\x00\x00\x00\x00\x00\x00\x12\x00\x00\x00\x00\x00\x00\x00\x13\x00\x00\x00\x00\x00\x00\x00\x14\x01\x00\x00\x00\x00\x00\x00')
            elif self.name == "hci_vendor_ble_qa_test_cmd_handler":
                self.cpu.mem_write(0x20000, b'\x00\x00\x00\x00<\xb4\x02\x00\x01\x00\x00\x00\xd0\xb3\x02\x00\x02\x00\x00\x008\xb4\x02\x00\x03\x00\x00\x00\x18\xb4\x02\x00\x04\x00\x00\x00\x04\xb4\x02\x00\x05\x00\x00\x00,\xb4\x02\x00\x06\x00\x00\x00\xdc\xb3\x02\x00\x07\x00\x00\x00\xf0\xb3\x02\x00\x08\x00\x00\x000\xb4\x02\x00\t\x00\x00\x00\xf4\xb3\x02\x00\n\x00\x00\x004\xb4\x02\x00\x0b\x00\x00\x00\xf8\xb3\x02\x00\x0c\x00\x00\x00\x00\x00\x00\x00\r\x00\x00\x00\x00\x00\x00\x00\x0e\x00\x00\x00\xd4\xb3\x02\x00\x0f\x00\x00\x00\x00\x00\x00\x00\x10\x00\x00\x00\x00\x00\x00\x00\x11\x00\x00\x00\xcc\xb3\x02\x00\x12\x00\x00\x00\xe8\xb3\x02\x00\x13\x00\x00\x00\xfc\xb3\x02\x00\x14\x00\x00\x00 \xb4\x02\x00\x15\x00\x00\x00\x08\xb4\x02\x00\x16\x00\x00\x00(\xb4\x02\x00\x17\x00\x00\x00\x00\x00\x00\x00\x18\x00\x00\x00\x00\x00\x00\x00\x19\x00\x00\x00\x00\x00\x00\x00\x1a\x00\x00\x00\xe4\xb3\x02\x00\x1b\x00\x00\x00\x00\x00\x00\x00\x1c\x00\x00\x00\x00\x00\x00\x00$\x00\x00\x00\xe0\xb3\x02\x00%\x00\x00\x00\x0c\xb4\x02\x00+\x00\x00\x00\x10\xb4\x02\x00-\x00\x00\x00\xec\xb3\x02\x001\x00\x00\x00\x1c\xb4\x02\x009\x00\x00\x00\x14\xb4\x02\x00A\x00\x00\x00$\xb4\x02\x00H\x00\x00\x00\x00\xb4\x02\x00@\x00\x00\x00\xd8\xb3\x02\x00')
            ip_b = b"".join(wave57_callbacks.ADDR_MAP.get(f"ip_slot_{i*4}", wave57_callbacks.ADDR_MAP[f"ip_slot_{(i % 512)*4}"]).to_bytes(4, "little") for i in range(1024))
            mod_b = b"".join(wave57_callbacks.ADDR_MAP[f"mod_slot_{(i % 512)*4}"].to_bytes(4, "little") for i in range(1024))
            osi_b = b"".join(wave57_callbacks.ADDR_MAP[f"osi_slot_{(i % 256)*4}"].to_bytes(4, "little") for i in range(1024))
            plf_b = b"".join(wave57_callbacks.ADDR_MAP[f"plf_slot_{(i % 256)*4}"].to_bytes(4, "little") for i in range(1024))
            coex_b = b"".join(wave57_callbacks.ADDR_MAP[f"coex_slot_{i*4}"].to_bytes(4, "little") for i in range(32))
            self.cpu.mem_write(wave57_callbacks.IP_TBL, ip_b)
            self.cpu.mem_write(wave57_callbacks.MOD_TBL, mod_b)
            self.cpu.mem_write(wave57_callbacks.OSI_TBL, osi_b)
            self.cpu.mem_write(wave57_callbacks.PLF_TBL, plf_b)
            self.cpu.mem_write(wave57_callbacks.COEX_TBL, coex_b)
            for tbl_sym in ("rwip_rf", "rwip_param"):
                if tbl_sym in wave57_callbacks.LAYOUT:
                    _, off, sz = wave57_callbacks.LAYOUT[tbl_sym]
                    self.cpu.mem_write(shared.ARENA + off, wave57_callbacks.ADDR_MAP["coex_slot_0"].to_bytes(4, "little") * (sz // 4))
            if self.name in ("r_platform_reset", "rw_pre_main", "rw_stop"):
                self.cpu.mem_write(wave57_callbacks.ENV_BUF, wave57_callbacks.ADDR_MAP["coex_slot_0"].to_bytes(4, "little") * 0x100)
                self.cpu.mem_write(wave57_callbacks.ENV_BUF + 0x400, wave57_callbacks.ADDR_MAP["coex_slot_0"].to_bytes(4, "little") * 0x400)
            elif self.name == "lld_llcp_tx_cfm_handler":
                self.cpu.mem_write(wave57_callbacks.ENV_BUF, (wave57_callbacks.ENV_BUF + 0x800).to_bytes(4, "little") * 0x100)
                self.cpu.mem_write(wave57_callbacks.ENV_BUF + 0x400, b"\x00" * 0x400)
            elif self.name in ("llm_util_check_adv_report_list_by_hash", "ble_debug_controller_snap"):
                self.cpu.mem_write(wave57_callbacks.ENV_BUF, (wave57_callbacks.ENV_BUF + 0x400).to_bytes(4, "little") * 0x100)
                self.cpu.mem_write(wave57_callbacks.ENV_BUF + 0x400, b"\x00" * 0x1000)
            else:
                self.cpu.mem_write(wave57_callbacks.ENV_BUF, (wave57_callbacks.ENV_BUF + 0x400).to_bytes(4, "little") * 0x100)
                self.cpu.mem_write(wave57_callbacks.ENV_BUF + 0x400, (wave57_callbacks.ENV_BUF + 0x800).to_bytes(4, "little") * 0x100)
                self.cpu.mem_write(wave57_callbacks.ENV_BUF + 0x800, bytes([0, 1, 0, 0] * 0x400))
        if TARGETS[self.name][3] == "wave56":
            memory = args[1]
            seed = bytes(memory[0x890:0x894])
            self._w52_mmio_rd.clear()
            zero_41 = self.name.startswith(("r_bt_rtp_", "r_sch_prog_", "r_rwble_isr", "bt_controller_txpwr_", "llm_adv_is_in_"))
            self.cpu.mem_write(0x410000, b"\x00" * 0x10000 if zero_41 else wave56_callbacks.ENV_BUF.to_bytes(4, "little") * (0x10000 // 4))
            self.cpu.mem_write(0x420000, b"\x00" * 0x30000)
            self.cpu.mem_write(0x3fca0000, b"\x00" * 0x60000)
            self.cpu.mem_write(0x60000000, (b"\x00" * 0x44000) if self.name == "r_rwble_isr_hack" else (seed * (0x44000 // 4)))
            ip_b = b"".join(wave56_callbacks.ADDR_MAP.get(f"ip_slot_{i*4}", wave56_callbacks.ADDR_MAP[f"ip_slot_{(i % 512)*4}"]).to_bytes(4, "little") for i in range(1024))
            mod_b = b"".join(wave56_callbacks.ADDR_MAP[f"mod_slot_{(i % 512)*4}"].to_bytes(4, "little") for i in range(1024))
            osi_b = b"".join(wave56_callbacks.ADDR_MAP[f"osi_slot_{(i % 256)*4}"].to_bytes(4, "little") for i in range(1024))
            plf_b = b"".join(wave56_callbacks.ADDR_MAP[f"plf_slot_{(i % 256)*4}"].to_bytes(4, "little") for i in range(1024))
            coex_b = b"".join(wave56_callbacks.ADDR_MAP[f"coex_slot_{i*4}"].to_bytes(4, "little") for i in range(32))
            self.cpu.mem_write(wave56_callbacks.IP_TBL, ip_b)
            self.cpu.mem_write(wave56_callbacks.MOD_TBL, mod_b)
            self.cpu.mem_write(wave56_callbacks.OSI_TBL, osi_b)
            self.cpu.mem_write(wave56_callbacks.PLF_TBL, plf_b)
            self.cpu.mem_write(wave56_callbacks.COEX_TBL, coex_b)
            if "rwip_param" in wave56_callbacks.LAYOUT:
                _, rp_off, rp_sz = wave56_callbacks.LAYOUT["rwip_param"]
                self.cpu.mem_write(shared.ARENA + rp_off, wave56_callbacks.ADDR_MAP["coex_slot_0"].to_bytes(4, "little") * (rp_sz // 4))
            if "rwip_rf" in wave56_callbacks.LAYOUT:
                _, rf_off, rf_sz = wave56_callbacks.LAYOUT["rwip_rf"]
                rf_stubs = b"".join(wave56_callbacks.ADDR_MAP[f"coex_slot_{(i % 32)*4}"].to_bytes(4, "little") for i in range(rf_sz // 4))
                self.cpu.mem_write(shared.ARENA + rf_off, rf_stubs)
            self.cpu.mem_write(wave56_callbacks.ENV_BUF, (wave56_callbacks.ENV_BUF + 0x400).to_bytes(4, "little") * 0x100)
            if self.name in ("r_lld_init", "r_lld_core_init", "r_rwip_init", "r_rwip_reset", "r_rwip_driver_init"):
                self.cpu.mem_write(0x410000, wave56_callbacks.ADDR_MAP["coex_slot_0"].to_bytes(4, "little") * (0x10000 // 4))
                self.cpu.mem_write(wave56_callbacks.ENV_BUF, wave56_callbacks.ADDR_MAP["coex_slot_0"].to_bytes(4, "little") * 0x100)
                self.cpu.mem_write(wave56_callbacks.ENV_BUF + 0x400, wave56_callbacks.ADDR_MAP["coex_slot_0"].to_bytes(4, "little") * 0x400)
            elif self.name.startswith(("bt_controller_txpwr_", "r_bt_rtp_", "llm_adv_is_in_")):
                self.cpu.mem_write(wave56_callbacks.ENV_BUF, b"\x00" * 0x1000)
            elif self.name.startswith(("r_lld_con_", "r_lld_cca_con_", "r_lld_scan_", "r_lld_ext_scan_", "r_lld_white_list_", "r_lld_per_adv_list_", "r_lld_res_list_", "llm_adv_is_in_", "rwip_aes_")):
                self.cpu.mem_write(wave56_callbacks.ENV_BUF, (wave56_callbacks.ENV_BUF + 0x400).to_bytes(4, "little") * 0x100)
                self.cpu.mem_write(wave56_callbacks.ENV_BUF + 0x400, (wave56_callbacks.ENV_BUF + 0x800).to_bytes(4, "little") * 0x100)
                self.cpu.mem_write(wave56_callbacks.ENV_BUF + 0x800, wave56_callbacks.ADDR_MAP["coex_slot_0"].to_bytes(4, "little") * 0x400 if self.name == "r_lld_cca_con_evt_start_handle" else (b"\x00" * 0x1000 if self.name == "r_lld_con_cleanup" else bytes([0, 1, 0, 0] * 0x400)))
            else:
                self.cpu.mem_write(wave56_callbacks.ENV_BUF + 0x400, bytes([0, 1, 0, 0] * 0x400))
        if TARGETS[self.name][3] == "wave55":
            memory = args[1]
            seed = bytes(memory[0x890:0x894])
            self._w52_mmio_rd.clear()
            zero_41 = (self.name != "r_ke_free" and (self.name.startswith(("emi_", "r_emi_", "r_bt_rma_", "r_ke_", "r_sch_", "r_co_list_", "r_rw_crypto_aes_init")) or self.name in ("ke_msg_find_by_id", "r_rf_txpwr_cs_get_hack")))
            self.cpu.mem_write(0x410000, b"\x00" * 0x10000 if zero_41 else wave55_callbacks.ENV_BUF.to_bytes(4, "little") * (0x10000 // 4))
            self.cpu.mem_write(0x420000, b"\x00" * 0x30000)
            self.cpu.mem_write(0x3fcb0000, b"\x00" * 0x50000)
            self.cpu.mem_write(0x60000000, seed * (0x44000 // 4))
            ip_b = b"".join(wave55_callbacks.ADDR_MAP.get(f"ip_slot_{i*4}", wave55_callbacks.ADDR_MAP[f"ip_slot_{(i % 512)*4}"]).to_bytes(4, "little") for i in range(1024))
            mod_b = b"".join(wave55_callbacks.ADDR_MAP[f"mod_slot_{(i % 512)*4}"].to_bytes(4, "little") for i in range(1024))
            osi_b = b"".join(wave55_callbacks.ADDR_MAP[f"osi_slot_{(i % 256)*4}"].to_bytes(4, "little") for i in range(1024))
            plf_b = b"".join(wave55_callbacks.ADDR_MAP[f"plf_slot_{(i % 256)*4}"].to_bytes(4, "little") for i in range(1024))
            coex_b = b"".join(wave55_callbacks.ADDR_MAP[f"coex_slot_{i*4}"].to_bytes(4, "little") for i in range(32))
            self.cpu.mem_write(wave55_callbacks.IP_TBL, ip_b)
            self.cpu.mem_write(wave55_callbacks.MOD_TBL, mod_b)
            self.cpu.mem_write(wave55_callbacks.OSI_TBL, osi_b)
            self.cpu.mem_write(wave55_callbacks.PLF_TBL, plf_b)
            self.cpu.mem_write(wave55_callbacks.COEX_TBL, coex_b)
            if "em_base_reg_lut" in wave55_callbacks.LAYOUT:
                _, em_off, em_sz = wave55_callbacks.LAYOUT["em_base_reg_lut"]
                self.cpu.mem_write(shared.ARENA + em_off, (0x60031000).to_bytes(4, "little") * (em_sz // 4))
            if "rwip_rf" in wave55_callbacks.LAYOUT:
                _, rf_off, rf_sz = wave55_callbacks.LAYOUT["rwip_rf"]
                rf_stubs = b"".join(wave55_callbacks.ADDR_MAP[f"coex_slot_{(i % 32)*4}"].to_bytes(4, "little") for i in range(rf_sz // 4))
                self.cpu.mem_write(shared.ARENA + rf_off, rf_stubs)
            if self.name == "r_ke_free":
                self.cpu.mem_write(wave55_callbacks.ENV_BUF, bytes([0x38, 0x83, 0x20, 0x00] + [0]*12 + [0x38, 0x83, 0x20, 0x00] * 40))
            elif self.name == "r_rf_txpwr_cs_get_hack":
                self.cpu.mem_write(wave55_callbacks.ENV_BUF + 0x800, (wave55_callbacks.ENV_BUF + 0xc00).to_bytes(4, "little") * 0x100)
                self.cpu.mem_write(wave55_callbacks.ENV_BUF + 0xc00, bytes([10] * 0x400))
            elif self.name == "r_vhci_send_to_host":
                self.cpu.mem_write(wave55_callbacks.ENV_BUF, (wave55_callbacks.ENV_BUF + 0x400).to_bytes(4, "little") * 0x100)
                self.cpu.mem_write(wave55_callbacks.ENV_BUF + 0x400, wave55_callbacks.ADDR_MAP["coex_slot_0"].to_bytes(4, "little") * 0x100)
            elif self.name in ("r_h4tl_start", "r_h4tl_stop", "r_btdm_vnd_offload_process"):
                self.cpu.mem_write(wave55_callbacks.ENV_BUF, wave55_callbacks.ADDR_MAP["coex_slot_0"].to_bytes(4, "little") * 0x100)
                self.cpu.mem_write(wave55_callbacks.ENV_BUF + 0x400, wave55_callbacks.ADDR_MAP["coex_slot_0"].to_bytes(4, "little") * 0x400)
            elif self.name.startswith("r_h4tl_") or self.name in ( "r_sch_alarm_timer_isr", "hci_acl_data_handler", "lld_acl_rx_ind_handler_hack", "r_aes_k2_continue", "r_llc_proc_err_ind", "r_rw_crypto_aes_result_handler", "r_btdm_vnd_offload_process"):
                self.cpu.mem_write(wave55_callbacks.ENV_BUF, (wave55_callbacks.ENV_BUF + 0x400).to_bytes(4, "little") * 0x100)
                self.cpu.mem_write(wave55_callbacks.ENV_BUF + 0x400, wave55_callbacks.ADDR_MAP["coex_slot_0"].to_bytes(4, "little") * 0x400)
            elif (self.name != "r_ke_free" and self.name.startswith(("r_ke_", "r_sch_", "r_co_list_"))) or self.name in ("r_lld_per_adv_chain_construct", "r_lld_sync_process_pkt_rx", "r_lld_test_rx_isr", "r_llc_cleanup"):
                self.cpu.mem_write(wave55_callbacks.ENV_BUF, bytes(0x400))
                self.cpu.mem_write(wave55_callbacks.ENV_BUF + 0x400, bytes(0x1000))
            else:
                self.cpu.mem_write(wave55_callbacks.ENV_BUF, (wave55_callbacks.ENV_BUF + 0x400).to_bytes(4, "little") * 0x100)
                self.cpu.mem_write(wave55_callbacks.ENV_BUF + 0x400, bytes([0, 1, 0, 0] * 0x400))
        if TARGETS[self.name][3] == "wave54":
            memory = args[1]
            seed = bytes(memory[0x890:0x894])
            self._w52_mmio_rd.clear()
            self.cpu.mem_write(0x410000, b"\x00" * 0x40000)
            self.cpu.mem_write(0x3fcb0000, b"\x00" * 0x50000)
            self.cpu.mem_write(0x60000000, seed * (0x41000 // 4))
            # Populate the 4 ROM function tables + coex hooks table + ENV_BUF pointers
            ip_b = b"".join(wave54_callbacks.ADDR_MAP.get(f"ip_slot_{i*4}", wave54_callbacks.ADDR_MAP[f"ip_slot_{(i % 512)*4}"]).to_bytes(4, "little") for i in range(1024))
            mod_b = b"".join(wave54_callbacks.ADDR_MAP[f"mod_slot_{(i % 512)*4}"].to_bytes(4, "little") for i in range(1024))
            osi_b = b"".join(wave54_callbacks.ADDR_MAP[f"osi_slot_{(i % 256)*4}"].to_bytes(4, "little") for i in range(1024))
            plf_b = b"".join(wave54_callbacks.ADDR_MAP[f"plf_slot_{(i % 256)*4}"].to_bytes(4, "little") for i in range(1024))
            coex_b = b"".join(wave54_callbacks.ADDR_MAP[f"coex_slot_{i*4}"].to_bytes(4, "little") for i in range(32))
            self.cpu.mem_write(wave54_callbacks.IP_TBL, ip_b)
            self.cpu.mem_write(wave54_callbacks.MOD_TBL, mod_b)
            self.cpu.mem_write(wave54_callbacks.OSI_TBL, osi_b)
            self.cpu.mem_write(wave54_callbacks.PLF_TBL, plf_b)
            self.cpu.mem_write(wave54_callbacks.COEX_TBL, coex_b)
            # Fill big-BSS env arrays (0x410000..0x420000) with valid ENV_BUF pointers
            self.cpu.mem_write(0x410000, wave54_callbacks.ENV_BUF.to_bytes(4, "little") * (0x10000 // 4))
            # Populate rwip_rf with valid stub function pointers so indirect rf->txpwr/reg calls work
            if "rwip_rf" in wave54_callbacks.LAYOUT:
                _, rf_off, rf_sz = wave54_callbacks.LAYOUT["rwip_rf"]
                rf_stubs = b"".join(wave54_callbacks.ADDR_MAP[f"coex_slot_{(i % 32)*4}"].to_bytes(4, "little") for i in range(rf_sz // 4))
                self.cpu.mem_write(shared.ARENA + rf_off, rf_stubs)
            # Fill ENV_BUF (0x425000..0x425400) with ENV_BUF+0x400 pointers, and 0x425400..0x428000 with small bytes (0..1)
            if self.name == "r_lld_adv_ext_chain_none_construct_hack":
                self.cpu.mem_write(wave54_callbacks.ENV_BUF, bytes([0, 1, 0, 0] * 0x100))
            elif self.name == "r_lld_adv_ext_chain_scannable_construct_hack":
                self.cpu.mem_write(wave54_callbacks.ENV_BUF, bytes([0x04, 0, 0, 0] * 0x100))
            else:
                self.cpu.mem_write(wave54_callbacks.ENV_BUF, (wave54_callbacks.ENV_BUF + 0x400).to_bytes(4, "little") * 0x100)
            if self.name in ("lld_adv_end_ind_handler_hack", "lld_scan_req_ind_handler", "r_lld_adv_pkt_rx", "r_lld_init_process_pkt_rx"):
                self.cpu.mem_write(wave54_callbacks.ENV_BUF + 0x400, (wave54_callbacks.ENV_BUF + 0x800).to_bytes(4, "little") * 0x100)
                self.cpu.mem_write(wave54_callbacks.ENV_BUF + 0x800, bytes([0, 1, 0, 0] * 0x400))
            elif self.name in ("r_ecc_abort_key256_generation", "r_ecc_init", "f_hci_le_set_per_adv_data_cmd_handler"):
                self.cpu.mem_write(wave54_callbacks.ENV_BUF + 0x400, (wave54_callbacks.ENV_BUF + 0x800).to_bytes(4, "little") * 0x100)
                self.cpu.mem_write(wave54_callbacks.ENV_BUF + 0x800, (wave54_callbacks.ENV_BUF + 0xc00).to_bytes(4, "little") * 0x100)
                if self.name == "f_hci_le_set_per_adv_data_cmd_handler":
                    self.cpu.mem_write(wave54_callbacks.ENV_BUF + 0xc00, (wave54_callbacks.ENV_BUF + 0x1000).to_bytes(4, "little") * 0x100)
                    self.cpu.mem_write(wave54_callbacks.ENV_BUF + 0x1000, (wave54_callbacks.ENV_BUF + 0x1000).to_bytes(4, "little") * 0x100)
                else:
                    self.cpu.mem_write(wave54_callbacks.ENV_BUF + 0xc00, bytes(0x1000))
            else:
                self.cpu.mem_write(wave54_callbacks.ENV_BUF + 0x400, bytes([0, 1, 0, 0] * 0x400))
        if TARGETS[self.name][3] in ("wave45", "wave46"):
            memory = args[1]
            seed = bytes(memory[0x890:0x894])
            self.cpu.mem_write(0x60000000, seed * (0x41000 // 4))
        w19_high = self.name in wave19_callbacks.HIGH_TARGETS
        if w19_high:
            self.cpu.mem_write(wave19_callbacks.HIGH_BASE, bytes(wave19_callbacks.HIGH_BYTES))
        for address, data in getattr(args[1], "overlay", ()):
            # Searched libbtdm_app cases (targets.CaseMemory) also set fixture memory
            # outside the arena; applied after the family fill above.
            self.cpu.mem_write(address, data)
        self.ret_by_cb = getattr(args[1], "ret_by_cb", None)
        # Per-call out-parameter writes (wave53 hand cases, bttm_cases/): None elsewhere.
        self.fill_by_cb = getattr(args[1], "fill_by_cb", None)
        # Per-case MMIO read sequences (wave53 hand cases): None elsewhere.
        self.mmio_reads = getattr(args[1], "mmio_reads", None) if TARGETS[self.name][3] == "wave53" else None
        if self.name in READ_SEQ_TARGETS:
            self.read_seq, self._read_seq_n = getattr(args[1], "read_seq", None), {}
        # Opt-in re-entrant app log hook (log_reentry.py): read once per run, before the run.
        log_reentry.arm(self, args[1], shared.ARENA)
        self.hang_at = None  # per run: set only by hang_check (HANG_TARGETS bodies)
        self.fault_at = None  # per run: set only by fault_check (FAULT_TARGETS bodies)
        if TARGETS[self.name][3] == "wave49":
            # Opt-in per-allocation failure mask (wave49_callbacks.ALLOC_FAIL_*), read once per run.
            self._w49_alloc_fail = wave49_callbacks.alloc_fail_snapshot(bytes(args[1][:shared.ARENA_BYTES]))
            self._w49_mode = wave49_callbacks.mode_snapshot(bytes(args[1][:shared.ARENA_BYTES]))
            self._w49_alloc_n = 0
            # Opt-in re-entrant log hook (wave49_callbacks.LOG_HOOK_TARGETS): per run.
            for h in getattr(self, "_w49_uaf_hooks", ()):
                self.cpu.hook_del(h)
            self._w49_uaf_hooks, self._w49_uaf, self._w49_log_n = [], None, 0
            self._w49_hook = (getattr(args[1], "log_hook", None)
                              if self.name in wave49_callbacks.LOG_HOOK_TARGETS else None)
        if TARGETS[self.name][3] == "wave47":
            # The opt-in model triggers are read from the case's memory once, before the
            # run, so code under test cannot change its own stubs' behaviour.
            self.w47_flags = wave47_callbacks.snapshot(bytes(args[1][:shared.ARENA_BYTES]))
        if TARGETS[self.name][3] in ("wave50", "wave51"):
            # libmesh opt-in scan-result feed: read once from the case's memory, before the
            # run, so code under test cannot change its own stubs' answers.
            self.scan_feed = wave51_callbacks.scan_feed_snapshot(bytes(args[1][:shared.ARENA_BYTES]))
            # libmesh opt-in vote-count feed (wave51_callbacks VOTE_FEED_*), likewise.
            self.vote_feed = (wave51_callbacks.vote_feed_snapshot(bytes(args[1][:shared.ARENA_BYTES]))
                              if self.name in wave51_callbacks.VOTE_FEED_TARGETS else None)
            # libmesh opt-in router-BSSID feed (wave51_callbacks ROUTER_FEED_*), likewise.
            self.router_feed = (wave51_callbacks.router_feed_snapshot(bytes(args[1][:shared.ARENA_BYTES]))
                                if self.name in wave51_callbacks.ROUTER_FEED_TARGETS else None)
        if self.altfill:
            altfill.arm(self.cpu)  # varied-fill pass: rewrites the period-4 fills at emu_start
        if self.hiword is not None:
            self.hiword.reset(args[2])
        if self.gret is not None:
            self.gret.reset(args[2])
        if self._rom:
            self._rom.reset()
            try:
                value, arena, calls = super().run(*args)
            except ValueError:
                self._rom.observe()  # an MMIO access from ROM code stopped the run: say so
                raise
            calls = calls + self._rom.observe()
        else:
            try:
                value, arena, calls = super().run(*args)
            except Exception:
                if getattr(self, "_w49_uaf", None) is None:
                    raise
                value = arena = calls = None   # the run was stopped at the use after free
        log_reentry.finish(self)
        if getattr(self, "_w49_uaf", None) is not None:
            # A recorded log-hook transition freed this block; the body touched it afterwards.
            address, pc, kind = self._w49_uaf
            raise ValueError(f"use after free: {kind} of {address:#x} at pc {pc:#x} (wave49 log hook)")
        if self.hiword is not None and self.hiword.active:
            self.hiword.finish()  # high-word pass: Skip if a pair call was not answered by it
        if self.gret is not None and self.gret.active:
            self.gret.finish()  # distinct-return pass: Skip if a call got no map-safe word
        for address, size in getattr(args[1], "world_ranges", ()):
            arena += bytes(self.cpu.mem_read(address, size))
        if value is not None and pair_return(self.name, RET64):
            # Two-register results come back in a0:a1; compare the high word too.
            value = (value, self.cpu.reg_read(shared.rv.UC_RISCV_REG_A1))
        if TARGETS[self.name][3] == "wave58":
            arena = arena + bytes(self.cpu.mem_read(wave58_callbacks.HIGH_BASE, wave58_callbacks.HIGH_BYTES))
        for address, size in self._btdm_extra:
            # libbtdm_app hand fixtures: stores through pointers outside the arena.
            arena = arena + bytes(self.cpu.mem_read(address, size))
        if w19_high:
            arena = arena + bytes(self.cpu.mem_read(wave19_callbacks.HIGH_BASE, wave19_callbacks.HIGH_BYTES))
        if TARGETS[self.name][3] == "wave52":
            # librftest's phy_param copy and TX frame buffer lie past the 0x4000-byte arena
            # (wave52_callbacks.LAYOUT), so stores to them were never compared (phy-fix2).
            for sym in ("phy_param", "txbuffer"):
                _, off, size = wave52_callbacks.LAYOUT[sym]
                arena = arena + bytes(self.cpu.mem_read(shared.ARENA + off, size))
            if self._w52_dump:
                arena = arena + bytes(self.cpu.mem_read(0x3fcb0000, self._w52_dump))
        if TARGETS[self.name][3] == "wave53":
            # libbttestmode programs the BLE exchange memory (control structures, event
            # tables, TX/RX descriptors and buffers at 0x3fcd0000..0x3fcd1700) and reads RX
            # status words at 0x3ffb0000..0x3ffb02e0; PRBS9, cmd_queue and phy_param lie
            # past the 0x4000-byte arena (wave53_callbacks.LAYOUT).  None of these stores
            # were compared (bttestmode, 2026-11-29).
            arena = arena + bytes(self.cpu.mem_read(0x3fcd0000, 0x2000))
            arena = arena + bytes(self.cpu.mem_read(0x3ffb0000, 0x400))
            for sym in ("PRBS9", "cmd_queue", "phy_param"):
                _, off, size = wave53_callbacks.LAYOUT[sym]
                arena = arena + bytes(self.cpu.mem_read(shared.ARENA + off, size))
        if (self.name in ("band2str", "ieee80211_cipher_name") or self.name.endswith("2str")) and value and 0x10000 <= value < 0x404000:
            value = bytes(self.cpu.mem_read(value, 32)).split(b"\x00", 1)[0].decode("latin1")
        if self.name == "esp_wifi_get_country_code" and value == 0x101:
            arena = bytearray(arena)
            arena[0x1000:0x1003] = b"\x00\x00\x00"
            arena = bytes(arena)
        self.widemem = widemem_observe(self.cpu.mem_read, widemem_parts(self.cpu.mem_regions(), max(0, len(args[0]) - 8)),
                                       self._widemem_exempt)
        return None if self.void else value, arena, calls


def log_reentry_nested(directory, name, nested, sections, support):
    """Opt-in re-entrant app log hook (log_reentry.NESTED): link retail functions a nested API call
    runs into both images without moving anything else.

    Reads directory/retail.o after the family's stub processing. Returns a linker-script rule that
    places the nested functions' code, and the read-only data only they reference, at
    log_reentry.NESTED_TEXT ahead of the generic .text/.rodata rules (so the graded body and its
    strings keep their addresses), and writes log_reentry_nested.o (those sections plus the data
    sections they use) for the candidate link. Fail-closed (ValueError): a nested function calls
    another function defined in the object, or uses a data section that no fixed-address rule of
    the family places (it could land at different addresses in the two images)."""
    obj = directory / "retail.o"
    with obj.open("rb") as stream:
        elf = shared.ELFFile(stream)
        symtab = elf.get_section_by_name(".symtab")
        symbols = list(symtab.iter_symbols())
        secname = {i: sec.name for i, sec in enumerate(elf.iter_sections())}
        text = set()
        for want in nested:
            found = [sym for sym in symbols if sym.name == want and sym["st_info"]["type"] == "STT_FUNC"
                     and sym["st_shndx"] != "SHN_UNDEF"]
            if len(found) != 1:
                raise ValueError(f"log re-entry: {want} is not defined once in {name}'s object")
            text.add(found[0]["st_shndx"])
        body = [sym["st_shndx"] for sym in symbols if sym.name == name and sym["st_shndx"] != "SHN_UNDEF"]
        uses = {}  # code section index -> section indices its relocations name
        externs = {}  # code section index -> undefined symbols its relocations name
        for sec in elf.iter_sections():
            if sec["sh_type"] != "SHT_RELA":
                continue
            target = sec["sh_info"]
            for rel in sec.iter_relocations():
                sym = symbols[rel["r_info_sym"]]
                if isinstance(sym["st_shndx"], int):
                    uses.setdefault(target, set()).add(sym["st_shndx"])
                elif sym["st_shndx"] == "SHN_UNDEF" and sym.name:
                    externs.setdefault(target, set()).add(sym.name)
        code = {i for i, n in secname.items() if elf.get_section(i)["sh_flags"] & 4}
    used = set().union(*(uses.get(i, set()) for i in text)) - text
    other = set().union(*(uses.get(i, set()) for i in code - text))
    rodata, data = [], []
    for index in sorted(used):
        section = secname[index]
        if index in code:
            raise ValueError(f"log re-entry: {section} is called by a nested function but is not stubbed")
        if section.startswith(".rodata"):
            if index in other:
                raise ValueError(f"log re-entry: {section} is shared with other code; it would move")
            rodata.append(section)
        elif not any(f"*({section})" in rule for rule in sections):
            raise ValueError(f"log re-entry: {section} has no fixed address in the {name} image")
        else:
            data.append(section)
    keep = [secname[i] for i in sorted(text)] + rodata
    # Support-object helpers (support.S: strlen, strnlen, memset, ...) that only the nested code
    # calls go to the nested section too, so the body's own callees keep their addresses. Only
    # names a support object defines in its own .text.NAME section get a pattern (stubs, data
    # symbols and anything else resolve as before). log_reentry_layout_check verifies the result.
    helpers = set().union(*(externs.get(i, set()) for i in text)) - set().union(*(externs.get(i, set()) for i in body))
    support_text = set()
    for obj_name in support:
        with (directory / obj_name).open("rb") as stream:
            support_text |= {sec.name for sec in shared.ELFFile(stream).iter_sections()
                             if sec.name.startswith(".text.")}
    helper_rules = [f"*(.text.{n})" for n in sorted(helpers) if f".text.{n}" in support_text]
    wanted = set(keep + data) | {".rela" + n for n in keep + data}
    drop = [n for i, n in secname.items() if i and n not in wanted
            and n not in (".symtab", ".strtab", ".shstrtab")]
    subprocess.run([shared.tool("objcopy"), *(f"--remove-section={n}" for n in drop),
                    obj, directory / "log_reentry_nested.o"], check=True)
    return (f".log_reentry_nested {log_reentry.NESTED_TEXT:#x} : "
            f"{{ {' '.join([*(f'*({n})' for n in keep), *helper_rules])} }}")


def log_reentry_layout_check(directory, name, command, nested, out):
    """Review 63 C1: the nested link (log_reentry.NESTED) must not move anything the graded body
    sees. Relink COMMAND (which wrote OUT) without the nested root and log_reentry_nested.o, so
    the nested sections are collected away, and require the graded symbol's address and size and
    every allocated PROGBITS output section other than .log_reentry_nested to be byte-identical.
    Returns an error string, or "" when they match."""
    control = [a for a in command if a != f"--undefined={nested[0]}" and a != "log_reentry_nested.o"]
    control[control.index("-o") + 1] = "layout-control.elf"
    result = subprocess.run(control, cwd=directory, capture_output=True, text=True)
    if result.returncode:
        return f"log re-entry layout control link failed: {result.stderr.strip()}"

    def image(path):
        with (directory / path).open("rb") as stream:
            elf = shared.ELFFile(stream)
            sections = {sec.name: (sec["sh_addr"], sec.data()) for sec in elf.iter_sections()
                        if sec["sh_flags"] & 2 and sec["sh_type"] == "SHT_PROGBITS"
                        and sec.name != ".log_reentry_nested"}
            syms = [(sym["st_value"], sym["st_size"]) for sym in
                    (elf.get_section_by_name(".symtab").get_symbol_by_name(name) or ())
                    if sym["st_shndx"] != "SHN_UNDEF"]
        return sections, syms

    got, want = image(out), image("layout-control.elf")
    if got[1] != want[1] or not got[1]:
        return f"log re-entry: {name} moved ({got[1]} vs {want[1]} without the nested link)"
    if got[0] != want[0]:
        moved = sorted(n for n in set(got[0]) | set(want[0]) if got[0].get(n) != want[0].get(n))
        return f"log re-entry: the nested link changed output sections {moved} of {out}"
    return ""


def build(directory, name, candidate, candidate_object=None, retail_object=None, keep_real=frozenset(),
          extra_roots=()):
    """retail_object / keep_real: opt-in, wave49 pipeline harness only (sc_pipeline.py): link these
    object bytes as retail.o instead of the body's archive member, and leave the wave49 callbacks
    named in keep_real unstubbed (their real definitions in retail_object link instead). Both off by
    default: every other build is unchanged.
    extra_roots: opt-in, pipeline harness only: further gc roots (--undefined), so images entered
    at different functions retain the same sections and share one layout."""
    member = TARGETS[name][0]
    _, arch_rel, _ = archive_for(member, TARGETS[name][3])
    arch_path = shared.sdk_archive().parents[4] / arch_rel
    (directory / "retail.o").write_bytes(retail_object if retail_object is not None
                                         else subprocess.check_output(["ar", "p", arch_path, member]))
    tool = shared.tool
    candidate_only = []
    sections = [f".text {shared.CODE:#x} : {{ *(.text .text.* .iram1 .iram1.* .coexiram.* .wifi0iram.* .wifirxiram.* .wifiextrairam.* .wifislprxiram.* .wifislpiram.* .wifiorslpiram.*) }}",
                ".rodata : { *(.rodata .rodata.* .rodata_wlog_*) }",
                ".data : { *(.data.s_map .data.wep .data.tkip .data.ccmp .data.gcmp .data.sms4) }",
                f".nvs_pointer {NVS_PTR:#x} : {{ *(.data.g_wifi_nvs) }}",
                f".wme_improve {shared.ARENA + 0x3780:#x} : {{ *(.bss.g_wifi_improve_contention_ability) }}",
                f"PROVIDE(g_wifi_improve_contention_ability = {shared.ARENA + 0x3780:#x});",
                f".bcn_eb {shared.ARENA + 0x3700:#x} : {{ *(.bss.g_beacon_eb) }}",
                f"PROVIDE(g_beacon_eb = {shared.ARENA + 0x3700:#x});",
                f".bcn_idx {shared.ARENA + 0x3720:#x} : {{ *(.bss.g_beacon_idx) }}",
                f"PROVIDE(g_beacon_idx = {shared.ARENA + 0x3720:#x});",
                f".hap_bsflag {shared.ARENA + 0x3600:#x} : {{ *(.bss.beacon_send_start_flag) }}",
                f"PROVIDE(beacon_send_start_flag = {shared.ARENA + 0x3600:#x});",
                f".hap_tmpap {shared.ARENA + 0x3604:#x} : {{ *(.data.TmpSTAAPCloseAP) }}",
                f"PROVIDE(TmpSTAAPCloseAP = {shared.ARENA + 0x3604:#x});",
                f".hap_bcnint {shared.ARENA + 0x3608:#x} : {{ *(.bss.BcnIntvl) }}",
                f"PROVIDE(BcnIntvl = {shared.ARENA + 0x3608:#x});",
                f".hap_bcntmr {shared.ARENA + 0x360c:#x} : {{ *(.bss.beacon_timer) }}",
                f"PROVIDE(beacon_timer = {shared.ARENA + 0x360c:#x});",
                f".hap_dtimmc {shared.ARENA + 0x3620:#x} : {{ *(.bss.g_beacon_dtim_send_mc) }}",
                f"PROVIDE(g_beacon_dtim_send_mc = {shared.ARENA + 0x3620:#x});",
                f".hap_eballoc {shared.ARENA + 0x3624:#x} : {{ *(.bss.g_beacon_eb_allocated) }}",
                f"PROVIDE(g_beacon_eb_allocated = {shared.ARENA + 0x3624:#x});",
                f".hap_aprxcb {shared.ARENA + 0x3628:#x} : {{ *(.bss.ap_rxcb) }}",
                f"PROVIDE(ap_rxcb = {shared.ARENA + 0x3628:#x});",
                f".hap_timoff {shared.ARENA + 0x362c:#x} : {{ *(.bss.tim_offset) }}",
                f"PROVIDE(tim_offset = {shared.ARENA + 0x362c:#x});",
                f".hap_bcntick {shared.ARENA + 0x3630:#x} : {{ *(.bss.APRecvBcnStartTick) }}",
                f"PROVIDE(APRecvBcnStartTick = {shared.ARENA + 0x3630:#x});",
                f".hap_fcaltmr {shared.ARENA + 0x3634:#x} : {{ *(.bss.ApFreqCalTimer) }}",
                f"PROVIDE(ApFreqCalTimer = {shared.ARENA + 0x3634:#x});",
                f".hap_deauthl {shared.ARENA + 0x3648:#x} : {{ *(.bss.g_deauth_mac_list) }}",
                f"PROVIDE(g_deauth_mac_list = {shared.ARENA + 0x3648:#x});",
                f".hap_saql {shared.ARENA + 0x3654:#x} : {{ *(.bss.g_sa_query_mac_list) }}",
                f"PROVIDE(g_sa_query_mac_list = {shared.ARENA + 0x3654:#x});",
                f".hap_authl {shared.ARENA + 0x3660:#x} : {{ *(.bss.g_auth_mac_list) }}",
                f"PROVIDE(g_auth_mac_list = {shared.ARENA + 0x3660:#x});",
                f".hap_assocl {shared.ARENA + 0x366c:#x} : {{ *(.bss.g_assoc_mac_list) }}",
                f"PROVIDE(g_assoc_mac_list = {shared.ARENA + 0x366c:#x});",
                f"PROVIDE(mac_list_lock = {shared.ARENA + 0x3678:#x});",
                f"PROVIDE(g_mesh_is_root = {shared.ARENA + 0x367c:#x});",
                f"PROVIDE(mesh_rxcb = {shared.ARENA + 0x3680:#x});",
                f"PROVIDE(g_wifi_menuconfig = {shared.ARENA + 0x3740:#x});",
                f".wpa_crypto {shared.ARENA + 0x37c0:#x} : {{ *(.bss.wpa_crypto_funcs) }}",
                f"PROVIDE(wpa_crypto_funcs = {shared.ARENA + 0x37c0:#x});",
                f"PROVIDE(g_hmac_cnt = {shared.ARENA + 0x3800:#x});",
                f"PROVIDE(g_espnow_user_oui = {shared.ARENA + 0x3880:#x});",
                f".act_ba_s {shared.ARENA + 0x3900:#x} : {{ *(.data.ba_send_action) }}",
                f"PROVIDE(ba_send_action = {shared.ARENA + 0x3900:#x});",
                f".act_ht_s {shared.ARENA + 0x3910:#x} : {{ *(.data.ht_send_action) }}",
                f"PROVIDE(ht_send_action = {shared.ARENA + 0x3910:#x});",
                f".act_vd_s {shared.ARENA + 0x3914:#x} : {{ *(.data.vendor_send_action) }}",
                f"PROVIDE(vendor_send_action = {shared.ARENA + 0x3914:#x});",
                f".act_sa_s {shared.ARENA + 0x3918:#x} : {{ *(.data.sa_query_send_action) }}",
                f"PROVIDE(sa_query_send_action = {shared.ARENA + 0x3918:#x});",
                f".act_pb_s {shared.ARENA + 0x3920:#x} : {{ *(.data.public_send_action) }}",
                f"PROVIDE(public_send_action = {shared.ARENA + 0x3920:#x});",
                f".act_ba_r {shared.ARENA + 0x3a00:#x} : {{ *(.data.ba_recv_action) }}",
                f"PROVIDE(ba_recv_action = {shared.ARENA + 0x3a00:#x});",
                f".act_ht_r {shared.ARENA + 0x3a10:#x} : {{ *(.data.ht_recv_action) }}",
                f"PROVIDE(ht_recv_action = {shared.ARENA + 0x3a10:#x});",
                f".act_sa_r {shared.ARENA + 0x3a14:#x} : {{ *(.data.sa_query_recv_action) }}",
                f"PROVIDE(sa_query_recv_action = {shared.ARENA + 0x3a14:#x});",
                f".act_vd_r {shared.ARENA + 0x3a1c:#x} : {{ *(.data.vendor_recv_action) }}",
                f"PROVIDE(vendor_recv_action = {shared.ARENA + 0x3a1c:#x});",
                f".act_pb_r {shared.ARENA + 0x3a20:#x} : {{ *(.data.public_recv_action) }}",
                f"PROVIDE(public_recv_action = {shared.ARENA + 0x3a20:#x});",
                f".timer_tbl {shared.ARENA + 0x3c00:#x} : {{ *(.data.g_timer_info) }}",
                f"PROVIDE(g_timer_info = {shared.ARENA + 0x3c00:#x});",
                f"PROVIDE(g_wifi_nvs = {NVS_PTR:#x});",
                f".ic_bss {IC:#x} : {{ *(.bss.g_ic) }}",
                f"PROVIDE(g_ic = {IC:#x});",
                f"g_scan = {shared.ARENA + 0x824:#x};",
                f"g_chm = {shared.ARENA + 0x828:#x};",
                f"PROVIDE(g_osi_funcs_p = {shared.ARENA + 0x840:#x});",
                f"PROVIDE(g_wifi_global_lock = {shared.ARENA + 0x844:#x});",
                f"PROVIDE(net80211_funcs = {shared.ARENA + 0x848:#x});",
                f"PROVIDE(g_misc_nvs = {shared.ARENA + 0x84c:#x});",
                f"PROVIDE(g_sta_connected_flag = {shared.ARENA + 0x85c:#x});",
                f".md5_ptr {shared.ARENA + 0x860:#x} : {{ *(.data.g_wifi_supplicant_funcs_md5) }}",
                f"PROVIDE(g_wifi_supplicant_funcs_md5 = {shared.ARENA + 0x860:#x});",
                f".igtk_sta_buf {shared.ARENA + 0x3e00:#x} : {{ *(.bss.s_sta_igtk) }}",
                f"PROVIDE(s_sta_igtk = {shared.ARENA + 0x3e00:#x});",
                f".igtk_ap_buf {shared.ARENA + 0x3e80:#x} : {{ *(.bss.s_ap_igtk) }}",
                f"PROVIDE(s_ap_igtk = {shared.ARENA + 0x3e80:#x});",
                f".igtk_sta_idx {shared.ARENA + 0x3ef0:#x} : {{ *(.data.s_sta_igtk_active_idx) }}",
                f"PROVIDE(s_sta_igtk_active_idx = {shared.ARENA + 0x3ef0:#x});",
                f".igtk_ap_idx {shared.ARENA + 0x3ef4:#x} : {{ *(.data.s_ap_igtk_active_idx) }}",
                f"PROVIDE(s_ap_igtk_active_idx = {shared.ARENA + 0x3ef4:#x});",
                f"PROVIDE(wep = {shared.ARENA + 0x3f20:#x});",
                f"PROVIDE(tkip = {shared.ARENA + 0x3f30:#x});",
                f"PROVIDE(ccmp = {shared.ARENA + 0x3f40:#x});",
                f"PROVIDE(gcmp = {shared.ARENA + 0x3f50:#x});",
                f"PROVIDE(sms4 = {shared.ARENA + 0x3f60:#x});",
                f".mesh_qfuncs {shared.ARENA + 0x3b00:#x} : {{ *(.bss.esp_mesh_quick_funcs) }}",
                f"PROVIDE(esp_mesh_quick_funcs = {shared.ARENA + 0x3b00:#x});",
                f"PROVIDE(g_authmode_threshold_failure = {shared.ARENA + 0x3f80:#x});",
                f".nvs_cfg_ptr {shared.ARENA + 0x3f90:#x} : {{ *(.bss.g_wifi_nvs_cfg) }}",
                f"PROVIDE(g_wifi_nvs_cfg = {shared.ARENA + 0x3f90:#x});",
                f".nvs_static {NVS:#x} : {{ *(.bss.s_wifi_nvs) }}",
                f"PROVIDE(s_wifi_nvs = {NVS:#x});",
                f".mesh_appie {shared.ARENA + 0x3bc0:#x} : {{ *(.bss.esp_mesh_appie) }}",
                f"PROVIDE(esp_mesh_appie = {shared.ARENA + 0x3bc0:#x});",
                f".mesh_psduty {shared.ARENA + 0x3bc4:#x} : {{ *(.bss.esp_mesh_ps_duty) }}",
                f"PROVIDE(esp_mesh_ps_duty = {shared.ARENA + 0x3bc4:#x});",
                f".mesh_topo {shared.ARENA + 0x3be0:#x} : {{ *(.bss.g_mesh_topology) }}",
                f"PROVIDE(g_mesh_topology = {shared.ARENA + 0x3be0:#x});",
                f".mesh_started {shared.ARENA + 0x3be4:#x} : {{ *(.dram1.2) }}" if TARGETS[name][3] not in ("wave28", "wave31", "wave39", "wave40", "wave41", "wave45", "wave57") else "",  # wave57: .dram1.2 is a libbtdm_app string (lld_debug_snap.o), not g_mesh_is_started
                f"PROVIDE(g_mesh_is_started = {shared.ARENA + 0x3be4:#x});",
                f".mesh_pstype {shared.ARENA + 0x3be8:#x} : {{ *(.dram1.3) }}" if TARGETS[name][3] not in ("wave45", "wave57", "wave58") else "",
                f"PROVIDE(g_mesh_init_ps_type = {shared.ARENA + 0x3be8:#x});",
                f".avs_keycb {shared.ARENA + 0x3d00:#x} : {{ *(.bss.get_key_cb) }}",
                f"PROVIDE(get_key_cb = {shared.ARENA + 0x3d00:#x});",
                f".avs_txc {shared.ARENA + 0x3d04:#x} : {{ *(.bss.avs_tx_content) }}",
                f"PROVIDE(avs_tx_content = {shared.ARENA + 0x3d04:#x});",
                f".avs_rxc {shared.ARENA + 0x3d08:#x} : {{ *(.bss.avs_rx_content) }}",
                f"PROVIDE(avs_rx_content = {shared.ARENA + 0x3d08:#x});",
                f".avs_cb {shared.ARENA + 0x3d0c:#x} : {{ *(.bss.avs_cb) }}",
                f"PROVIDE(avs_cb = {shared.ARENA + 0x3d0c:#x});",
                f".avs_rset {shared.ARENA + 0x3d10:#x} : {{ *(.bss.s_random_seq_num_set) }}",
                f"PROVIDE(s_random_seq_num_set = {shared.ARENA + 0x3d10:#x});",
                f".avs_gseq {shared.ARENA + 0x3d14:#x} : {{ *(.data.s_global_vendor_seq) }}",
                f"PROVIDE(s_global_vendor_seq = {shared.ARENA + 0x3d14:#x});",
                f"PROVIDE(ieee80211_ethbroadcast = {shared.ARENA + 0x3d20:#x});",
                f".off_ctx {shared.ARENA + 0x3d40:#x} : {{ *(.bss.g_offchan_ctx) }}",
                f"PROVIDE(g_offchan_ctx = {shared.ARENA + 0x3d40:#x});",
                f".off_opid {shared.ARENA + 0x3d60:#x} : {{ *(.bss.g_offchan_current_op_id) }}",
                f"PROVIDE(g_offchan_current_op_id = {shared.ARENA + 0x3d60:#x});",
                f".off_life {shared.ARENA + 0x3d64:#x} : {{ *(.bss.g_offchan_packet_lifetime) }}",
                f"PROVIDE(g_offchan_packet_lifetime = {shared.ARENA + 0x3d64:#x});",
                f".off_txin {shared.ARENA + 0x3d68:#x} : {{ *(.bss.offchan_tx_progress_in) }}",
                f"PROVIDE(offchan_tx_progress_in = {shared.ARENA + 0x3d68:#x});",
                f".off_seq {shared.ARENA + 0x3d6c:#x} : {{ *(.data.s_global_offchan_seq) }}",
                f"PROVIDE(s_global_offchan_seq = {shared.ARENA + 0x3d6c:#x});",
                f"PROVIDE(g_mt = {shared.ARENA + 0x3d80:#x});",
                f"PROVIDE(regdomain_table = {shared.ARENA + 0x3400:#x});",
                f"PROVIDE(regulatory_data = {shared.ARENA + 0x3500:#x});"]
    for symbol, section, _, offset in SCAN_STORAGE:
        address = shared.ARENA + offset
        sections.extend([f".fixture_{symbol} {address:#x} : {{ *({section}) }}",
                         f"PROVIDE({symbol} = {address:#x});"])
    libc = HERE.parents[1] / "tools" / "leaf-campaign" / "support.S"
    subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", libc, "-o", "libc.o"],
                   cwd=directory, check=True)
    support = []
    family = TARGETS[name][3]
    if family in ("leaf", "country", "regdomain", "regdomain_tail", "rate_tail", "phy", "regdomain_cb", "chm_cb", "wave5", "wave6", "wave7", "wave8", "wave9", "wave10", "wave11", "wave13", "wave14", "wave15", "wave16", "wave17", "wave18", "wave19", "wave20", "wave21", "wave22", "wave23", "wave24", "wave25", "wave26", "wave27", "wave28", "wave29", "wave30", "wave31", "wave39", "wave40", "wave41", "wave42", "wave43", "wave44", "wave45", "wave46", "wave47", "wave48", "wave49", "wave50", "wave51", "wave52", "wave53", "wave54", "wave55", "wave56", "wave57", "wave58", "scan_beacon"):
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", HERE / "support.S", "-o", "extra.o"],
                       cwd=directory, check=True)
        support.extend(["extra.o", "libc.o"])
    if family == "regdomain_tail":
        # Force both images through the controlled support.S callbacks instead
        # of allowing the retail target to bind to its same-member helpers.
        remove_member = runpy.run_path(str(REMOVE))["remove_member"]
        callees = {
            "ieee80211_regdomain_chan_in_range": {
                "ieee80211_regdomain_min_chan", "ieee80211_regdomain_max_chan"},
            "ieee80211_regdomain_check_channel": {
                "ieee80211_regdomain_chan_in_range"},
            "ieee80211_regdomain_check_ap_channel": {
                "ieee80211_regdomain_ap_min_chan", "ieee80211_regdomain_ap_max_chan"},
        }[name]
        remove_member(shared.sdk_archive(), directory / "retail.o", member,
                      {callee: ".text." + callee for callee in callees},
                      "ar", tool("objcopy"))
    if family == "rate_tail":
        import rate_tail_callbacks
        (directory / "rate_tail_callbacks.S").write_text(rate_tail_callbacks.stub_asm())
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c",
                        "rate_tail_callbacks.S", "-o", "rate_tail_callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "rate_tail_callbacks.o")
        sections.append(f".rate_tail_callbacks {rate_tail_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.rate_tail_callbacks)) }}")
    if family == "wave26":
        w26_locals = {
            "ieee80211_is_action_category_robust", "sta_assoc_comeback",
            "sta_sa_query_timeout", "sta_try_sa_query",
        }
        if name in w26_locals:
            subprocess.run([tool("objcopy"), "--globalize-symbol=" + name, directory / "retail.o"], check=True)
        w26_per_target = {
            "send_wake_null_timeout": {"ieee80211_timer_process"},
            "sta_assoc_comeback": {"ieee80211_timer_process"},
            "sta_sa_query_timeout": {"ieee80211_timer_process"},
            "sta_try_sa_query": {"ieee80211_timer_process"},
            "wifi_sta_reg_rxcb": set(),
            "sta_get_owe_data": set(),
            "sta_is_11r_enabled": set(),
            "sta_is_bss_max_idle_enabled": set(),
            "sta_is_wifi_ent_enabled": set(),
            "sta_recv_ctl": {"ieee80211_recv_bar"},
            "sta_support_auto_mode_connect_passive_channel_hidden_ap": set(),
            "ieee80211_parse_obss_scan_param": set(),
            "sta_rx_cb": {"sta_input"},
            "wifi_sta_reg_eapol_txdone_cb": {"ic_register_tx_cb", "sta_eapol_txdone_cb"},
            "ieee80211_is_action_category_robust": set(),
            "send_wake_null_timeout_process": {"is_off_channel", "pm_enable_send_wake_null_on_channel", "pm_send_nullfunc"},
            "sta_is_wpa3_enabled": set(),
            "reset_cs_thres": {"set_rx_sense"},
            "ieee80211_sta_tx_disconnect_cb": {"wifi_event_post"},
            "sta_michael_mic_failure": {"wifi_log", "mic_fail_cb"},
            "ieee80211_wme_standard_ac_to_esp_ac": {"wifi_log"},
            "ieee80211_set_bss_max_idle_period": {"wifi_log"},
            "sta_auth_ft": {"wifi_log", "ieee80211_sta_new_state"},
            "sta_update_power_off_reset_flag": {"wifi_nvs_get", "wifi_nvs_compare_cfg_diff", "wifi_nvs_set", "wifi_nvs_commit"},
            "update_cs_thres": {"set_rx_sense"},
            "sta_retry_assoc": {"sta_is_wpa3_enabled", "ieee80211_sta_new_state", "osi_timer_disarm_cb", "osi_timer_done_cb", "wpa_cb_0"},
            "ieee80211_parse_wmeparams": {"ieee80211_wme_standard_ac_to_esp_ac"},
            "sta_bip_check": {"ieee80211w_get_active_igtk_key_id", "ieee80211_is_action_category_robust", "ieee80211_crypto_gmac_decrypt", "ieee80211_crypto_aes_128_cmac_decrypt"},
            "sta_sa_query_process_timeout": {"wifi_log", "ieee80211_sta_new_state", "osi_timer_disarm_cb", "osi_timer_done_cb"},
            "wifi_station_start": {"hal_enable_sta_tsf", "wifi_log", "ic_set_vif", "wifi_event_post", "wpa_cb_0"},
            "wifi_station_stop": {"ftm_initiator_cleanup", "wifi_log", "wifi_disconnect_process", "wifi_event_post", "ic_set_vif", "hal_disable_sta_tsf", "clear_bss_queue", "wpa_cb_1"},
            "sta_eapol_txdone_cb": {"ieee80211_get_key", "eapol_txdone_cb"},
            "sta_auth_open": {"wifi_log", "ieee80211_sta_new_state", "ieee80211_send_mgmt"},
            "sta_try_sa_query_process": {"wifi_log", "sta_sa_query_timeout", "sta_try_sa_query", "ieee80211_send_action", "sta_sa_query_process_timeout", "osi_timer_disarm_cb", "osi_timer_done_cb", "osi_timer_setfn_cb", "osi_timer_arm_cb", "osi_get_random_cb"},
            "sta_auth_shared": {"wifi_log", "ieee80211_send_mgmt", "ieee80211_sta_new_state", "ieee80211_alloc_challenge", "osi_free_cb"},
            "sta_auth_sae": {"sta_is_wpa3_enabled", "ieee80211_send_mgmt", "pm_on_coex_schm_status_config", "pm_on_coex_schm_process_restart", "cnx_auth_timeout", "ieee80211_sta_new_state", "osi_timer_disarm_cb", "osi_timer_done_cb", "osi_timer_setfn_cb", "osi_timer_arm_cb", "osi_coex_cb", "wpa_cb_2"},
            "sta_rx_eapol": {"wifi_log", "osi_timer_disarm_cb", "osi_timer_done_cb", "osi_led_cb", "wpa_cb_0", "wpa_cb_1", "wpa_cb_2", "wpa_cb_3"},
            "sta_rx_csa": {"chm_get_band_from_chan", "cnx_csa_fn", "wifi_log", "wifi_mesh_event_post", "osi_timer_disarm_cb", "osi_timer_done_cb", "osi_timer_setfn_cb", "osi_timer_arm_cb"},
            "sta_input": {"check_bss_queue", "ic_ebuf_recycle_rx", "ieee80211_ampdu_reorder", "ieee80211_crypto_decap", "ieee80211_decap", "ieee80211_decap_amsdu", "ieee80211_gettid", "pm_hmac_rx_data_process", "sta_bip_check", "sta_recv_ctl", "sta_recv_mgmt", "sta_rx_eapol", "wifi_log", "osi_timer_arm_cb", "mesh_cb_0", "mesh_cb_1", "mesh_rxcb_fn", "sta_rxcb_fn"},
            "sta_recv_assoc": {"ic_update_sta_tsf", "ieee80211_find_ie", "ieee80211_ht_node_init", "ieee80211_ht_updateparams", "ieee80211_is_lr_only", "ieee80211_parse_obss_scan_param", "ieee80211_parse_wmeparams", "ieee80211_set_bss_max_idle_period", "ieee80211_set_shortslottime", "ieee80211_setup_basic_htrates", "ieee80211_setup_htrates", "ieee80211_setup_lr_rates", "ieee80211_setup_phy_mode", "ieee80211_setup_rates", "ieee80211_sta_new_state", "ieee80211_wme_updateparams", "sta_assoc_comeback", "sta_is_bss_max_idle_enabled", "wifi_log", "wifi_set_rx_policy", "osi_timer_disarm_cb", "osi_timer_done_cb", "osi_timer_setfn_cb", "osi_timer_arm_us_cb", "mesh_cb_1", "mesh_cb_2", "mesh_cb_3", "mesh_apply_extra_cb", "wpa_cb_2", "vendor_ie_cb", "vendor_ie_cb2"},
            "sta_recv_mgmt": {"cnx_beacon_timeout_process", "get_iav_key", "ic_update_sta_tsf", "ieee80211_ccmp_decrypt", "ieee80211_decrypt_espnow_pkt", "ieee80211_is_action_category_robust", "ieee80211_parse_action", "ieee80211_parse_beacon", "ieee80211_recv_action", "ieee80211_sta_is_connected", "ieee80211_sta_new_state", "offchan_in_progress", "offchan_recv_action", "pm_on_probe_resp_rx", "pm_send_probe_stop", "scan_parse_beacon", "sta_auth_ft", "sta_auth_open", "sta_auth_sae", "sta_auth_shared", "sta_recv_assoc", "sta_rx_csa", "sta_try_sa_query_process", "update_cs_thres", "wifi_disconnect_process", "wifi_get_macaddr", "wifi_log", "wifi_mesh_event_post", "osi_timer_disarm_cb", "osi_timer_arm_cb", "osi_timer_done_cb", "osi_led_cb", "wpa_cb_2", "mesh_cb_0", "mesh_cb_1", "mesh_cb_2"},
            "ieee80211_sta_new_state": {"cnx_add_to_blacklist", "cnx_assoc_timeout", "cnx_auth_done", "cnx_auth_timeout", "cnx_connect_next_ap", "cnx_remove_all_rc", "cnx_sta_associated", "cnx_sta_leave", "hal_crypto_enable", "ic_del_ptk_and_gtk_alg", "ic_get_ptk_alg", "ieee80211_send_mgmt", "mesh_sta_auth_expire_time", "pm_coex_set_reconnect_policy", "pm_on_coex_schm_process_restart", "pm_on_coex_schm_status_config", "pm_send_probe_stop", "pm_wake_done", "pm_wake_up", "send_wake_null_timeout", "sta_update_power_off_reset_flag", "wifi_event_post", "wifi_log", "wifi_nvs_get", "wifi_nvs_reset_current_ap_info", "wifi_sta_get_prof_password", "wl_clear_ap_no_lr", "osi_timer_disarm_cb", "osi_timer_done_cb", "osi_timer_setfn_cb", "osi_timer_arm_cb", "osi_coex_cb", "osi_led_cb", "wpa_cb_0", "wpa_cb_1", "wpa_cb_2", "wpa_cb_3"},
        }
        selected = w26_per_target.get(name, set(wave26_callbacks.CALLBACKS) - {name})
        same_member = selected & {
            "sta_input", "sta_eapol_txdone_cb", "ieee80211_is_action_category_robust",
            "ieee80211_parse_obss_scan_param", "ieee80211_parse_wmeparams",
            "ieee80211_set_bss_max_idle_period", "ieee80211_sta_new_state",
            "ieee80211_sta_tx_disconnect_cb", "ieee80211_wme_standard_ac_to_esp_ac",
            "reset_cs_thres", "send_wake_null_timeout", "send_wake_null_timeout_process",
            "sta_assoc_comeback", "sta_auth_ft", "sta_auth_open", "sta_auth_sae",
            "sta_auth_shared", "sta_bip_check", "sta_is_bss_max_idle_enabled",
            "sta_is_wpa3_enabled", "sta_michael_mic_failure", "sta_recv_assoc",
            "sta_recv_ctl", "sta_recv_mgmt", "sta_rx_csa", "sta_rx_eapol",
            "sta_sa_query_process_timeout", "sta_sa_query_timeout",
            "sta_try_sa_query", "sta_try_sa_query_process",
            "sta_update_power_off_reset_flag", "update_cs_thres",
        }
        if same_member:
            obj_path = directory / "retail.o"
            image = bytearray(obj_path.read_bytes())
            with obj_path.open("rb") as stream:
                elf = shared.ELFFile(stream)
                symtab = elf.get_section_by_name(".symtab")
                rm_secs = []
                for idx, sym in enumerate(symtab.iter_symbols()):
                    if sym.name in same_member and sym["st_shndx"] != "SHN_UNDEF":
                        sec = elf.get_section(sym["st_shndx"])
                        entry = sym.entry.copy()
                        entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                        pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                        image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None:
                                rm_secs.extend(["--remove-section", ro_name])
            obj_path.write_bytes(image)
            if rm_secs:
                subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
            if name == "wifi_station_get_config_local":
                subprocess.run([tool("objcopy"), "--globalize-symbol", name, obj_path], check=True)
        (directory / "w26callbacks.S").write_text(wave26_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w26callbacks.S", "-o", "w26callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w26callbacks.o")
        sections.extend([
            f".wave26_callbacks {wave26_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave26_callbacks)) }}",
            f"PROVIDE(g_hmac_cnt = {shared.ARENA + 0x3380:#x});",
            f"PROVIDE(gScanStruct = {shared.ARENA + 0x3400:#x});",
            f"PROVIDE(g_chm = {shared.ARENA + 0x3480:#x});",
            f"PROVIDE(g_scan = {shared.ARENA + 0x3484:#x});",
            f"PROVIDE(g_mesh_is_root = {shared.ARENA + 0x3488:#x});",
            f"PROVIDE(g_misc_nvs = {shared.ARENA + 0x348c:#x});",
            f"PROVIDE(mesh_rxcb = {shared.ARENA + 0x3490:#x});",
            f"PROVIDE(ccmp = {shared.ARENA + 0x35c0:#x});",
            f"PROVIDE(ieee80211_ethbroadcast = {shared.ARENA + 0x35e0:#x});",
            f"PROVIDE(g_cnxMgr = {shared.ARENA + 0x2000:#x});",
            f"PROVIDE(esp_mesh_quick_funcs = {shared.ARENA + 0x3540:#x});",
            f".w26_sta_rxcb {shared.ARENA + 0x3600:#x} : {{ *(.bss.sta_rxcb) }}",
            f"PROVIDE(sta_rxcb = {shared.ARENA + 0x3600:#x});",
            f".w26_eapol_cb {shared.ARENA + 0x3604:#x} : {{ *(.bss.s_eapol_txdone_cb) }}",
            f"PROVIDE(s_eapol_txdone_cb = {shared.ARENA + 0x3604:#x});",
            f".w26_disc_pend {shared.ARENA + 0x3608:#x} : {{ *(.bss.s_disconnect_evt_pending) }}",
            f"PROVIDE(s_disconnect_evt_pending = {shared.ARENA + 0x3608:#x});",
            f".w26_disc_evt {shared.ARENA + 0x3610:#x} : {{ *(.bss.s_pending_disconnect_evt) }}",
            f"PROVIDE(s_pending_disconnect_evt = {shared.ARENA + 0x3610:#x});",
            f".w26_dyn_cs {shared.ARENA + 0x3640:#x} : {{ *(.data.g_dynamic_cs) }}",
            f"PROVIDE(g_dynamic_cs = {shared.ARENA + 0x3640:#x});",
            f".w26_send_deauth {shared.ARENA + 0x3650:#x} : {{ *(.data.send_deauth) }}",
            f"PROVIDE(send_deauth = {shared.ARENA + 0x3650:#x});",
            f".w26_wake_timer {shared.ARENA + 0x3654:#x} : {{ *(.bss.send_wake_null_timer) }}",
            f"PROVIDE(send_wake_null_timer = {shared.ARENA + 0x3654:#x});",
            f".w26_csa_timer {shared.ARENA + 0x3668:#x} : {{ *(.bss.sta_csa_timer) }}",
            f"PROVIDE(sta_csa_timer = {shared.ARENA + 0x3668:#x});",
            f".w26_dump_htc {shared.ARENA + 0x36a0:#x} : {{ *(.bss.esp_test_dump_htc) }}",
            f"PROVIDE(esp_test_dump_htc = {shared.ARENA + 0x36a0:#x});",
            f".w26_rssi_idx {shared.ARENA + 0x36a4:#x} : {{ *(.bss.rssi_index) }}",
            f"PROVIDE(rssi_index = {shared.ARENA + 0x36a4:#x});",
            f".w26_rssi_saved {shared.ARENA + 0x36a8:#x} : {{ *(.bss.rssi_saved) }}",
            f"PROVIDE(rssi_saved = {shared.ARENA + 0x36a8:#x});",
            f".w26_in_rssi {shared.ARENA + 0x36b0:#x} : {{ *(.bss.in_rssi_adjust) }}",
            f"PROVIDE(in_rssi_adjust = {shared.ARENA + 0x36b0:#x});",
        ])
    if family == "wave27":
        if name in ("add_appie", "ieee80211_vnd_ie_size.part.0"):
            subprocess.run([tool("objcopy"), f"--globalize-symbol={name}", directory / "retail.o"], check=True)
        w27_same_member = {
            "add_appie", "ieee80211_vnd_ie_size", "ieee80211_vnd_ie_size.part.0",
            "ieee80211_vnd_lora_ie_size", "ieee80211_is_tx_allowed", "ieee80211_output_do",
            "ieee80211_output_process", "ieee80211_encap_amsdu", "ieee80211_recycle_cache_eb",
            "ieee80211_post_hmac_tx", "ieee80211_alloc_tx_buf", "ieee80211_wapi_alloc_tx_buf",
            "is_wapi_alloc_tx_buf", "ieee80211_set_tx_pti", "ieee80211_set_tx_desc",
            "ieee80211_align_eb", "ieee80211_amsdu_length_check", "ieee80211_amsdu_adjust_last_length",
            "ieee80211_get_robustmgtframe", "ieee80211_alloc_deauth", "ieee80211_alloc_proberesp",
            "ieee80211_beacon_construct", "ieee80211_assoc_req_construct", "ieee80211_assoc_resp_construct",
            "ieee80211_send_mgmt", "ieee80211_send_setup", "ieee80211_encap_esfbuf",
            "ieee80211_add_assoc_req_ies", "ieee80211_add_assoc_resp_ies", "ieee80211_add_probe_req_ies",
            "ieee80211_add_beacon_app_ies", "ieee80211_add_probe_resp_app_ies", "ieee80211_add_tie_param",
            "ieee80211_add_bss_max_idle", "ieee80211_add_dh_param", "wifi_is_started",
            "ieee80211_add_csa", "ieee80211_add_dsparams", "ieee80211_add_rates",
            "ieee80211_add_supportedchannels", "ieee80211_add_xrates",
            "ieee80211_search_node", "ieee80211_classify", "get_wifi_internal_state",
            "ieee80211_encap_null_data", "ieee80211_encap_keep_alive_data",
            "ieee80211_raw_frame_sanity_check", "ieee80211_auth_construct",
            "ieee80211_deauth_construct", "ieee80211_disassoc_construct",
            "ieee80211_mgmt_output",
            "ieee80211_amsdu_send_check", "ieee80211_amsdu_encap_check",
            "ieee80211_amsdu_adjust_head", "ieee80211_setup_robust_mgmtframe",
            "ieee80211_output_pending_eb", "ieee80211_output_raw_process",
            "ieee80211_copy_eb_header", "ieee80211_vnd_ie_set",
            "ieee80211_vnd_lora_ie_set", "ieee80211_getcapinfo",
            "ieee80211_add_extcap", "ieee80211_add_wme_param",
        }
        selected = set(wave27_callbacks.CALLBACKS) - {name}
        same_member = selected & w27_same_member
        if same_member:
            obj_path = directory / "retail.o"
            image = bytearray(obj_path.read_bytes())
            with obj_path.open("rb") as stream:
                elf = shared.ELFFile(stream)
                symtab = elf.get_section_by_name(".symtab")
                rm_secs = []
                for idx, sym in enumerate(symtab.iter_symbols()):
                    if sym.name in same_member and sym["st_shndx"] != "SHN_UNDEF":
                        sec = elf.get_section(sym["st_shndx"])
                        entry = sym.entry.copy()
                        entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                        pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                        image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None:
                                rm_secs.extend(["--remove-section", ro_name])
            obj_path.write_bytes(image)
            if rm_secs:
                subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
            if name == "wifi_station_get_config_local":
                subprocess.run([tool("objcopy"), "--globalize-symbol", name, obj_path], check=True)
        (directory / "w27callbacks.S").write_text(wave27_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w27callbacks.S", "-o", "w27callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w27callbacks.o")
        sections.extend([
            f".wave27_callbacks {wave27_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave27_callbacks)) }}",
            f"PROVIDE(s_encap_amsdu_func = {shared.ARENA + 0x3600:#x});",
            f"PROVIDE(s_netstack_free = {shared.ARENA + 0x3604:#x});",
            f"PROVIDE(g_wifi_global_lock = {shared.ARENA + 0x3608:#x});",
            f".w27_netstack_ref {shared.ARENA + 0x3610:#x} : {{ *(.bss.s_netstack_ref) }}",
            f"PROVIDE(s_netstack_ref = {shared.ARENA + 0x3610:#x});",
            f".w27_tx_cacheq {shared.ARENA + 0x3614:#x} : {{ *(.bss.s_tx_cacheq) }}",
            f"PROVIDE(s_tx_cacheq = {shared.ARENA + 0x3614:#x});",
            f".w27_len_dh_ie {shared.ARENA + 0x361c:#x} : {{ *(.bss.len_dh_ie) }}",
            f"PROVIDE(len_dh_ie = {shared.ARENA + 0x361c:#x});",
            f".w27_he_dcm {shared.ARENA + 0x361d:#x} : {{ *(.bss.he_dcm_max_constellation_tx) }}",
            f"PROVIDE(he_dcm_max_constellation_tx = {shared.ARENA + 0x361d:#x});",
            f".w27_raw_seq {shared.ARENA + 0x361e:#x} : {{ *(.data.s_raw_seq.0) *(.data.s_raw_seq) }}",
        ])
    if family == "wave28":
        w28_locals = {
            "mgd_probe_send_timeout", "cnx_beacon_timeout", "update_ic_params_using_bss.part.0",
            "cnx_traverse_rc_lis_done", "cnx_sta_pm.part.0", "cnx_cal_rc_util", "cnx_get_next_rc",
            "cnx_probe_rc_tx_cb", "cnx_probe_rc", "cnx_owe_resync_data", "cnx_connect_op",
            "cnx_connect_to_bss", "cnx_choose_rc", "cnx_do_handoff",
        }
        if name in w28_locals:
            subprocess.run([tool("objcopy"), f"--globalize-symbol={name}", directory / "retail.o"], check=True)
        w28_same_member = {
            "_cnx_start_connect_without_scan", "cnx_add_to_blacklist",
            "cnx_beacon_timeout", "cnx_bss_init", "cnx_cal_rc_util",
            "cnx_can_do_obss_scan", "cnx_check_bssid_in_blacklist",
            "cnx_choose_rc", "cnx_clear_blacklist",
            "cnx_connect_next_ap_timeout", "cnx_connect_op",
            "cnx_connect_to_bss", "cnx_csa_fn", "cnx_do_handoff",
            "cnx_get_next_rc", "cnx_handshake_timeout", "cnx_node_leave",
            "cnx_node_remove", "cnx_obss_scan", "cnx_obss_scan_done_cb",
            "cnx_obss_scan_timeout", "cnx_owe_resync_data", "cnx_probe_rc",
            "cnx_probe_rc_tx_cb", "cnx_rc_search", "cnx_rc_update_state_metric",
            "cnx_remove_all_rc", "cnx_remove_from_blacklist", "cnx_remove_rc",
            "cnx_remove_rc_except", "cnx_softap_csa", "cnx_sta_connect_led_timer_cb",
            "cnx_sta_pm.part.0", "cnx_start_handoff_cb", "cnx_start_obss_scan",
            "cnx_traverse_rc_lis_done", "cnx_validate_owe_bss", "ic_set_sta",
            "mgd_probe_send_timeout", "send_ap_probe", "update_ic_params_using_bss.part.0",
        }
        selected = set(wave28_callbacks.CALLBACKS) - {name}
        same_member = selected & w28_same_member
        if same_member:
            obj_path = directory / "retail.o"
            image = bytearray(obj_path.read_bytes())
            with obj_path.open("rb") as stream:
                elf = shared.ELFFile(stream)
                symtab = elf.get_section_by_name(".symtab")
                rm_secs = []
                for idx, sym in enumerate(symtab.iter_symbols()):
                    if sym.name in same_member and sym["st_shndx"] != "SHN_UNDEF":
                        sec = elf.get_section(sym["st_shndx"])
                        entry = sym.entry.copy()
                        entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                        pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                        image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None:
                                rm_secs.extend(["--remove-section", ro_name])
            obj_path.write_bytes(image)
            if rm_secs:
                subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
            if name == "wifi_station_get_config_local":
                subprocess.run([tool("objcopy"), "--globalize-symbol", name, obj_path], check=True)
        (directory / "w28callbacks.S").write_text(wave28_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w28callbacks.S", "-o", "w28callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w28callbacks.o")
        sections.extend([
            f".wave28_callbacks {wave28_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave28_callbacks)) }}",
            f".w28_cnxmgr {shared.ARENA + 0x2000:#x} : {{ *(.bss.g_cnxMgr) }}",
            f"PROVIDE(g_cnxMgr = {shared.ARENA + 0x2000:#x});",
            f"PROVIDE(gScanStruct = {shared.ARENA + 0x3200:#x});",
            f".w28_probe_cb {shared.ARENA + 0x3400:#x} : {{ *(.bss.g_cnx_probe_rc_list_cb) }}",
            f"PROVIDE(g_cnx_probe_rc_list_cb = {shared.ARENA + 0x3400:#x});",
            f".w28_ap_no_lr {shared.ARENA + 0x3404:#x} : {{ *(.bss.ap_no_lr) }}",
            f"PROVIDE(ap_no_lr = {shared.ARENA + 0x3404:#x});",
            f".w28_auth_inc {shared.ARENA + 0x3405:#x} : {{ *(.bss.g_authmode_incompatible) }}",
            f"PROVIDE(g_authmode_incompatible = {shared.ARENA + 0x3405:#x});",
            f".w28_auth_thr {shared.ARENA + 0x3f80:#x} : {{ *(.bss.g_authmode_threshold_failure) }}",
            f".w28_bl_flag {shared.ARENA + 0x3407:#x} : {{ *(.bss.g_in_blacklist_flag) }}",
            f"PROVIDE(g_in_blacklist_flag = {shared.ARENA + 0x3407:#x});",
            f".w28_bl_again {shared.ARENA + 0x3408:#x} : {{ *(.bss.g_in_blacklist_scanned_again) }}",
            f"PROVIDE(g_in_blacklist_scanned_again = {shared.ARENA + 0x3408:#x});",
            f".w28_rssi_thr {shared.ARENA + 0x3409:#x} : {{ *(.bss.g_rssi_threshold_failure) }}",
            f"PROVIDE(g_rssi_threshold_failure = {shared.ARENA + 0x3409:#x});",
            f".w28_sta_conn {shared.ARENA + 0x85c:#x} : {{ *(.dram1.2) }}",
            f".w28_conn_sync {shared.ARENA + 0x340b:#x} : {{ *(.bss.is_connected_sync) }}",
            f"PROVIDE(is_connected_sync = {shared.ARENA + 0x340b:#x});",
            f".w28_join_deny {shared.ARENA + 0x340c:#x} : {{ *(.data.join_deny_flag) }}",
            f"PROVIDE(join_deny_flag = {shared.ARENA + 0x340c:#x});",
            f".w28_txseq {shared.ARENA + 0x340e:#x} : {{ *(.bss.s_sta_last_start_txseq) }}",
            f"PROVIDE(s_sta_last_start_txseq = {shared.ARENA + 0x340e:#x});",
            f".w28_csa_bss {shared.ARENA + 0x3410:#x} : {{ *(.bss.s_csa_timer_bss) }}",
            f"PROVIDE(s_csa_timer_bss = {shared.ARENA + 0x3410:#x});",
            f".w28_csa_tmr {shared.ARENA + 0x3420:#x} : {{ *(.bss.cnx_csa_timer) }}",
            f"PROVIDE(cnx_csa_timer = {shared.ARENA + 0x3420:#x});",
            f".w28_sta_tmr {shared.ARENA + 0x3440:#x} : {{ *(.bss.sta_con_timer) }}",
            f"PROVIDE(sta_con_timer = {shared.ARENA + 0x3440:#x});",
            f"PROVIDE(g_wifi_global_lock = {shared.ARENA + 0x3608:#x});",
            f"PROVIDE(sta_csa_timer = {shared.ARENA + 0x3668:#x});",
            f"PROVIDE(g_mesh_self_organized = {shared.ARENA + 0x367d:#x});",
        ])
    if family == "wave29":
        selected = set(wave29_callbacks.CALLBACKS) - {name}
        if selected:
            obj_path = directory / "retail.o"
            image = bytearray(obj_path.read_bytes())
            with obj_path.open("rb") as stream:
                elf = shared.ELFFile(stream)
                symtab = elf.get_section_by_name(".symtab")
                rm_secs = []
                for idx, sym in enumerate(symtab.iter_symbols()):
                    if sym.name in selected and sym["st_shndx"] != "SHN_UNDEF":
                        sec = elf.get_section(sym["st_shndx"])
                        entry = sym.entry.copy()
                        entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                        pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                        image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None:
                                rm_secs.extend(["--remove-section", ro_name])
            obj_path.write_bytes(image)
            if rm_secs:
                subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
            if name == "wifi_station_get_config_local":
                subprocess.run([tool("objcopy"), "--globalize-symbol", name, obj_path], check=True)
        (directory / "w29callbacks.S").write_text(wave29_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w29callbacks.S", "-o", "w29callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w29callbacks.o")
        sections.extend([
            f".wave29_callbacks {wave29_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave29_callbacks)) }}",
            f".w29_init_state {shared.ARENA + 0x3400:#x} : {{ *(.data.s_wifi_init_state) }}",
            f"PROVIDE(s_wifi_init_state = {shared.ARENA + 0x3400:#x});",
            f".w29_stop_prog {shared.ARENA + 0x3404:#x} : {{ *(.bss.s_wifi_stop_in_progress) }}",
            f"PROVIDE(s_wifi_stop_in_progress = {shared.ARENA + 0x3404:#x});",
            f".w29_api_lock {shared.ARENA + 0x3408:#x} : {{ *(.bss.s_wifi_api_lock) }}",
            f"PROVIDE(s_wifi_api_lock = {shared.ARENA + 0x3408:#x});",
            f".w29_evt_mask {shared.ARENA + 0x340c:#x} : {{ *(.data.g_wifi_event_mask) }}",
            f"PROVIDE(g_wifi_event_mask = {shared.ARENA + 0x340c:#x});",
            f"PROVIDE(wifi_sta_rx_probe_req = {shared.ARENA + 0x3410:#x});",
            f"PROVIDE(g_mac_sleep_en = {shared.ARENA + 0x3414:#x});",
            f"PROVIDE(g_log_level = {shared.ARENA + 0x3418:#x});",
            f"PROVIDE(map_assoc_expire = {shared.ARENA + 0x341c:#x});",
            f"PROVIDE(g_mesh_root_conflicts_allowed = {shared.ARENA + 0x3420:#x});",
            f"PROVIDE(g_intr_lock_mux = {shared.ARENA + 0x3424:#x});",
            f"PROVIDE(WIFI_EVENT = {shared.ARENA + 0x3428:#x});",
            f"PROVIDE(g_log_mod = {shared.ARENA + 0x3440:#x});",
            f".w29_mesh_evt {shared.ARENA + 0x3460:#x} : {{ *(.data.WIFI_MESH_EVENT) }}",
            f"PROVIDE(WIFI_MESH_EVENT = {shared.ARENA + 0x3460:#x});",
            f".w29_md5_osi {shared.ARENA + 0x3464:#x} : {{ *(.data.g_wifi_osi_funcs_md5) }}",
            f"PROVIDE(g_wifi_osi_funcs_md5 = {shared.ARENA + 0x3464:#x});",
            f".w29_md5_cry {shared.ARENA + 0x3468:#x} : {{ *(.data.g_wifi_crypto_funcs_md5) }}",
            f"PROVIDE(g_wifi_crypto_funcs_md5 = {shared.ARENA + 0x3468:#x});",
            f".w29_md5_typ {shared.ARENA + 0x346c:#x} : {{ *(.data.g_wifi_type_md5) }}",
            f"PROVIDE(g_wifi_type_md5 = {shared.ARENA + 0x346c:#x});",
            f".w29_md5_ew {shared.ARENA + 0x3470:#x} : {{ *(.data.g_esp_wifi_md5) }}",
            f"PROVIDE(g_esp_wifi_md5 = {shared.ARENA + 0x3470:#x});",
            f".w29_md5_he {shared.ARENA + 0x3474:#x} : {{ *(.data.g_esp_wifi_he_md5) }}",
            f"PROVIDE(g_esp_wifi_he_md5 = {shared.ARENA + 0x3474:#x});",
            f".w29_md5_het {shared.ARENA + 0x3478:#x} : {{ *(.data.g_wifi_he_type_md5) }}",
            f"PROVIDE(g_wifi_he_type_md5 = {shared.ARENA + 0x3478:#x});",
            f".w29_token {shared.ARENA + 0x347c:#x} : {{ *(.bss.token.0) }}",
            f"PROVIDE(ieee80211_api_token = {shared.ARENA + 0x347c:#x});",
            f".w29_data_init {shared.ARENA + 0x3480:#x} : {{ *(.bss.s_net80211_data_init) }}",
            f"PROVIDE(s_net80211_data_init = {shared.ARENA + 0x3480:#x});",
            f".w29_mfetch {shared.ARENA + 0x3484:#x} : {{ *(.bss.s_mesh_fetch_num) }}",
            f"PROVIDE(s_mesh_fetch_num = {shared.ARENA + 0x3484:#x});",
            f".w29_msort_bss {shared.ARENA + 0x3488:#x} : {{ *(.bss.s_mesh_sort_bss) }}",
            f"PROVIDE(s_mesh_sort_bss = {shared.ARENA + 0x3488:#x});",
            f".w29_msort_num {shared.ARENA + 0x348c:#x} : {{ *(.bss.s_mesh_sort_num) }}",
            f"PROVIDE(s_mesh_sort_num = {shared.ARENA + 0x348c:#x});",
            f".w29_old_sid {shared.ARENA + 0x3494:#x} : {{ *(.bss.old_scan_id.2) }}",
            f"PROVIDE(ieee80211_api_old_scan_id = {shared.ARENA + 0x3494:#x});",
            f".w29_sort_bss {shared.ARENA + 0x3498:#x} : {{ *(.bss.sort_bss.1) }}",
            f"PROVIDE(ieee80211_api_sort_bss = {shared.ARENA + 0x3498:#x});",
            f"PROVIDE(esp_mesh_ps_duty = {shared.ARENA + 0x3490:#x});",
            f"PROVIDE(s_wifi_nvs = {shared.ARENA + 0x34a0:#x});",
            f"PROVIDE(gScanStruct = {shared.ARENA + 0x34a4:#x});",
            f"PROVIDE(gChmCxt = {shared.ARENA + 0x34a8:#x});",
            f"PROVIDE(g_ic_ptr = {shared.ARENA + 0x34ac:#x});",
            f"PROVIDE(g_hmac_cnt_ptr = {shared.ARENA + 0x34b0:#x});",
            f"PROVIDE(s_tx_cacheq = {shared.ARENA + 0x34b4:#x});",
            f"PROVIDE(g_tx_cacheq_ptr = {shared.ARENA + 0x34b8:#x});",
            f"PROVIDE(g_mac_sleep_en_ptr = {shared.ARENA + 0x34bc:#x});",
            f"PROVIDE(esp_mesh_quick_funcs = {shared.ARENA + 0x34c0:#x});",
            f"PROVIDE(g_esp_mesh_quick_funcs_ptr = {shared.ARENA + 0x34c4:#x});",
            f"PROVIDE(g_mesh_init_ps_type = {shared.ARENA + 0x34c8:#x});",
            f"PROVIDE(g_mesh_init_ps_type_ptr = {shared.ARENA + 0x34cc:#x});",
            f"PROVIDE(g_mesh_is_started = {shared.ARENA + 0x34d0:#x});",
            f"PROVIDE(g_mesh_is_started_ptr = {shared.ARENA + 0x34d4:#x});",
            f"PROVIDE(g_mesh_is_root_ptr = {shared.ARENA + 0x34d8:#x});",
            f"PROVIDE(g_mesh_topology = {shared.ARENA + 0x34dc:#x});",
            f"PROVIDE(g_mesh_topology_ptr = {shared.ARENA + 0x34e0:#x});",
        ])
    if family == "wave30":
        w30_locals = {
            "_do_wifi_disconnect", "is_valid_sta_mac", "scan_done_restore_mac_wrapper",
            "wifi_hw_mode_switch", "wifi_phy_bw_is_valid", "wifi_pmk_is_valid",
            "wifi_set_rmac_timer", "wifi_sta_set_random_macaddr",
            "wifi_station_set_config_local_2", "wifi_stop_old_mode",
            "wifi_wps_start", "wifi_wps_stop",
        }
        subprocess.run([
            tool("objcopy"),
            "--redefine-sym=wifi_station_set_config_local_2.constprop.0=wifi_station_set_config_local_2",
            directory / "retail.o",
        ], check=True)
        # Retail functions a log-hook re-entry runs (log_reentry.NESTED): kept out of the stubs.
        nested = log_reentry.NESTED.get(name, ())
        selected = set(wave30_callbacks.CALLBACKS) - {name} - set(nested)
        if selected:
            obj_path = directory / "retail.o"
            image = bytearray(obj_path.read_bytes())
            with obj_path.open("rb") as stream:
                elf = shared.ELFFile(stream)
                symtab = elf.get_section_by_name(".symtab")
                rm_secs = []
                for idx, sym in enumerate(symtab.iter_symbols()):
                    if sym.name in selected and sym["st_shndx"] != "SHN_UNDEF":
                        sec = elf.get_section(sym["st_shndx"])
                        entry = sym.entry.copy()
                        entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                        pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                        image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None:
                                rm_secs.extend(["--remove-section", ro_name])
            obj_path.write_bytes(image)
            if rm_secs:
                subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
            if name in w30_locals:
                subprocess.run([tool("objcopy"), "--globalize-symbol", name, obj_path], check=True)
        (directory / "w30callbacks.S").write_text(wave30_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w30callbacks.S", "-o", "w30callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w30callbacks.o")
        sections.extend([
            f".wave30_callbacks {wave30_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave30_callbacks)) }}",
            f".w30_mac_slp {shared.ARENA + 0x3400:#x} : {{ *(.bss.g_mac_sleep_en) }}",
            f"PROVIDE(g_mac_sleep_en = {shared.ARENA + 0x3400:#x});",
            f".w30_rmac_cb {shared.ARENA + 0x3404:#x} : {{ *(.bss.g_rmac_original_scan_cb) }}",
            f"PROVIDE(g_rmac_original_scan_cb = {shared.ARENA + 0x3404:#x});",
            f".w30_rmac_sv {shared.ARENA + 0x3408:#x} : {{ *(.bss.g_rmac_scan_saved) }}",
            f"PROVIDE(g_rmac_scan_saved = {shared.ARENA + 0x3408:#x});",
            f".w30_rmac_mc {shared.ARENA + 0x340c:#x} : {{ *(.bss.g_rmac_scan_saved_mac) }}",
            f"PROVIDE(g_rmac_scan_saved_mac = {shared.ARENA + 0x340c:#x});",
            f".w30_menucfg {shared.ARENA + 0x3740:#x} : {{ *(.bss.g_wifi_menuconfig) }}",
            f".w30_maclock {shared.ARENA + 0x3480:#x} : {{ *(.bss.mac_list_lock) }}",
            f"PROVIDE(mac_list_lock = {shared.ARENA + 0x3480:#x});",
            f".w30_mbssid {shared.ARENA + 0x3484:#x} : {{ *(.bss.mesh_router_bssid) }}",
            f"PROVIDE(mesh_router_bssid = {shared.ARENA + 0x3484:#x});",
            f".w30_ovwap {shared.ARENA + 0x348c:#x} : {{ *(.bss.overwrite_save_ap_id.0) }}",
            f"PROVIDE(overwrite_save_ap_id_0 = {shared.ARENA + 0x348c:#x});",
            f".w30_rmacen {shared.ARENA + 0x3490:#x} : {{ *(.bss.s_rmac_was_enabled) }}",
            f"PROVIDE(s_rmac_was_enabled = {shared.ARENA + 0x3490:#x});",
            f".w30_tskhdl {shared.ARENA + 0x3494:#x} : {{ *(.bss.s_wifi_task_hdl) }}",
            f"PROVIDE(s_wifi_task_hdl = {shared.ARENA + 0x3494:#x});",
            f".w30_wpa2st {shared.ARENA + 0x3498:#x} : {{ *(.bss.s_wpa2_start) }}",
            f"PROVIDE(s_wpa2_start = {shared.ARENA + 0x3498:#x});",
            f".w30_wpsst {shared.ARENA + 0x349c:#x} : {{ *(.bss.s_wps_start) }}",
            f"PROVIDE(s_wps_start = {shared.ARENA + 0x349c:#x});",
            f".w30_mconf {shared.ARENA + 0x34a0:#x} : {{ *(.data.g_mesh_root_conflicts_allowed) }}",
            f"PROVIDE(g_mesh_root_conflicts_allowed = {shared.ARENA + 0x34a0:#x});",
            f".w30_mapexp {shared.ARENA + 0x34a4:#x} : {{ *(.data.map_assoc_expire) }}",
            f"PROVIDE(map_assoc_expire = {shared.ARENA + 0x34a4:#x});",
            f".w30_ioctab {shared.ARENA + 0x34a8:#x} : {{ *(.data.s_ioctl_table) }}",
            f"PROVIDE(s_ioctl_table = {shared.ARENA + 0x34a8:#x});",
            f"PROVIDE(esp_mesh_quick_funcs = {shared.ARENA + 0x3500:#x});",
            f"PROVIDE(g_wifi_event_mask = {shared.ARENA + 0x3600:#x});",
            f"PROVIDE(g_wdev_last_desc_reset_ptr = {shared.ARENA + 0x3604:#x});",
            f"PROVIDE(g_wifi_global_lock = {shared.ARENA + 0x3608:#x});",
            f"PROVIDE(g_misc_nvs = {shared.ARENA + 0x3610:#x});",
            f"PROVIDE(g_log_mod = {shared.ARENA + 0x3620:#x});",
            f"PROVIDE(s_wifi_stop_in_progress = {shared.ARENA + 0x3640:#x});",
            f"PROVIDE(g_mesh_is_root = {shared.ARENA + 0x3644:#x});",
            f"PROVIDE(scannum = {shared.ARENA + 0x3648:#x});",
            f"PROVIDE(net80211_funcs = {shared.ARENA + 0x3650:#x});",
            f"PROVIDE(wpa_crypto_funcs = {shared.ARENA + 0x3654:#x});",
            f"PROVIDE(gScanStruct = {shared.ARENA + 0x3660:#x});",
            f"PROVIDE(g_cnxMgr = {shared.ARENA + 0x2000:#x});",
            f"PROVIDE(app_scan_params = {shared.ARENA + 0x3680:#x});",
        ])
        if nested:
            # After the fixed-address rules above, which log_reentry_nested checks its data against.
            sections.insert(0, log_reentry_nested(directory, name, nested, sections,
                                                  [o for o in support if (directory / o).is_file()]))
            extra_roots = (*extra_roots, nested[0])  # the entry; the others are its callees
            candidate_only.append("log_reentry_nested.o")
    if family == "wave31":
        w31_locals = {
            "RC_GetDuration",
            "pp_timer_resample",
            "pp_timer_coex_restart",
            "pp_timer_keep_alive",
            "pp_timer_beacon_monitor_tbtt",
            "pp_timer_beacon_monitor",
            "pp_timer_connectionless_wake_window",
            "pp_timer_connectionless_wake_interval",
            "pp_timer_disconnected_sleep_delay",
            "pp_timer_sleep_delay",
            "pp_timer_coex_slice",
            "pp_timer_active",
            "pp_timer_dream",
            "pp_timer_tbtt",
            "pp_timer_noise_check",
            "pm_beacon_offset_resample_timeout",
            "rc11BRate2SchedIdx",
            "rc11GRate2SchedIdx",
            "rc11NRate2SchedIdx",
            "rcBuildIndex",
            "trcResumeAmpdu",
            "trcStopAmpdu",
        }
        selected = set(wave31_callbacks.CALLBACKS) - {name}
        member = TARGETS[name][0]
        if member == "trc.o":
            subprocess.run([
                tool("objcopy"),
                "--redefine-sym=trcResumeAmpdu.constprop.0=trcResumeAmpdu",
                "--redefine-sym=trcStopAmpdu.constprop.0=trcStopAmpdu",
                directory / "retail.o",
            ], check=True)
        if name == "esf_buf_alloc":
            selected.discard("esf_buf_recycle")
        elif name == "esf_buf_recycle":
            selected.discard("esf_buf_alloc")
        if selected:
            obj_path = directory / "retail.o"
            image = bytearray(obj_path.read_bytes())
            with obj_path.open("rb") as stream:
                elf = shared.ELFFile(stream)
                symtab = elf.get_section_by_name(".symtab")
                rm_secs = []
                for idx, sym in enumerate(symtab.iter_symbols()):
                    if sym.name in selected and sym["st_shndx"] != "SHN_UNDEF":
                        sec = elf.get_section(sym["st_shndx"])
                        entry = sym.entry.copy()
                        entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                        pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                        image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None:
                                rm_secs.extend(["--remove-section", ro_name])
            obj_path.write_bytes(image)
            if member == "esf_buf.o" and name not in ("esf_buf_alloc", "esf_buf_recycle"):
                rm_secs.extend(["--remove-section", ".rodata"])
            if rm_secs:
                subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
            if name in w31_locals:
                subprocess.run([tool("objcopy"), "--globalize-symbol", name, obj_path], check=True)
        (directory / "w31callbacks.S").write_text(wave31_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w31callbacks.S", "-o", "w31callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w31callbacks.o")
        sections.extend([
            f".wave31_callbacks {wave31_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave31_callbacks)) }}",
            f".w31_misc_nvs {shared.ARENA + 0x84c:#x} : {{ *(.bss.g_misc_nvs) }}",
            f".w31_misc_init {shared.ARENA + 0x3404:#x} : {{ *(.bss.g_misc_nvs_init) }}",
            f"PROVIDE(g_misc_nvs_init = {shared.ARENA + 0x3404:#x});",
            f"PROVIDE(our_controls_ptr = {shared.ARENA + 0x3420:#x});",
            f"PROVIDE(ptr_beacon_offset_funcs = {shared.ARENA + 0x3430:#x});",
            f".w31_timer_post {shared.ARENA + 0x3434:#x} : {{ *(.bss.s_timer_post) }}",
            f"PROVIDE(s_timer_post = {shared.ARENA + 0x3434:#x});",
            f".w31_pp_timer_info {shared.ARENA + 0x3440:#x} : {{ *(.data.g_pp_timer_info) }}",
            f"PROVIDE(g_pp_timer_info = {shared.ARENA + 0x3440:#x});",
            f"PROVIDE(g_pm = {shared.ARENA + 0x2000:#x});",
            f"PROVIDE(g_pm_cfg = {shared.ARENA + 0x2400:#x});",
            f".w31_eb_list {shared.ARENA + 0x2600:#x} : {{ *(.data.g_eb_list_desc) }}",
            f"PROVIDE(g_eb_list_desc = {shared.ARENA + 0x2600:#x});",
            f".w31_eb_space {shared.ARENA + 0x2700:#x} : {{ *(.bss.eb_space) }}",
            f"PROVIDE(eb_space = {shared.ARENA + 0x2700:#x});",
            f".w31_eb_txdesc {shared.ARENA + 0x2800:#x} : {{ *(.dram1.2) }}" if member == "esf_buf.o" else "",
            f"PROVIDE(eb_txdesc_space = {shared.ARENA + 0x2800:#x});",
            f".w31_lmac_cnt {shared.ARENA + 0x2900:#x} : {{ *(.bss.g_lmac_cnt) }}",
            f"PROVIDE(g_lmac_cnt = {shared.ARENA + 0x2900:#x});",
            f".w31_pm_cnt {shared.ARENA + 0x2a00:#x} : {{ *(.bss.g_pm_cnt) }}",
            f"PROVIDE(g_pm_cnt = {shared.ARENA + 0x2a00:#x});",
            f".w31_t_old {shared.ARENA + 0x2a80:#x} : {{ *(.bss.s_t_old) }}",
            f"PROVIDE(s_t_old = {shared.ARENA + 0x2a80:#x});",
            f".w31_total {shared.ARENA + 0x2a84:#x} : {{ *(.bss.s_total) }}",
            f"PROVIDE(s_total = {shared.ARENA + 0x2a84:#x});",
            f".w31_gpio_cb {shared.ARENA + 0x2a88:#x} : {{ *(.dram1.2) }}" if member == "pp_debug.o" else "",
            f"PROVIDE(s_wifi_gpio_debug_cb = {shared.ARENA + 0x2a88:#x});",
            f"PROVIDE(wDevCtrl = {shared.ARENA + 0x2a90:#x});",
            f".w31_tbttstart {shared.ARENA + 0x2aa0:#x} : {{ *(.bss.s_tbttstart) }}",
            f"PROVIDE(s_tbttstart = {shared.ARENA + 0x2aa0:#x});",
            f".w31_ptr_bcn {shared.ARENA + 0x3430:#x} : {{ *(.dram1.19) }}" if member == "pm_beacon_offset.o" else "",
            f".w31_bcn_off {shared.ARENA + 0x2ab0:#x} : {{ *(.bss.s_pm_beacon_offset) }}",
            f"PROVIDE(s_pm_beacon_offset = {shared.ARENA + 0x2ab0:#x});",
            f".w31_bcn_cfg {shared.ARENA + 0x2b00:#x} : {{ *(.bss.s_pm_beacon_offset_config) }}",
            f"PROVIDE(s_pm_beacon_offset_config = {shared.ARENA + 0x2b00:#x});",
            f".w31_bcn_prev {shared.ARENA + 0x2b10:#x} : {{ *(.bss.prev_last_tbtt_time.1) }}",
            f"PROVIDE(s_pm_bcn_prev_last_tbtt_time = {shared.ARENA + 0x2b10:#x});",
            f".w31_bcn_tot {shared.ARENA + 0x2b14:#x} : {{ *(.bss.total_tbtt_count.0) }}",
            f"PROVIDE(s_pm_bcn_total_tbtt_count = {shared.ARENA + 0x2b14:#x});",
            f".w31_if_ctrl {shared.ARENA + 0x2b20:#x} : {{ *(.bss.if_ctrl) }}",
            f"PROVIDE(if_ctrl = {shared.ARENA + 0x2b20:#x});",
            f".w31_is_6m {shared.ARENA + 0x2b50:#x} : {{ *(.bss.s_is_6m) }}",
            f"PROVIDE(s_is_6m = {shared.ARENA + 0x2b50:#x});",
            f"PROVIDE(g_mesh_is_started = {shared.ARENA + 0x2b54:#x});",
            f"PROVIDE(g_mesh_is_root = {shared.ARENA + 0x2b58:#x});",
            f"PROVIDE(g_wifi_menuconfig = {shared.ARENA + 0x2b60:#x});",
            f"PROVIDE(g_per_conn_trc = {shared.ARENA + 0x2b80:#x});",
            f"PROVIDE(lmacConfMib = {shared.ARENA + 0x2be0:#x});",
            f".w31_trc_ctl {shared.ARENA + 0x2c20:#x} : {{ *(.data.trc_ctl) }}",
            f"PROVIDE(trc_ctl = {shared.ARENA + 0x2c20:#x});",
            f".w31_fix_mask {shared.ARENA + 0x2c40:#x} : {{ *(.bss.s_fix_rate_mask) }}",
            f"PROVIDE(s_fix_rate_mask = {shared.ARENA + 0x2c40:#x});",
            f".w31_fix_rate {shared.ARENA + 0x2c44:#x} : {{ *(.bss.s_fix_rate) }}",
            f"PROVIDE(s_fix_rate = {shared.ARENA + 0x2c44:#x});",
            f".w31_80211_txr {shared.ARENA + 0x2c50:#x} : {{ *(.bss.g_80211_tx_rate) }}",
            f"PROVIDE(g_80211_tx_rate = {shared.ARENA + 0x2c50:#x});",
            f".w31_80211_txc {shared.ARENA + 0x2c60:#x} : {{ *(.bss.g_80211_tx_rate_config) }}",
            f"PROVIDE(g_80211_tx_rate_config = {shared.ARENA + 0x2c60:#x});",
            f".w31_espnow_r {shared.ARENA + 0x2c80:#x} : {{ *(.rodata.g_espnow_rate) }}",
            f"PROVIDE(g_espnow_rate = {shared.ARENA + 0x2c80:#x});",
            f".w31_bar_ofdm {shared.ARENA + 0x2c90:#x} : {{ *(.data.BAROFDMSched) }}",
            f"PROVIDE(BAROFDMSched = {shared.ARENA + 0x2c90:#x});",
            f".w31_bas_ofdm {shared.ARENA + 0x2ca0:#x} : {{ *(.data.BasicOFDMSched) }}",
            f"PROVIDE(BasicOFDMSched = {shared.ARENA + 0x2ca0:#x});",
            f".w31_lora_tbl {shared.ARENA + 0x2cb0:#x} : {{ *(.data.rcLoRaSchedTbl) }}",
            f"PROVIDE(rcLoRaSchedTbl = {shared.ARENA + 0x2cb0:#x});",
            f".w31_11b_tbl {shared.ARENA + 0x2cd0:#x} : {{ *(.data.rc11BSchedTbl) }}",
            f"PROVIDE(rc11BSchedTbl = {shared.ARENA + 0x2cd0:#x});",
            f".w31_p2p11g_tbl {shared.ARENA + 0x2d20:#x} : {{ *(.data.rcP2P11GSchedTbl) }}",
            f"PROVIDE(rcP2P11GSchedTbl = {shared.ARENA + 0x2d20:#x});",
            f".w31_p2p11n_tbl {shared.ARENA + 0x2d80:#x} : {{ *(.data.rcP2P11NSchedTbl) }}",
            f"PROVIDE(rcP2P11NSchedTbl = {shared.ARENA + 0x2d80:#x});",
            f".w31_11g_tbl {shared.ARENA + 0x2e00:#x} : {{ *(.data.rc11GSchedTbl) }}",
            f"PROVIDE(rc11GSchedTbl = {shared.ARENA + 0x2e00:#x});",
            f".w31_11n_tbl {shared.ARENA + 0x2ea0:#x} : {{ *(.data.rc11NSchedTbl) }}",
            f"PROVIDE(rc11NSchedTbl = {shared.ARENA + 0x2ea0:#x});",
        ])
    if family == "wave39":
        w39_locals = {"lmac_offchan_in_progress"}
        member = TARGETS[name][0]
        if member == "lmac.o":
            # The C name of lmac.o's file-local offchan_in_progress (a global of that
            # name lives in libnet80211.a wl_offchan.o); see wave39_callbacks.py.
            subprocess.run([tool("objcopy"), "--redefine-sym=offchan_in_progress=lmac_offchan_in_progress",
                            directory / "retail.o"], check=True)
            # Redefine local alias lmacDebugTxDrop -> dbg_cnt_lmac_drop so internal calls match global symbol
            if name != "dbg_cnt_lmac_drop":
                subprocess.run([tool("objcopy"), "--redefine-sym=lmacDebugTxDrop=dbg_cnt_lmac_drop",
                                directory / "retail.o"], check=True)
        selected = set(wave39_callbacks.CALLBACKS) - {name}
        if selected:
            obj_path = directory / "retail.o"
            image = bytearray(obj_path.read_bytes())
            with obj_path.open("rb") as stream:
                elf = shared.ELFFile(stream)
                symtab = elf.get_section_by_name(".symtab")
                rm_secs = []
                for idx, sym in enumerate(symtab.iter_symbols()):
                    if sym.name in selected and sym["st_shndx"] != "SHN_UNDEF":
                        sec = elf.get_section(sym["st_shndx"])
                        entry = sym.entry.copy()
                        entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                        pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                        image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None:
                                rm_secs.extend(["--remove-section", ro_name])
            obj_path.write_bytes(image)
            if rm_secs:
                subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
            if name in w39_locals:
                subprocess.run([tool("objcopy"), "--globalize-symbol", name, obj_path], check=True)
        (directory / "w39callbacks.S").write_text(wave39_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w39callbacks.S", "-o", "w39callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w39callbacks.o")
        sections.extend([
            f".wave39_callbacks {wave39_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave39_callbacks)) }}",
            f".w39_lmac_mib {shared.ARENA + 0x2000:#x} : {{ *(.data.lmacConfMib) }}",
            f"PROVIDE(lmacConfMib = {shared.ARENA + 0x2000:#x});",
            f".w39_txop_st {shared.ARENA + 0x2040:#x} : {{ *(.data.g_txop_queue_status) }}",
            f"PROVIDE(g_txop_queue_status = {shared.ARENA + 0x2040:#x});",
            f".w39_tx_num {shared.ARENA + 0x2044:#x} : {{ *(.bss.g_pp_tx_pkt_num) }}",
            f"PROVIDE(g_pp_tx_pkt_num = {shared.ARENA + 0x2044:#x});",
            f".w39_txop_idx {shared.ARENA + 0x2048:#x} : {{ *(.data.txopstart_index) }}",
            f"PROVIDE(txopstart_index = {shared.ARENA + 0x2048:#x});",
            f"PROVIDE(our_instances_ptr = {shared.ARENA + 0x2050:#x});",
            f"PROVIDE(our_tx_eb = {shared.ARENA + 0x2080:#x});",
            f"PROVIDE(our_wait_eb = {shared.ARENA + 0x20c0:#x});",
            f"PROVIDE(pTxRx = {shared.ARENA + 0x205c:#x});",
            f"PROVIDE(offchan_tx_progress_in = {shared.ARENA + 0x2060:#x});",
            f"PROVIDE(g_lmac_cnt = {shared.ARENA + 0x2100:#x});",
        ])
    if family == "wave40":
        selected = set(wave40_callbacks.CALLBACKS) - {name}
        obj_path = directory / "retail.o"
        image = bytearray(obj_path.read_bytes())
        undef_syms = set()
        with obj_path.open("rb") as stream:
            elf = shared.ELFFile(stream)
            symtab = elf.get_section_by_name(".symtab")
            rm_secs = []
            for idx, sym in enumerate(symtab.iter_symbols()):
                if sym["st_shndx"] == "SHN_UNDEF" and sym.name:
                    undef_syms.add(sym.name)
                elif sym.name in selected and sym["st_shndx"] != "SHN_UNDEF":
                    sec = elf.get_section(sym["st_shndx"])
                    entry = sym.entry.copy()
                    entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                    pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                    image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                    rm_secs.extend(["--remove-section", sec.name])
                    if sec.name.startswith(".text."):
                        ro_name = ".rodata." + sec.name[len(".text."):]
                        if elf.get_section_by_name(ro_name) is not None:
                            rm_secs.extend(["--remove-section", ro_name])
        obj_path.write_bytes(image)
        if rm_secs:
            subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
        (directory / "w40callbacks.S").write_text(wave40_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w40callbacks.S", "-o", "w40callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w40callbacks.o")
        sections.extend([
            f".wave40_callbacks {wave40_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave40_callbacks)) }}",
            f".w40_set_t1t4 {shared.ARENA + 0x2000:#x} : {{ *(.bss.g_wdev_set_t1t4_cb) }}",
            f"PROVIDE(g_wdev_set_t1t4_cb = {shared.ARENA + 0x2000:#x});",
            f".w40_rec_t1t4 {shared.ARENA + 0x2004:#x} : {{ *(.bss.g_wdev_record_t1t4_cb) }}",
            f"PROVIDE(g_wdev_record_t1t4_cb = {shared.ARENA + 0x2004:#x});",
            f".w40_rec_t2t3 {shared.ARENA + 0x2008:#x} : {{ *(.bss.g_wdev_record_t2t3_cb) }}",
            f"PROVIDE(g_wdev_record_t2t3_cb = {shared.ARENA + 0x2008:#x});",
            f".w40_csi_rx {shared.ARENA + 0x200c:#x} : {{ *(.bss.g_wdev_csi_rx) }}",
            f"PROVIDE(g_wdev_csi_rx = {shared.ARENA + 0x200c:#x});",
            f".w40_csi_ctx {shared.ARENA + 0x2010:#x} : {{ *(.bss.g_wdev_csi_rx_ctx) }}",
            f"PROVIDE(g_wdev_csi_rx_ctx = {shared.ARENA + 0x2010:#x});",
            f".w40_bcn_int {shared.ARENA + 0x2014:#x} : {{ *(.data.BcnInterval) }}",
            f"PROVIDE(BcnInterval = {shared.ARENA + 0x2014:#x});",
            f".w40_bcn_tick {shared.ARENA + 0x2018:#x} : {{ *(.bss.BcnSendTick) }}",
            f"PROVIDE(BcnSendTick = {shared.ARENA + 0x2018:#x});",
            f".w40_dram1_2 {shared.ARENA + 0x201c:#x} : {{ *(.dram1.2) }}",
            f".w40_ctrl {shared.ARENA + 0x2020:#x} : {{ *(.data.wDevCtrl) }}",
            f"PROVIDE(wDevCtrl = {shared.ARENA + 0x2020:#x});",
            f".w40_sleep {shared.ARENA + 0x2060:#x} : {{ *(.bss.wDevMacSleep) }}",
            f"PROVIDE(wDevMacSleep = {shared.ARENA + 0x2060:#x});",
            f".w40_reclist {shared.ARENA + 0x2100:#x} : {{ *(.dram1.37) }}",
            f"PROVIDE(s_record_list = {shared.ARENA + 0x2100:#x});",
            f"PROVIDE(pp_wdev_funcs = {shared.ARENA + 0x2190:#x});",
            f"PROVIDE(g_intr_lock_mux = {shared.ARENA + 0x2194:#x});",
            f"PROVIDE(g_wdev_last_desc_reset_ptr = {shared.ARENA + 0x2198:#x});",
            f"PROVIDE(g_osi_funcs_p = {shared.ARENA + 0x21a0:#x});",
            f"PROVIDE(g_wifi_menuconfig = {shared.ARENA + 0x2800:#x});",
        ])
        # Provide all remaining external symbols (pointer slots in arena, ROM/func targets at 0x30000+)
        known = selected | {
            name, "g_wdev_set_t1t4_cb", "g_wdev_record_t1t4_cb", "g_wdev_record_t2t3_cb",
            "g_wdev_csi_rx", "g_wdev_csi_rx_ctx", "BcnInterval", "BcnSendTick",
            "wDevCtrl", "wDevMacSleep", "s_record_list", "pp_wdev_funcs",
            "g_intr_lock_mux", "g_wdev_last_desc_reset_ptr", "g_osi_funcs_p", "g_wifi_menuconfig",
            "pTxRx", "g_lmac_cnt", "wifi_sta_rx_probe_req",
        }
        sections.extend([
            f"PROVIDE(pTxRx = {shared.ARENA + 0x205c:#x});",
            f"PROVIDE(g_lmac_cnt = {shared.ARENA + 0x2300:#x});",
            f"PROVIDE(wifi_sta_rx_probe_req = {shared.ARENA + 0x219c:#x});",
            f"PROVIDE(g_wdev_last_desc_reset = {shared.ARENA + 0x201c:#x});",
        ])
        ptr_off = 0x2400
        sym_addr = 0x30000
        for s in sorted(undef_syms - known):
            if s.endswith("_ptr") or s == "pTxRx":
                sections.append(f"PROVIDE({s} = {shared.ARENA + ptr_off:#x});")
                ptr_off += 4
            else:
                sections.append(f"PROVIDE({s} = {sym_addr:#x});")
                sym_addr += 16
    if family == "wave41":
        selected = set(wave41_callbacks.CALLBACKS) - {name}
        obj_path = directory / "retail.o"
        image = bytearray(obj_path.read_bytes())
        undef_syms = set()
        with obj_path.open("rb") as stream:
            elf = shared.ELFFile(stream)
            symtab = elf.get_section_by_name(".symtab")
            rm_secs = []
            for idx, sym in enumerate(symtab.iter_symbols()):
                if sym["st_shndx"] == "SHN_UNDEF" and sym.name:
                    undef_syms.add(sym.name)
                elif sym.name in selected and sym["st_shndx"] != "SHN_UNDEF":
                    sec = elf.get_section(sym["st_shndx"])
                    entry = sym.entry.copy()
                    entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                    pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                    image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                    rm_secs.extend(["--remove-section", sec.name])
                    if sec.name.startswith(".text."):
                        ro_name = ".rodata." + sec.name[len(".text."):]
                        if elf.get_section_by_name(ro_name) is not None:
                            rm_secs.extend(["--remove-section", ro_name])
                elif sym.name == "pp_delete_task_manually" and name == "pp_delete_task_manually":
                    rm_secs.extend(["--globalize-symbol", "pp_delete_task_manually"])
        obj_path.write_bytes(image)
        if name != "ppTxFragmentProc":
            rm_secs.extend(["--remove-section", ".rodata.ppTxFragmentProc"])
        if name != "ppTask":
            rm_secs.extend(["--remove-section", ".rodata"])
        if rm_secs:
            subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
        (directory / "w41callbacks.S").write_text(wave41_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w41callbacks.S", "-o", "w41callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w41callbacks.o")
        sections.extend([
            f".wave41_callbacks {wave41_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave41_callbacks)) }}",
            f".w41_txrxcxt {shared.ARENA + 0x2000:#x} : {{ *(.data.TxRxCxt) }}",
            f"PROVIDE(TxRxCxt = {shared.ARENA + 0x2000:#x});",
            f".w41_sigisr {shared.ARENA + 0x23c0:#x} : {{ *(.bss.SigInMacISR) }}",
            f"PROVIDE(SigInMacISR = {shared.ARENA + 0x23c0:#x});",
            f"PROVIDE(bars = {shared.ARENA + 0x3be8:#x});",
            f".w41_sigcnt {shared.ARENA + 0x25f0:#x} : {{ *(.dram1.2) }}",
            f"PROVIDE(pp_sig_cnt = {shared.ARENA + 0x25f0:#x});",
            f".w41_deftmr {shared.ARENA + 0x2618:#x} : {{ *(.bss.DefFreqCalTimer) }}",
            f"PROVIDE(DefFreqCalTimer = {shared.ARENA + 0x2618:#x});",
            f".w41_sfrag {shared.ARENA + 0x2630:#x} : {{ *(.bss.s_fragment) }}",
            f"PROVIDE(s_fragment = {shared.ARENA + 0x2630:#x});",
            f".w41_git {shared.ARENA + 0x2654:#x} : {{ *(.data.libpp_reversion_git) }}",
            f"PROVIDE(libpp_reversion_git = {shared.ARENA + 0x2654:#x});",
            f".w41_lo {shared.ARENA + 0x2640:#x} : {{ *(.bss.LowestFreqOffsetInOneChk) }}",
            f"PROVIDE(LowestFreqOffsetInOneChk = {shared.ARENA + 0x2640:#x});",
            f".w41_hi {shared.ARENA + 0x2642:#x} : {{ *(.bss.HighestFreqOffsetInOneChk) }}",
            f"PROVIDE(HighestFreqOffsetInOneChk = {shared.ARENA + 0x2642:#x});",
            f".w41_ntmr {shared.ARENA + 0x2644:#x} : {{ *(.data.NoiseTimerInterval) }}",
            f"PROVIDE(NoiseTimerInterval = {shared.ARENA + 0x2644:#x});",
            f".w41_csig {shared.ARENA + 0x2646:#x} : {{ *(.bss.CurSigIdxToBeUse) }}",
            f"PROVIDE(CurSigIdxToBeUse = {shared.ARENA + 0x2646:#x});",
            f".w41_cfsig {shared.ARENA + 0x2648:#x} : {{ *(.bss.CurFreeSigIdx) }}",
            f"PROVIDE(CurFreeSigIdx = {shared.ARENA + 0x2648:#x});",
            f".w41_cando {shared.ARENA + 0x264a:#x} : {{ *(.data.CanDoFreqCal) }}",
            f"PROVIDE(CanDoFreqCal = {shared.ARENA + 0x264a:#x});",
            f".w41_pend {shared.ARENA + 0x264b:#x} : {{ *(.bss.pend_flag_periodic_cal) }}",
            f"PROVIDE(pend_flag_periodic_cal = {shared.ARENA + 0x264b:#x});",
            f".w41_cutsevt {shared.ARENA + 0x264c:#x} : {{ *(.bss.pp_allow_cut_sevt) }}",
            f"PROVIDE(pp_allow_cut_sevt = {shared.ARENA + 0x264c:#x});",
            f".w41_cutrx {shared.ARENA + 0x264d:#x} : {{ *(.bss.pp_need_cut_rx) }}",
            f"PROVIDE(pp_need_cut_rx = {shared.ARENA + 0x264d:#x});",
            f".w41_easy {shared.ARENA + 0x264e:#x} : {{ *(.bss.is_easy_fragment) }}",
            f"PROVIDE(is_easy_fragment = {shared.ARENA + 0x264e:#x});",
            f".w41_ifidx {shared.ARENA + 0x264f:#x} : {{ *(.bss.current_ifidx.0) }}",
            f"PROVIDE(current_ifidx_0 = {shared.ARENA + 0x264f:#x});",
            f"PROVIDE(pTxRx = {shared.ARENA + 0x2660:#x});",
            f"PROVIDE(g_intr_lock_mux = {shared.ARENA + 0x2664:#x});",
            f"PROVIDE(g_wifi_global_lock = {shared.ARENA + 0x2668:#x});",
            f"PROVIDE(xphyQueue = {shared.ARENA + 0x266c:#x});",
            f"PROVIDE(s_wifi_queue = {shared.ARENA + 0x2670:#x});",
            f"PROVIDE(pp_task_hdl = {shared.ARENA + 0x2674:#x});",
            f"PROVIDE(s_pp_task_create_sem = {shared.ARENA + 0x2678:#x});",
            f"PROVIDE(s_pp_task_del_sem = {shared.ARENA + 0x267c:#x});",
            f"PROVIDE(g_net80211_tx_func = {shared.ARENA + 0x2680:#x});",
            f"PROVIDE(g_config_func = {shared.ARENA + 0x2684:#x});",
            f"PROVIDE(g_timer_func = {shared.ARENA + 0x2688:#x});",
            f"PROVIDE(g_tx_done_cb_func = {shared.ARENA + 0x268c:#x});",
            f"PROVIDE(s_michael_mic_failure_cb = {shared.ARENA + 0x2690:#x});",
            f"PROVIDE(g_mesh_is_root = {shared.ARENA + 0x2694:#x});",
            f"PROVIDE(g_mesh_is_started = {shared.ARENA + 0x2695:#x});",
            f"PROVIDE(g_offchan_packet_lifetime = {shared.ARENA + 0x2698:#x});",
            f"PROVIDE(wDevCtrl = {shared.ARENA + 0x2700:#x});",
            f"PROVIDE(lmacConfMib = {shared.ARENA + 0x2740:#x});",
            f"PROVIDE(g_lmac_cnt = {shared.ARENA + 0x2800:#x});",
        ])
    if family == "wave42":
        selected = set(wave42_callbacks.CALLBACKS) - {name}
        w42_locals = {
            "hal_pm_unblock_txq", "hal_clear_sta_tsf_active_state", "pm_incr_coex_active_cnt",
            "pm_disable_active_timer", "pm_illegal_beacon_logger", "pm_set_state",
            "pm_beacon_monitor_tbtt_timeout", "pm_coex_restart_timeout", "pm_keep_alive_timeout",
            "pm_beacon_monitor_timeout", "pm_connectionless_wake_window_timeout",
            "pm_connectionless_wake_interval_timeout", "pm_disconnected_sleep_delay_timeout",
            "pm_coex_slice_wifi_timeout", "pm_sleep_delay_timeout", "pm_active_timeout",
            "pm_dream_timeout",
        }
        obj_path = directory / "retail.o"
        image = bytearray(obj_path.read_bytes())
        with obj_path.open("rb") as stream:
            elf = shared.ELFFile(stream)
            symtab = elf.get_section_by_name(".symtab")
            rm_secs = []
            for idx, sym in enumerate(symtab.iter_symbols()):
                if sym.name in selected and sym["st_shndx"] != "SHN_UNDEF":
                    sec = elf.get_section(sym["st_shndx"])
                    entry = sym.entry.copy()
                    entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                    pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                    image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                    rm_secs.extend(["--remove-section", sec.name])
                    if sec.name.startswith(".text."):
                        ro_name = ".rodata." + sec.name[len(".text."):]
                        if elf.get_section_by_name(ro_name) is not None:
                            rm_secs.extend(["--remove-section", ro_name])
                elif sym.name == name and name in w42_locals:
                    rm_secs.extend(["--globalize-symbol", name])
        obj_path.write_bytes(image)
        if rm_secs:
            subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
        (directory / "w42callbacks.S").write_text(wave42_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w42callbacks.S", "-o", "w42callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w42callbacks.o")
        sections.extend([
            f".wave42_callbacks {wave42_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave42_callbacks)) }}",
            f".w42_gpm {shared.ARENA + 0x2000:#x} : {{ *(.bss.g_pm) }}",
            f"PROVIDE(g_pm = {shared.ARENA + 0x2000:#x});",
            f".w42_gpmcfg {shared.ARENA + 0x2280:#x} : {{ *(.data.g_pm_cfg) }}",
            f"PROVIDE(g_pm_cfg = {shared.ARENA + 0x2280:#x});",
            f".w42_bmdata {shared.ARENA + 0x22d0:#x} : {{ *(.bss.beacon_monitor_data.0) }}",
            f"PROVIDE(beacon_monitor_data_0 = {shared.ARENA + 0x22d0:#x});",
            f".w42_bmtbtt {shared.ARENA + 0x22e8:#x} : {{ *(.bss.beacon_monitor_tbtt_time.1) }}",
            f"PROVIDE(beacon_monitor_tbtt_time_1 = {shared.ARENA + 0x22e8:#x});",
            f".w42_offcb {shared.ARENA + 0x22f0:#x} : {{ *(.bss.g_offchan_ready_cb) }}",
            f"PROVIDE(g_offchan_ready_cb = {shared.ARENA + 0x22f0:#x});",
            f".w42_offctx {shared.ARENA + 0x22f4:#x} : {{ *(.bss.g_offchan_ready_ctx) }}",
            f"PROVIDE(g_offchan_ready_ctx = {shared.ARENA + 0x22f4:#x});",
            f".w42_txnull {shared.ARENA + 0x22f8:#x} : {{ *(.bss.g_pm_tx_null_func) }}",
            f"PROVIDE(g_pm_tx_null_func = {shared.ARENA + 0x22f8:#x});",
            f"PROVIDE(g_pm_cnt = {shared.ARENA + 0x2300:#x});",
            f"PROVIDE(wDevCtrl = {shared.ARENA + 0x2400:#x});",
            f"PROVIDE(ptr_beacon_offset_funcs = {shared.ARENA + 0x2440:#x});",
        ])
    if family == "wave43":
        selected = set(wave43_callbacks.CALLBACKS) - {name}
        obj_path = directory / "retail.o"
        image = bytearray(obj_path.read_bytes())
        with obj_path.open("rb") as stream:
            elf = shared.ELFFile(stream)
            symtab = elf.get_section_by_name(".symtab")
            rm_secs = []
            for idx, sym in enumerate(symtab.iter_symbols()):
                if sym.name in selected and sym["st_shndx"] != "SHN_UNDEF":
                    sec = elf.get_section(sym["st_shndx"])
                    entry = sym.entry.copy()
                    entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                    pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                    image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                    rm_secs.extend(["--remove-section", sec.name])
                    if sec.name.startswith(".text."):
                        ro_name = ".rodata." + sec.name[len(".text."):]
                        if elf.get_section_by_name(ro_name) is not None:
                            rm_secs.extend(["--remove-section", ro_name])
                elif sym.name == name and sym["st_info"]["bind"] == "STB_LOCAL":
                    rm_secs.extend(["--globalize-symbol", name])
        obj_path.write_bytes(image)
        if rm_secs:
            subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
        (directory / "w43callbacks.S").write_text(wave43_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w43callbacks.S", "-o", "w43callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w43callbacks.o")
        sections.extend([
            f".wave43_callbacks {wave43_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave43_callbacks)) }}",
            f"PROVIDE(phy_param = {shared.ARENA + 0x2000:#x});",
            f"PROVIDE(g_phyFuns = {shared.ARENA + 0x2400:#x});",
            f".w43_rom {shared.ARENA + 0x2410:#x} : {{ *(.bss.phy_param_rom) }}",
            f"PROVIDE(phy_param_rom = {shared.ARENA + 0x2410:#x});",
            f".w43_ht20 {shared.ARENA + 0x2414:#x} : {{ *(.data.wifi_ht20) }}",
            f"PROVIDE(wifi_ht20 = {shared.ARENA + 0x2414:#x});",
            f".w43_ht40 {shared.ARENA + 0x2416:#x} : {{ *(.data.wifi_ht40) }}",
            f"PROVIDE(wifi_ht40 = {shared.ARENA + 0x2416:#x});",
            f".w43_ver {shared.ARENA + 0x2420:#x} : {{ *(.bss.phy_version_str) }}",
            f"PROVIDE(phy_version_str = {shared.ARENA + 0x2420:#x});",
        ])
    if family == "wave44":
        selected = set(wave44_callbacks.CALLBACKS) - {name}
        obj_path = directory / "retail.o"
        image = bytearray(obj_path.read_bytes())
        with obj_path.open("rb") as stream:
            elf = shared.ELFFile(stream)
            symtab = elf.get_section_by_name(".symtab")
            target_sec = None
            for sym in symtab.iter_symbols():
                if sym.name == name and sym["st_shndx"] != "SHN_UNDEF":
                    target_sec = elf.get_section(sym["st_shndx"]).name
                    break
            rm_secs = []
            removed_set = set()
            for idx, sym in enumerate(symtab.iter_symbols()):
                if sym.name in selected and sym["st_shndx"] != "SHN_UNDEF":
                    sec = elf.get_section(sym["st_shndx"])
                    entry = sym.entry.copy()
                    entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                    pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                    image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                    if sec.name != target_sec and sec.name not in removed_set:
                        removed_set.add(sec.name)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None and ro_name not in removed_set:
                                removed_set.add(ro_name)
                                rm_secs.extend(["--remove-section", ro_name])
                elif sym.name == name and sym["st_info"]["bind"] == "STB_LOCAL":
                    rm_secs.extend(["--globalize-symbol", name])
        obj_path.write_bytes(image)
        if rm_secs:
            subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
        (directory / "w44callbacks.S").write_text(wave44_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w44callbacks.S", "-o", "w44callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w44callbacks.o")
        sections.extend([
            f".wave44_callbacks {wave44_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave44_callbacks)) }}",
            f".w44_pp {shared.ARENA + 0x2000:#x} : {{ *(.data.phy_param .bss.phy_param) }}",
            f"PROVIDE(phy_param = {shared.ARENA + 0x2000:#x});",
            f".w44_pf {shared.ARENA + 0x2400:#x} : {{ *(.bss.g_phyFuns) }}",
            f"PROVIDE(g_phyFuns = {shared.ARENA + 0x2400:#x});",
            f"PROVIDE(phy_param_rom = {shared.ARENA + 0x2410:#x});",
            f"PROVIDE(wifi_ht20 = {shared.ARENA + 0x2414:#x});",
            f"PROVIDE(wifi_ht40 = {shared.ARENA + 0x2416:#x});",
            f"PROVIDE(phy_version_str = {shared.ARENA + 0x2420:#x});",
            f".w44_ctrl {shared.ARENA + 0x2460:#x} : {{ *(.bss.chip7_phy_init_ctrl .data.chip7_phy_init_ctrl) }}",
            f"PROVIDE(chip7_phy_init_ctrl = {shared.ARENA + 0x2460:#x});",
            f".w44_data {shared.ARENA + 0x2500:#x} : {{ *(.data .data.* .bss .bss.* COMMON) }}",
        ])
    if family == "wave45":
        selected = set(wave45_callbacks.CALLBACKS) - {name}
        obj_path = directory / "retail.o"
        image = bytearray(obj_path.read_bytes())
        with obj_path.open("rb") as stream:
            elf = shared.ELFFile(stream)
            symtab = elf.get_section_by_name(".symtab")
            target_sec = None
            for sym in symtab.iter_symbols():
                if sym.name == name and sym["st_shndx"] != "SHN_UNDEF":
                    target_sec = elf.get_section(sym["st_shndx"]).name
                    break
            rm_secs = []
            removed_set = set()
            extra_ro = []
            for idx, sym in enumerate(symtab.iter_symbols()):
                if sym.name in selected and sym["st_shndx"] != "SHN_UNDEF":
                    sec = elf.get_section(sym["st_shndx"])
                    entry = sym.entry.copy()
                    entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                    pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                    image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                    if sec.name != target_sec and sec.name not in removed_set:
                        removed_set.add(sec.name)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None and ro_name not in removed_set:
                                removed_set.add(ro_name)
                                rm_secs.extend(["--remove-section", ro_name])
                elif member == "coexist_scheme.o" and sym.name.startswith("coex_schm_") and sym["st_info"]["type"] == "STT_OBJECT" and sym["st_info"]["bind"] == "STB_WEAK" and sym["st_shndx"] != "SHN_UNDEF":
                    sec = elf.get_section(sym["st_shndx"])
                    extra_ro.append(sym.name)
                    entry = sym.entry.copy()
                    entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                    pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                    image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                    if sec.name not in removed_set:
                        removed_set.add(sec.name)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None and ro_name not in removed_set:
                                removed_set.add(ro_name)
                                rm_secs.extend(["--remove-section", ro_name])
                elif sym.name == name and sym["st_info"]["bind"] == "STB_LOCAL":
                    rm_secs.extend(["--globalize-symbol", name])
        obj_path.write_bytes(image)
        if rm_secs:
            subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
        ro_asm = ""
        if extra_ro:
            ro_lines = ['.section .w45_tables, "a", @progbits']
            for s in sorted(set(extra_ro)):
                ro_lines.append(f'.globl {s}\n{s}: .zero 24')
            ro_asm = "\n".join(ro_lines) + "\n"
        (directory / "w45callbacks.S").write_text(wave45_callbacks.stub_asm(selected) + ro_asm)
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w45callbacks.S", "-o", "w45callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w45callbacks.o")
        if member == "coexist_api.o":
            # The candidate links without retail.o; give it the retail
            # version pointers (and their strings) so coex_pre_init's log
            # argument is compared by content.
            lines = ['.section .w45_version, "aw", @progbits', ".p2align 2"]
            with obj_path.open("rb") as stream:
                elf = shared.ELFFile(stream)
                symtab = elf.get_section_by_name(".symtab")
                for var in ("libcoexist_reversion_git", "libcoexist_reversion_remote"):
                    rela = elf.get_section_by_name(".rela.data." + var)
                    reloc = next(rela.iter_relocations())
                    target = symtab.get_symbol(reloc["r_info_sym"])
                    data = elf.get_section(target["st_shndx"]).data()
                    start = target["st_value"] + reloc["r_addend"]
                    text = data[start:data.index(b"\0", start)].decode()
                    lines += [f".globl {var}", f"{var}: .word {var}_str", f'{var}_str: .asciz "{text}"', ".p2align 2"]
            (directory / "w45version.S").write_text("\n".join(lines) + "\n")
            subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w45version.S", "-o", "w45version.o"],
                           cwd=directory, check=True)
            candidate_only.append("w45version.o")
        w45_core_map = [
            f".w45_env {shared.ARENA + 0x2000:#x} : {{ *(.dram1.1) }}",
            f".w45_pti {shared.ARENA + 0x2120:#x} : {{ *(.dram1.2) }}",
        ] if member == "coexist_core.o" else []
        w45_dbg_map = [
            f".w45_loglvl {shared.ARENA + 0x2348:#x} : {{ *(.dram1.1) }}",
            f".w45_dbgcb {shared.ARENA + 0x234c:#x} : {{ *(.dram1.2) }}",
        ] if member == "coexist_dbg.o" else []
        sections.extend([
            f".wave45_callbacks {wave45_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave45_callbacks)) }}",
            f".w45_tables 0x2d000 : {{ KEEP(*(.w45_tables)) }}",
            *w45_core_map,
            *w45_dbg_map,
            f"PROVIDE(coex_env = {shared.ARENA + 0x2000:#x});",
            f"PROVIDE(coex_env_ptr = {shared.ARENA + 0x2100:#x});",
            f"PROVIDE(coex_pti_tab = {shared.ARENA + 0x2120:#x});",
            f"PROVIDE(coex_pti_tab_ptr = {shared.ARENA + 0x21a0:#x});",
            f".w45_schm {shared.ARENA + 0x2200:#x} : {{ *(.data.coex_schm_env .bss.coex_schm_env) }}",
            f"PROVIDE(coex_schm_env = {shared.ARENA + 0x2200:#x});",
            f"PROVIDE(coex_schm_env_ptr = {shared.ARENA + 0x2280:#x});",
            f".w45_param {shared.ARENA + 0x22a0:#x} : {{ *(.data.g_coex_param .bss.g_coex_param) }}",
            f"PROVIDE(g_coex_param = {shared.ARENA + 0x22a0:#x});",
            f"PROVIDE(g_coex_param_ptr = {shared.ARENA + 0x22e0:#x});",
            f"PROVIDE(g_coa_funcs_p = {shared.ARENA + 0x2300:#x});",
            f"PROVIDE(coexist_funcs = {shared.ARENA + 0x2310:#x});",
            f".w45_enref {shared.ARENA + 0x2340:#x} : {{ *(.bss.coex_enabled_ref) }}",
            f"PROVIDE(coex_enabled_ref = {shared.ARENA + 0x2340:#x});",
            f".w45_lpclk {shared.ARENA + 0x2344:#x} : {{ *(.bss.s_set_lpclk_source_cb) }}",
            f"PROVIDE(s_set_lpclk_source_cb = {shared.ARENA + 0x2344:#x});",
            f"PROVIDE(coex_log_level = {shared.ARENA + 0x2348:#x});",
            f"PROVIDE(s_coex_gpio_debug_cb = {shared.ARENA + 0x234c:#x});",
            f".w45_wire {shared.ARENA + 0x2350:#x} : {{ *(.bss.g_external_coex_wire_type) }}",
            f"PROVIDE(g_external_coex_wire_type = {shared.ARENA + 0x2350:#x});",
            f".w45_md5_a {shared.ARENA + 0x2354:#x} : {{ *(.data.g_coex_adapter_funcs_md5) }}",
            f"PROVIDE(g_coex_adapter_funcs_md5 = {shared.ARENA + 0x2354:#x});",
            f".w45_md5_i {shared.ARENA + 0x2358:#x} : {{ *(.data.g_coex_i154_funcs_md5) }}",
            f"PROVIDE(g_coex_i154_funcs_md5 = {shared.ARENA + 0x2358:#x});",
            # Remaining .dram1.N sections hold coexist_printf formats, and the
            # version pointers refer to .rodata strings. Keep them out of the
            # arena, which every case overwrites, so the wave45 log trace
            # compares the retail text.
            f".w45_dram_str 0x2e000 : {{ *(.dram1 .dram1.* .data.libcoexist_reversion_git .data.libcoexist_reversion_remote .w45_version) }}",
            f".w45_data {shared.ARENA + 0x2400:#x} : {{ *(.data .data.* .sdata .sdata.* .bss .bss.* .sbss .sbss.* COMMON) }}",
        ])
    if family == "wave46":
        selected = set(wave46_callbacks.CALLBACKS) - {name}
        obj_path = directory / "retail.o"
        image = bytearray(obj_path.read_bytes())
        with obj_path.open("rb") as stream:
            elf = shared.ELFFile(stream)
            symtab = elf.get_section_by_name(".symtab")
            rm_secs = []
            removed_set = set()
            for idx, sym in enumerate(symtab.iter_symbols()):
                if sym.name in selected and sym["st_shndx"] != "SHN_UNDEF":
                    sec = elf.get_section(sym["st_shndx"])
                    entry = sym.entry.copy()
                    entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                    pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                    image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                    if sec.name not in removed_set:
                        removed_set.add(sec.name)
                        rm_secs.extend(["--remove-section", sec.name])
        obj_path.write_bytes(image)
        if rm_secs:
            subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
        (directory / "w46callbacks.S").write_text(wave46_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w46callbacks.S", "-o", "w46callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w46callbacks.o")
        sections.extend([
            f".wave46_callbacks {wave46_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave46_callbacks)) }}",
            f"PROVIDE(phy_param = {shared.ARENA + 0x2000:#x});",
            f"PROVIDE(g_phyFuns = {shared.ARENA + 0x2400:#x});",
            f".w46_pwr {shared.ARENA + 0x2500:#x} : {{ *(.bss.power_arr.5961 .bss.btbb_power_arr) }}",
            f"PROVIDE(btbb_power_arr = {shared.ARENA + 0x2500:#x});",
            f".w46_data {shared.ARENA + 0x2600:#x} : {{ *(.data .data.* .bss .bss.* COMMON) }}",
        ])
    if family == "wave47":
        selected = set(wave47_callbacks.CALLBACKS) - {name}
        obj_path = directory / "retail.o"
        image = bytearray(obj_path.read_bytes())
        with obj_path.open("rb") as stream:
            elf = shared.ELFFile(stream)
            symtab = elf.get_section_by_name(".symtab")
            rm_secs = []
            removed_set = set()
            for idx, sym in enumerate(symtab.iter_symbols()):
                if sym.name in selected and sym["st_shndx"] != "SHN_UNDEF":
                    sec = elf.get_section(sym["st_shndx"])
                    entry = sym.entry.copy()
                    entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                    pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                    image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                    if sec.name not in removed_set:
                        removed_set.add(sec.name)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None and ro_name not in removed_set:
                                removed_set.add(ro_name)
                                rm_secs.extend(["--remove-section", ro_name])
                elif sym.name == name and sym["st_info"]["bind"] == "STB_LOCAL":
                    rm_secs.extend(["--globalize-symbol", name])
        obj_path.write_bytes(image)
        if rm_secs:
            subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
        if member == "wapi_sms4_algo.o":
            # Extract Sbox, CK, FK rodata into w47_sms4_ro.o for candidate.o too
            ro_obj = directory / "w47_sms4_ro.o"
            ro_obj.write_bytes(subprocess.check_output(["ar", "p", arch_path, member]))
            rm_all_text = []
            with ro_obj.open("rb") as stream:
                elf = shared.ELFFile(stream)
                for sec in elf.iter_sections():
                    if sec.name.startswith(".text."):
                        rm_all_text.extend(["--remove-section", sec.name])
            if rm_all_text:
                subprocess.run([tool("objcopy"), *rm_all_text, ro_obj], check=True)
        (directory / "w47callbacks.S").write_text(wave47_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w47callbacks.S", "-o", "w47callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w47callbacks.o")
        sections.extend([
            f".wave47_callbacks {wave47_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave47_callbacks)) }}",
            f"PROVIDE(g_osi_funcs_p = {shared.ARENA + 0x2000:#x});",
            f".w47_gwapi {shared.ARENA + 0x2004:#x} : {{ *(.bss.gWapiSm) }}",
            f"PROVIDE(gWapiSm = {shared.ARENA + 0x2004:#x});",
            f"PROVIDE(wpa_crypto_funcs = {shared.ARENA + 0x2a00:#x});",
            f".w47_data {shared.ARENA + 0x2100:#x} : {{ *(.data .data.* .bss .bss.* COMMON) }}",
        ])
    if family == "wave48":
        selected = set(wave48_callbacks.CALLBACKS) - {name}
        obj_path = directory / "retail.o"
        image = bytearray(obj_path.read_bytes())
        with obj_path.open("rb") as stream:
            elf = shared.ELFFile(stream)
            symtab = elf.get_section_by_name(".symtab")
            rm_secs = []
            removed_set = set()
            for idx, sym in enumerate(symtab.iter_symbols()):
                if sym.name in selected and sym["st_shndx"] != "SHN_UNDEF":
                    sec = elf.get_section(sym["st_shndx"])
                    entry = sym.entry.copy()
                    entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                    pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                    image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                    if sec.name not in removed_set:
                        removed_set.add(sec.name)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None and ro_name not in removed_set:
                                removed_set.add(ro_name)
                                rm_secs.extend(["--remove-section", ro_name])
                elif sym.name == name and sym["st_info"]["bind"] == "STB_LOCAL":
                    rm_secs.extend(["--globalize-symbol", name])
        obj_path.write_bytes(image)
        if rm_secs:
            subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
        (directory / "w48callbacks.S").write_text(wave48_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w48callbacks.S", "-o", "w48callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w48callbacks.o")
        sections.extend([
            f".wave48_callbacks {wave48_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave48_callbacks)) }}",
            f".w48_lock {shared.ARENA + 0x2000:#x} : {{ *(.bss.g_espnow_lock) }}",
            f"PROVIDE(g_espnow_lock = {shared.ARENA + 0x2000:#x});",
            f".w48_mtver {shared.ARENA + 0x2004:#x} : {{ *(.data.g_mt_version) }}",
            f"PROVIDE(g_mt_version = {shared.ARENA + 0x2004:#x});",
            f"PROVIDE(g_chm = {shared.ARENA + 0x2010:#x});",
            f".w48_oui {shared.ARENA + 0x3880:#x} : {{ *(.data.g_espnow_user_oui) }}",
            f".w48_gmt {shared.ARENA + 0x3d80:#x} : {{ *(.bss.g_mt) }}",
            f".w48_data {shared.ARENA + 0x2100:#x} : {{ *(.data .data.* .bss .bss.* COMMON) }}",
        ])
    if family == "wave52":
        selected = set(wave52_callbacks.CALLBACKS) - {name}
        obj_path = directory / "retail.o"
        image = bytearray(obj_path.read_bytes())
        with obj_path.open("rb") as stream:
            elf = shared.ELFFile(stream)
            symtab = elf.get_section_by_name(".symtab")
            rm_secs = []
            removed_set = set()
            for idx, sym in enumerate(symtab.iter_symbols()):
                if sym.name in selected and sym["st_shndx"] != "SHN_UNDEF":
                    sec = elf.get_section(sym["st_shndx"])
                    entry = sym.entry.copy()
                    entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                    pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                    image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                    if sec.name not in removed_set:
                        removed_set.add(sec.name)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None and ro_name not in removed_set:
                                removed_set.add(ro_name)
                                rm_secs.extend(["--remove-section", ro_name])
                elif sym.name == name and sym["st_info"]["bind"] == "STB_LOCAL":
                    rm_secs.extend(["--globalize-symbol", name])
        obj_path.write_bytes(image)
        if rm_secs:
            subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
        (directory / "w52callbacks.S").write_text(wave52_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w52callbacks.S", "-o", "w52callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w52callbacks.o")
        libgcc = subprocess.check_output([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-print-libgcc-file-name"], text=True).strip()
        support.append(libgcc)
        sections.append(f".wave52_callbacks {wave52_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave52_callbacks)) }}")
        for sym_n, (sec_list, off, sz) in wave52_callbacks.LAYOUT.items():
            if sec_list:
                pats = " ".join(f"*({s})" for s in sec_list)
                if any(s.startswith(".rodata.") for s in sec_list):
                    sections.insert(1, f".w52_{sym_n} {shared.ARENA + off:#x} : {{ {pats} }}")
                elif off >= 0x4000:
                    sections.append(f".w52_{sym_n} {shared.ARENA + off:#x} (NOLOAD) : {{ {pats} }}")
                else:
                    sections.append(f".w52_{sym_n} {shared.ARENA + off:#x} : {{ {pats} }}")
            sections.append(f"PROVIDE({sym_n} = {shared.ARENA + off:#x});")
        sections.append(f".w52_data {shared.ARENA + 0x2400:#x} : {{ *(.data .data.* .bss .bss.* COMMON) }}")
    if family == "wave53":
        selected = set(wave53_callbacks.CALLBACKS) - {name}
        obj_path = directory / "retail.o"
        image = bytearray(obj_path.read_bytes())
        with obj_path.open("rb") as stream:
            elf = shared.ELFFile(stream)
            symtab = elf.get_section_by_name(".symtab")
            rm_secs = []
            removed_set = set()
            for idx, sym in enumerate(symtab.iter_symbols()):
                if sym.name in selected and sym["st_shndx"] != "SHN_UNDEF":
                    sec = elf.get_section(sym["st_shndx"])
                    entry = sym.entry.copy()
                    entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                    pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                    image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                    if sec.name not in removed_set:
                        removed_set.add(sec.name)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None and ro_name not in removed_set:
                                removed_set.add(ro_name)
                                rm_secs.extend(["--remove-section", ro_name])
                elif sym.name == name and sym["st_info"]["bind"] == "STB_LOCAL":
                    rm_secs.extend(["--globalize-symbol", name])
        obj_path.write_bytes(image)
        if rm_secs:
            subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
        (directory / "w53callbacks.S").write_text(wave53_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w53callbacks.S", "-o", "w53callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w53callbacks.o")
        libgcc = subprocess.check_output([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-print-libgcc-file-name"], text=True).strip()
        support.append(libgcc)
        sections.append(f".wave53_callbacks {wave53_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave53_callbacks)) }}")
        for sym_n, (sec_list, off, sz) in wave53_callbacks.LAYOUT.items():
            if sec_list:
                pats = " ".join(f"*({s})" for s in sec_list)
                if any(s.startswith(".rodata.") for s in sec_list):
                    sections.insert(1, f".w53_{sym_n} {shared.ARENA + off:#x} : {{ {pats} }}")
                elif off >= 0x4000:
                    sections.append(f".w53_{sym_n} {shared.ARENA + off:#x} (NOLOAD) : {{ {pats} }}")
                else:
                    sections.append(f".w53_{sym_n} {shared.ARENA + off:#x} : {{ {pats} }}")
            sections.append(f"PROVIDE({sym_n} = {shared.ARENA + off:#x});")
        sections.append(f".w53_data {shared.ARENA + 0x2400:#x} : {{ *(.data .data.* .bss .bss.* COMMON) }}")
    if family == "wave54":
        selected = set(wave54_callbacks.CALLBACKS) - {name}
        obj_path = directory / "retail.o"
        image = bytearray(obj_path.read_bytes())
        with obj_path.open("rb") as stream:
            elf = shared.ELFFile(stream)
            symtab = elf.get_section_by_name(".symtab")
            rm_secs = []
            removed_set = set()
            for idx, sym in enumerate(symtab.iter_symbols()):
                if sym.name in selected and sym["st_shndx"] != "SHN_UNDEF":
                    sec = elf.get_section(sym["st_shndx"])
                    entry = sym.entry.copy()
                    entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                    pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                    image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                    if sec.name not in removed_set:
                        removed_set.add(sec.name)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None and ro_name not in removed_set:
                                removed_set.add(ro_name)
                                rm_secs.extend(["--remove-section", ro_name])
                elif sym.name == name and sym["st_info"]["bind"] == "STB_LOCAL":
                    rm_secs.extend(["--globalize-symbol", name])
        obj_path.write_bytes(image)
        if rm_secs:
            subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
        (directory / "w54callbacks.S").write_text(wave54_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w54callbacks.S", "-o", "w54callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w54callbacks.o")
        libgcc = subprocess.check_output([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-print-libgcc-file-name"], text=True).strip()
        support.append(libgcc)
        sections.append(f".wave54_callbacks {wave54_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave54_callbacks)) }}")
        for sym_n, (sec_list, off, sz) in wave54_callbacks.LAYOUT.items():
            if sec_list:
                pats = " ".join(f"*({s})" for s in sec_list)
                if any(s.startswith(".rodata.") for s in sec_list):
                    sections.insert(1, f".w54_{sym_n} {shared.ARENA + off:#x} : {{ {pats} }}")
                elif off >= 0x4000:
                    sections.append(f".w54_{sym_n} {shared.ARENA + off:#x} (NOLOAD) : {{ {pats} }}")
                else:
                    sections.append(f".w54_{sym_n} {shared.ARENA + off:#x} : {{ {pats} }}")
            sections.append(f"PROVIDE({sym_n} = {shared.ARENA + off:#x});")
        sections.append(f".w54_data {shared.ARENA + 0x2400:#x} : {{ *(.data .data.* .bss .bss.* COMMON) }}")
    if family == "wave58":
        selected = set(wave58_callbacks.CALLBACKS) - {name}
        obj_path = directory / "retail.o"
        image = bytearray(obj_path.read_bytes())
        with obj_path.open("rb") as stream:
            elf = shared.ELFFile(stream)
            symtab = elf.get_section_by_name(".symtab")
            target_sec = None
            for sym in symtab.iter_symbols():
                if sym.name == name and isinstance(sym["st_shndx"], int):
                    target_sec = elf.get_section(sym["st_shndx"]).name
                    break
            rm_secs = []
            removed_set = set()
            same_sec_syms = set()
            for idx, sym in enumerate(symtab.iter_symbols()):
                if sym.name in selected and isinstance(sym["st_shndx"], int):
                    sec = elf.get_section(sym["st_shndx"])
                    if sec.name == target_sec:
                        same_sec_syms.add(sym.name)
                        continue
                    entry = sym.entry.copy()
                    entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                    if sym["st_info"]["bind"] == "STB_LOCAL":
                        rm_secs.extend(["--globalize-symbol", sym.name])
                    pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                    image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                    if sec.name not in removed_set:
                        removed_set.add(sec.name)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None and ro_name not in removed_set:
                                removed_set.add(ro_name)
                                rm_secs.extend(["--remove-section", ro_name])
                elif sym.name == name and sym["st_info"]["bind"] == "STB_LOCAL":
                    rm_secs.extend(["--globalize-symbol", name])
        obj_path.write_bytes(image)
        if rm_secs:
            subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
        selected -= same_sec_syms
        (directory / "w58callbacks.S").write_text(wave58_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w58callbacks.S", "-o", "w58callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w58callbacks.o")
        libgcc = subprocess.check_output([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-print-libgcc-file-name"], text=True).strip()
        support.append(libgcc)
        sections.append(f".wave58_callbacks {wave58_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave58_callbacks)) }}")
        # Read-only LAYOUT objects (the resolver member's .rodata._ZL3TAG) sit at fixed
        # addresses outside every per-case writable range, identically for retail and
        # candidate. In the arena they, and the member's .rodata that the linker placed
        # after them, were overwritten by each case's arena image (string-audit README).
        # The candidate links without retail.o, so it gets the same retail sections from
        # w58ro.o; KEEP because only a PROVIDE names them there. Both objects rename the
        # sections to .w58ro.* so the generic .rodata statement cannot claim them.
        ro_addr = wave58_callbacks.rodata_layout()
        ro_secs = []
        for sym_n, (sec_list, off, sz) in wave58_callbacks.LAYOUT.items():
            if sym_n in ro_addr:
                if wave58_callbacks.SYM_OWNER.get(sym_n) == member:
                    pats = " ".join(f"*(.w58ro{s[len('.rodata'):]})" for s in sec_list)
                    sections.append(f".w58_{sym_n} {ro_addr[sym_n]:#x} : {{ KEEP({pats}) }}")
                    ro_secs.extend(sec_list)
                sections.append(f"PROVIDE({sym_n} = {ro_addr[sym_n]:#x});")
                continue
            if sec_list and wave58_callbacks.SYM_OWNER.get(sym_n) == member:
                pats = " ".join(f"*({s})" for s in sec_list)
                if off >= 0x4000:
                    sections.append(f".w58_{sym_n} {shared.ARENA + off:#x} (NOLOAD) : {{ {pats} }}")
                else:
                    sections.append(f".w58_{sym_n} {shared.ARENA + off:#x} : {{ {pats} }}")
            sections.append(f"PROVIDE({sym_n} = {shared.ARENA + off:#x});")
        if ro_secs:
            renames = [f"--rename-section={s}=.w58ro{s[len('.rodata'):]}" for s in ro_secs]
            subprocess.run([tool("objcopy"), *renames, obj_path], check=True)
            ro_obj = directory / "w58ro.o"
            ro_obj.write_bytes(subprocess.check_output(["ar", "p", arch_path, member]))
            subprocess.run([tool("objcopy"), *(f"--only-section={s}" for s in ro_secs), *renames, ro_obj], check=True)
            candidate_only.append("w58ro.o")
        sections.append(f".w58_data {shared.ARENA + 0x2400:#x} : {{ *(.data .data.* .bss .bss.* COMMON) }}")
    if family == "wave57":
        selected = set(wave57_callbacks.CALLBACKS) - {name}
        obj_path = directory / "retail.o"
        image = bytearray(obj_path.read_bytes())
        with obj_path.open("rb") as stream:
            elf = shared.ELFFile(stream)
            symtab = elf.get_section_by_name(".symtab")
            rm_secs = []
            removed_set = set()
            for idx, sym in enumerate(symtab.iter_symbols()):
                if sym.name in selected and sym["st_shndx"] != "SHN_UNDEF":
                    sec = elf.get_section(sym["st_shndx"])
                    entry = sym.entry.copy()
                    entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                    if sym["st_info"]["bind"] == "STB_LOCAL":
                        rm_secs.extend(["--globalize-symbol", sym.name])
                    pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                    image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                    if sec.name not in removed_set:
                        removed_set.add(sec.name)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None and ro_name not in removed_set:
                                removed_set.add(ro_name)
                                rm_secs.extend(["--remove-section", ro_name])
                elif sym.name == name and sym["st_info"]["bind"] == "STB_LOCAL":
                    rm_secs.extend(["--globalize-symbol", name])
        obj_path.write_bytes(image)
        if rm_secs:
            subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
        (directory / "w57callbacks.S").write_text(wave57_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w57callbacks.S", "-o", "w57callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w57callbacks.o")
        libgcc = subprocess.check_output([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-print-libgcc-file-name"], text=True).strip()
        support.append(libgcc)
        sections.append(f".wave57_callbacks {wave57_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave57_callbacks)) }}")
        for rsym, rsec in (("llc_msg_handler_tab", ".rodata.llc_msg_handler_tab"), ("llcp_pdu_handler", ".rodata.llcp_pdu_handler"), ("llm_msg_handler_tab", ".rodata.llm_msg_handler_tab"), ("hci_evt_le_desc_tab", ".rodata.hci_evt_le_desc_tab"), ("ble_ext_funcs_list", ".rodata.ble_ext_funcs_list")):
            if rsym == "ble_ext_funcs_list" and name != "hci_vendor_ble_qa_test_cmd_handler":
                continue
            if rsym in wave57_callbacks.LAYOUT and wave57_callbacks.SYM_OWNER.get(rsym) == member:
                sections.insert(1, f".w57_ro_{rsym} 0x20000 : {{ *({rsec}) }}")
                sections.append(f"PROVIDE({rsym} = 0x20000);")
        for sym_n, (sec_list, off, sz) in wave57_callbacks.LAYOUT.items():
            if sec_list and wave57_callbacks.SYM_OWNER.get(sym_n) == member and member != "lld_debug_snap.o":
                pats = " ".join(f"*({s})" for s in sec_list)
                if any(s.startswith((".rodata.", ".dram1.")) for s in sec_list):
                    sections.insert(1, f".w57_{sym_n} {shared.ARENA + off:#x} : {{ {pats} }}")
                elif off >= 0x4000:
                    sections.append(f".w57_{sym_n} {shared.ARENA + off:#x} (NOLOAD) : {{ {pats} }}")
                else:
                    sections.append(f".w57_{sym_n} {shared.ARENA + off:#x} : {{ {pats} }}")
            sections.append(f"PROVIDE({sym_n} = {shared.ARENA + off:#x});")
        sections.append(f".w57_data {shared.ARENA + 0x2400:#x} : {{ *(.data .data.* .bss .bss.* COMMON) }}")
        # The member's own read-only data (string literals, switch tables) goes right after
        # .text. Without an address it followed the last LAYOUT section the script placed
        # before it: when the body keeps one of those (a .rodata.*/.dram1.* object at an
        # arena address), .rodata landed in the 16 KiB arena that every case overwrites, so
        # bt_rf_coex_hook_st_param_set jumped through case bytes and btdm_controller_task
        # printed them (btapp-left, bt-controller-log). The LAYOUT sections, listed earlier,
        # still take their input sections first.
        ro = ".rodata : { *(.rodata .rodata.* .rodata_wlog_*) }"
        sections[sections.index(ro)] = ".rodata ALIGN(ADDR(.text) + SIZEOF(.text), 4) : { *(.rodata .rodata.* .rodata_wlog_*) }"
    if family == "wave56":
        selected = set(wave56_callbacks.CALLBACKS) - {name}
        obj_path = directory / "retail.o"
        image = bytearray(obj_path.read_bytes())
        with obj_path.open("rb") as stream:
            elf = shared.ELFFile(stream)
            symtab = elf.get_section_by_name(".symtab")
            rm_secs = []
            removed_set = set()
            for idx, sym in enumerate(symtab.iter_symbols()):
                if sym.name in selected and sym["st_shndx"] != "SHN_UNDEF":
                    sec = elf.get_section(sym["st_shndx"])
                    entry = sym.entry.copy()
                    entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                    pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                    image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                    if sec.name not in removed_set:
                        removed_set.add(sec.name)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None and ro_name not in removed_set:
                                removed_set.add(ro_name)
                                rm_secs.extend(["--remove-section", ro_name])
                elif sym.name == name and sym["st_info"]["bind"] == "STB_LOCAL":
                    rm_secs.extend(["--globalize-symbol", name])
        obj_path.write_bytes(image)
        if rm_secs:
            subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
        (directory / "w56callbacks.S").write_text(wave56_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w56callbacks.S", "-o", "w56callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w56callbacks.o")
        libgcc = subprocess.check_output([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-print-libgcc-file-name"], text=True).strip()
        support.append(libgcc)
        sections.append(f".wave56_callbacks {wave56_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave56_callbacks)) }}")
        for sym_n, (sec_list, off, sz) in wave56_callbacks.LAYOUT.items():
            if sec_list and wave56_callbacks.SYM_OWNER.get(sym_n) == member:
                pats = " ".join(f"*({s})" for s in sec_list)
                if any(s.startswith((".rodata.", ".dram1.")) for s in sec_list):
                    sections.insert(1, f".w56_{sym_n} {shared.ARENA + off:#x} : {{ {pats} }}")
                elif off >= 0x4000:
                    sections.append(f".w56_{sym_n} {shared.ARENA + off:#x} (NOLOAD) : {{ {pats} }}")
                else:
                    sections.append(f".w56_{sym_n} {shared.ARENA + off:#x} : {{ {pats} }}")
            sections.append(f"PROVIDE({sym_n} = {shared.ARENA + off:#x});")
        sections.append(f".w56_data {shared.ARENA + 0x2400:#x} : {{ *(.data .data.* .bss .bss.* COMMON) }}")
        # As for wave57: the member's .rodata (and the orphan .dram1.* strings ld puts after
        # it) goes right after .text. It used to follow the last LAYOUT section placed
        # before it, an arena address when the member has one of those (sch_prog.o's
        # .dram1.2 matches kick_delay's pattern), so its format strings were case bytes
        # (bt-controller-log, bt-classes).
        ro = ".rodata : { *(.rodata .rodata.* .rodata_wlog_*) }"
        sections[sections.index(ro)] = ".rodata ALIGN(ADDR(.text) + SIZEOF(.text), 4) : { *(.rodata .rodata.* .rodata_wlog_*) }"
    if family == "wave55":
        selected = set(wave55_callbacks.CALLBACKS) - {name}
        obj_path = directory / "retail.o"
        image = bytearray(obj_path.read_bytes())
        with obj_path.open("rb") as stream:
            elf = shared.ELFFile(stream)
            symtab = elf.get_section_by_name(".symtab")
            rm_secs = []
            removed_set = set()
            for idx, sym in enumerate(symtab.iter_symbols()):
                if sym.name in selected and sym["st_shndx"] != "SHN_UNDEF":
                    sec = elf.get_section(sym["st_shndx"])
                    entry = sym.entry.copy()
                    entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                    pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                    image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                    if sec.name not in removed_set:
                        removed_set.add(sec.name)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None and ro_name not in removed_set:
                                removed_set.add(ro_name)
                                rm_secs.extend(["--remove-section", ro_name])
                elif sym.name == name and sym["st_info"]["bind"] == "STB_LOCAL":
                    rm_secs.extend(["--globalize-symbol", name])
        obj_path.write_bytes(image)
        if rm_secs:
            subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
        (directory / "w55callbacks.S").write_text(wave55_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w55callbacks.S", "-o", "w55callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w55callbacks.o")
        libgcc = subprocess.check_output([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-print-libgcc-file-name"], text=True).strip()
        support.append(libgcc)
        sections.append(f".wave55_callbacks {wave55_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave55_callbacks)) }}")
        for sym_n, (sec_list, off, sz) in wave55_callbacks.LAYOUT.items():
            if sec_list:
                pats = " ".join(f"*({s})" for s in sec_list)
                if any(s.startswith(".rodata.") for s in sec_list):
                    sections.insert(1, f".w55_{sym_n} {shared.ARENA + off:#x} : {{ {pats} }}")
                elif off >= 0x4000:
                    sections.append(f".w55_{sym_n} {shared.ARENA + off:#x} (NOLOAD) : {{ {pats} }}")
                else:
                    sections.append(f".w55_{sym_n} {shared.ARENA + off:#x} : {{ {pats} }}")
            sections.append(f"PROVIDE({sym_n} = {shared.ARENA + off:#x});")
        sections.append(f".w55_data {shared.ARENA + 0x2400:#x} : {{ *(.data .data.* .bss .bss.* COMMON) }}")
        # As for wave57: the member's .rodata (and the orphan .dram1.* strings ld puts after
        # it) goes right after .text. It used to follow the last LAYOUT section placed
        # before it, an arena address when the member has one of those, so its format
        # strings would be case bytes (bt-controller-log, bt-classes).
        ro = ".rodata : { *(.rodata .rodata.* .rodata_wlog_*) }"
        sections[sections.index(ro)] = ".rodata ALIGN(ADDR(.text) + SIZEOF(.text), 4) : { *(.rodata .rodata.* .rodata_wlog_*) }"
    if family == "wave51":
        selected = set(wave51_callbacks.CALLBACKS) - {name}
        obj_path = directory / "retail.o"
        image = bytearray(obj_path.read_bytes())
        with obj_path.open("rb") as stream:
            elf = shared.ELFFile(stream)
            symtab = elf.get_section_by_name(".symtab")
            rm_secs = []
            removed_set = set()
            for idx, sym in enumerate(symtab.iter_symbols()):
                if sym.name in selected and sym["st_shndx"] != "SHN_UNDEF":
                    sec = elf.get_section(sym["st_shndx"])
                    entry = sym.entry.copy()
                    entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                    pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                    image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                    if sec.name not in removed_set:
                        removed_set.add(sec.name)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None and ro_name not in removed_set:
                                removed_set.add(ro_name)
                                rm_secs.extend(["--remove-section", ro_name])
                elif sym.name == name and sym["st_info"]["bind"] == "STB_LOCAL":
                    rm_secs.extend(["--globalize-symbol", name])
        obj_path.write_bytes(image)
        if rm_secs:
            subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
        (directory / "w51callbacks.S").write_text(wave51_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w51callbacks.S", "-o", "w51callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w51callbacks.o")
        libgcc = subprocess.check_output([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-print-libgcc-file-name"], text=True).strip()
        support.append(libgcc)
        sections.append(f".wave51_callbacks {wave51_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave51_callbacks)) }}")
        for sym_n, (sec_list, off, sz) in wave51_callbacks.LAYOUT.items():
            if sec_list:
                pats = " ".join(f"*({s})" for s in sec_list)
                if any(s.startswith(".rodata.") for s in sec_list):
                    sections.insert(1, f".w51_{sym_n} {shared.ARENA + off:#x} : {{ {pats} }}")
                else:
                    sections.append(f".w51_{sym_n} {shared.ARENA + off:#x} : {{ {pats} }}")
            sections.append(f"PROVIDE({sym_n} = {shared.ARENA + off:#x});")
        sections.append(f".w51_data {shared.ARENA + 0x2580:#x} : {{ *(.data .data.* .bss .bss.* COMMON) }}")
    if family == "wave50":
        selected = set(wave50_callbacks.CALLBACKS) - {name}
        obj_path = directory / "retail.o"
        image = bytearray(obj_path.read_bytes())
        with obj_path.open("rb") as stream:
            elf = shared.ELFFile(stream)
            symtab = elf.get_section_by_name(".symtab")
            rm_secs = []
            removed_set = set()
            for idx, sym in enumerate(symtab.iter_symbols()):
                if sym.name in selected and sym["st_shndx"] != "SHN_UNDEF":
                    sec = elf.get_section(sym["st_shndx"])
                    entry = sym.entry.copy()
                    entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                    pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                    image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                    if sec.name not in removed_set:
                        removed_set.add(sec.name)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None and ro_name not in removed_set:
                                removed_set.add(ro_name)
                                rm_secs.extend(["--remove-section", ro_name])
                elif sym.name == name and sym["st_info"]["bind"] == "STB_LOCAL":
                    rm_secs.extend(["--globalize-symbol", name])
        obj_path.write_bytes(image)
        if rm_secs:
            subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
        (directory / "w50callbacks.S").write_text(wave50_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w50callbacks.S", "-o", "w50callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w50callbacks.o")
        libgcc = subprocess.check_output([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-print-libgcc-file-name"], text=True).strip()
        support.append(libgcc)
        sections.append(f".wave50_callbacks {wave50_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave50_callbacks)) }}")
        for sym_n, (sec_list, off, sz) in wave50_callbacks.LAYOUT.items():
            if sec_list:
                pats = " ".join(f"*({s})" for s in sec_list)
                if any(s.startswith(".rodata.") for s in sec_list):
                    sections.insert(1, f".w50_{sym_n} {shared.ARENA + off:#x} : {{ {pats} }}")
                else:
                    sections.append(f".w50_{sym_n} {shared.ARENA + off:#x} : {{ {pats} }}")
            sections.append(f"PROVIDE({sym_n} = {shared.ARENA + off:#x});")
        sections.append(f".w50_data {shared.ARENA + 0x2400:#x} : {{ *(.data .data.* .bss .bss.* COMMON) }}")
    if family == "wave49":
        target_real = wave49_callbacks.KEEP_REAL.get(name, frozenset())
        selected = set(wave49_callbacks.CALLBACKS) - {name} - set(keep_real) - target_real
        obj_path = directory / "retail.o"
        if target_real and wave49_callbacks.KEEP_REAL_SECTIONS[name]:
            # The candidate links without retail.o; give it the same retail callee bodies (and the
            # section their relocations name), so both images run identical callee bytes.
            real_obj = directory / "w49real.o"
            real_obj.write_bytes(obj_path.read_bytes())
            subprocess.run([tool("objcopy"), *(f"--only-section={s}" for s in wave49_callbacks.KEEP_REAL_SECTIONS[name]),
                            *(f"--globalize-symbol={s}" for s in wave49_callbacks.KEEP_REAL_GLOBALIZE.get(name, ())),
                            real_obj], check=True)
            candidate_only.append("w49real.o")
        image = bytearray(obj_path.read_bytes())
        with obj_path.open("rb") as stream:
            elf = shared.ELFFile(stream)
            symtab = elf.get_section_by_name(".symtab")
            rm_secs = []
            removed_set = set()
            for idx, sym in enumerate(symtab.iter_symbols()):
                if sym.name in selected and sym["st_shndx"] != "SHN_UNDEF":
                    sec = elf.get_section(sym["st_shndx"])
                    entry = sym.entry.copy()
                    entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                    pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                    image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                    if sec.name not in removed_set:
                        removed_set.add(sec.name)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None and ro_name not in removed_set:
                                removed_set.add(ro_name)
                                rm_secs.extend(["--remove-section", ro_name])
                elif sym.name == name and sym["st_info"]["bind"] == "STB_LOCAL":
                    rm_secs.extend(["--globalize-symbol", name])
        obj_path.write_bytes(image)
        if rm_secs:
            subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
        (directory / "w49callbacks.S").write_text(wave49_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w49callbacks.S", "-o", "w49callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w49callbacks.o")
        # Real callees defined in another member of the archive (KEEP_REAL_MEMBERS): neither image
        # has them otherwise, so both link the same retail sections from that member.
        for k, (other, secs) in enumerate(sorted(wave49_callbacks.KEEP_REAL_MEMBERS.get(name, {}).items())):
            other_obj = directory / f"w49real{k + 1}.o"
            other_obj.write_bytes(subprocess.check_output(["ar", "p", arch_path, other]))
            # Every other allocated section goes (--only-section would also drop the undefined
            # symbols the kept relocations name); only the kept functions stay defined.
            with other_obj.open("rb") as stream:
                drop = [sec.name for sec in shared.ELFFile(stream).iter_sections()
                        if sec["sh_flags"] & 2 and sec.name not in secs]
            subprocess.run([tool("objcopy"), *(f"--remove-section={s}" for s in drop), other_obj], check=True)
            support.insert(1, other_obj.name)
            # First in .text in both images, with its strings, so the body and its strings sit at
            # one address and its PC-relative references encode the same bytes in each.
            assert sections[0].startswith(".text ") and "{ *(.text " in sections[0], sections[0]
            sections[0] = sections[0].replace(
                "{ *(.text ", f"{{ {other_obj.name}(.text .text.*) {other_obj.name}(.rodata .rodata.*) *(.text ", 1)
        libgcc = subprocess.check_output([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-print-libgcc-file-name"], text=True).strip()
        support.append(libgcc)
        sections.append(f".wave49_callbacks {wave49_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave49_callbacks)) }}")
        w49_rodata = 0
        for sym_n, (sec_list, off, sz) in wave49_callbacks.LAYOUT.items():
            if sec_list:
                pats = " ".join(f"*({s})" for s in sec_list)
                if any(s.startswith(".rodata.") for s in sec_list):
                    sections.insert(1, f".w49_{sym_n} {shared.ARENA + off:#x} : {{ {pats} }}")
                    w49_rodata += 1
                else:
                    sections.append(f".w49_{sym_n} {shared.ARENA + off:#x} : {{ {pats} }}")
            sections.append(f"PROVIDE({sym_n} = {shared.ARENA + off:#x});")
        # The arena-placed rodata objects above must precede the generic
        # .rodata rule to win the match, but without this the location counter
        # would leave the retail .rodata (format strings, tables) inside the
        # arena, where every case image overwrites it.
        sections.insert(1 + w49_rodata, ". = ADDR(.text) + SIZEOF(.text);")
        sections.append(f".w49_data {shared.ARENA + 0x2400:#x} : {{ *(.data .data.* .bss .bss.* COMMON) }}")
    if family == "wave25":
        w25_clones = {
            "ieee80211_ampdu_stop_age_timer.isra.0": "ieee80211_ampdu_stop_age_timer",
            "ampdu_rx_stop.constprop.0": "ampdu_rx_stop",
            "ampdu_rx_start.constprop.0": "ampdu_rx_start",
            "ieee80211_ampdu_age_bss.isra.0": "ieee80211_ampdu_age_bss",
        }
        w25_locals = {
            "addba_stop_timeout", "ieee80211_ampdu_timeout", "addba_timeout",
            "addba_get_rap_from_private",
            "ieee80211_ampdu_stop_age_timer", "ampdu_free_rx_ba_index",
            "ampdu_dispatch_movement", "ht_action_output",
            "ampdu_dispatch", "ampdu_dispatch_as_many_as_possible",
            "ampdu_dispatch_all", "ampdu_dispatch_upto",
            "ampdu_rx_stop", "ampdu_rx_start", "ieee80211_ampdu_age_bss",
            "ampdu_alloc_rx_ba_index", "ampdu_process_multicast_address_qos_frame",
            "ampdu_tx_stop", "ht_recv_action_ba_delba", "ht_send_action_ba_delba",
            "ieee80211_add_htinfo_body", "ht_send_action_ba_addba",
            "ht_recv_action_ba_addba_request", "addba_response_txcb",
            "ht_recv_action_ba_addba_response", "ieee80211_add_htcap_body",
            "public_recv_action_ht2040_coex",
        }
        pre_opts = []
        for old, new in w25_clones.items():
            pre_opts.append(f"--redefine-sym={old}={new}")
        if name in w25_locals:
            pre_opts.append("--globalize-symbol=" + name)
        if pre_opts:
            subprocess.run([tool("objcopy"), *pre_opts, directory / "retail.o"], check=True)
        w25_per_target = {
            "addba_stop_timeout": set(),
            "ieee80211_ampdu_timeout": {"ieee80211_timer_process"},
            "addba_timeout": {"ieee80211_timer_process"},
            "addba_get_rap_from_private": set(),
            "ieee80211_ampdu_stop_age_timer": set(),
            "ampdu_free_rx_ba_index": {"wifi_log"},
            "ieee80211_cal_tx_pps": set(),
            "addba_timeout_process": set(),
            "ieee80211_ampdu_stop": {"ampdu_tx_stop", "ieee80211_send_action"},
            "ampdu_dispatch_movement": set(),
            "ieee80211_process_bar_info": {"ampdu_dispatch_upto"},
            "ieee80211_ht_node_cleanup": {"ampdu_tx_stop", "ampdu_rx_stop"},
            "ieee80211_add_htcap": {"wifi_log", "ieee80211_add_htcap_body"},
            "ieee80211_add_htcap_vendor": {"ieee80211_add_htcap_body"},
            "ieee80211_add_htinfo": {"wifi_log", "ieee80211_add_htinfo_body"},
            "ht_action_output": {"ieee80211_set_tx_desc", "ieee80211_mgmt_output"},
            "ampdu_dispatch": {"wifi_log", "sta_input"},
            "ampdu_dispatch_as_many_as_possible": {"wifi_log", "ampdu_dispatch", "ampdu_dispatch_movement"},
            "ampdu_dispatch_all": {"wifi_log", "ampdu_dispatch"},
            "ampdu_dispatch_upto": {"wifi_log", "ampdu_dispatch_movement", "ampdu_dispatch"},
            "ieee80211_ampdu_reorder": {"wifi_log", "ic_ebuf_recycle_rx", "ampdu_process_multicast_address_qos_frame", "ampdu_dispatch", "ampdu_dispatch_as_many_as_possible", "ieee80211_ampdu_start_age_timer", "ampdu_dispatch_upto", "ampdu_dispatch_all", "ic_reset_rx_ba"},
            # Wave 25b
            "ampdu_tx_stop": {"wifi_log", "ic_ampdu_op", "addba_stop_timeout"},
            "ampdu_rx_stop": {"wifi_log", "ic_ebuf_recycle_rx", "ic_del_rx_ba", "ampdu_free_rx_ba_index"},
            "ht_recv_action_ba_delba": {"wifi_log", "ampdu_tx_stop", "ampdu_rx_stop"},
            "ampdu_alloc_rx_ba_index": {"wifi_log"},
            "ieee80211_ht_deattach": {"wifi_log", "ieee80211_ampdu_stop_age_timer"},
            "ieee80211_ampdu_start_age_timer": {"wifi_log"},
            "ieee80211_ampdu_age_all": {"ieee80211_ampdu_age_bss", "__ctzsi2", "ieee80211_ampdu_stop_age_timer", "ieee80211_ampdu_start_age_timer"},
            "ampdu_process_multicast_address_qos_frame": {"hal_ba_session_restore_by_hw_index"},
            "ieee80211_recv_bar": {"wifi_log", "ieee80211_process_bar_info"},
            "ieee80211_ht_node_init": {"wifi_log", "ieee80211_ht_node_cleanup"},
            "ieee80211_has_ht40_bss": set(),
            "ieee80211_ht_updatehtcap": {"chm_get_current_band", "ieee80211_parse_htcap", "wifi_log", "ieee80211_set_phy_bw", "ieee80211_update_channel"},
            "ieee80211_add_htinfo_vendor": {"wifi_log", "ieee80211_add_htinfo_body"},
            "ht_send_action_ba_delba": {"wifi_log", "ieee80211_get_robustmgtframe", "ht_action_output"},
            "ieee80211_decap1": set(),
            "hostap_ht_operation_update": {"wifi_log"},
            # Wave 25c
            "addba_response_txcb": {"wifi_log", "addba_get_rap_from_private", "cnx_node_search", "ic_add_rx_ba"},
            "ht_recv_action_ba_addba_response": {"wifi_log", "addba_stop_timeout", "ic_ampdu_op"},
            "ieee80211_add_htcap_body": {"wifi_log"},
            "ieee80211_ht_attach": {
                "wifi_log", "chm_get_current_band", "ieee80211_is_40mhz_valid_bw",
                "ic_register_tx_cb", "ieee80211_recv_action_register", "ieee80211_send_action_register",
                "ieee80211_ampdu_timeout", "addba_response_txcb", "ht_recv_action_ba_delba",
                "ht_recv_action_ba_addba_request", "ht_send_action_ba_addba",
                "ht_recv_action_ba_addba_response", "ht_send_action_ba_delba",
                "public_recv_action_ht2040_coex",
            },
            "ampdu_rx_start": {"wifi_log", "ampdu_rx_stop", "ampdu_alloc_rx_ba_index"},
            "ht_recv_action_ba_addba_request": {"wifi_log", "ampdu_rx_start", "__ctzsi2", "ampdu_rx_stop", "ieee80211_send_action"},
            "ieee80211_ampdu_request": {"wifi_log", "addba_timeout", "ieee80211_send_action"},
            "ieee80211_ampdu_age_bss": {"__ctzsi2", "wifi_log", "ampdu_dispatch_upto"},
            "ieee80211_parse_htcap": {"wifi_log"},
            "ieee80211_update_channel": {
                "chm_get_home_channel", "ieee80211_is_40mhz_valid_bw", "wifi_log",
                "ieee80211_phy_init", "ieee80211_ht_deattach", "ieee80211_set_phy_bw",
                "ieee80211_ht_attach", "ieee80211_phy_type_get", "ic_update_trc_params",
                "chm_set_snd_chan", "ieee80211_has_ht40_bss", "chm_set_home_channel",
                "chm_set_current_channel",
            },
            "public_recv_action_ht2040_coex": {"chm_get_current_band", "wifi_log", "cnx_node_search", "ieee80211_update_channel", "chm_get_home_channel"},
            "ieee80211_ht_updateparams": {"chm_get_home_channel", "wifi_log", "ieee80211_parse_htcap", "ieee80211_max_bandwidth_negotiation_process", "ieee80211_update_channel", "ic_set_sta"},
            "ieee80211_add_htinfo_body": {"wifi_log", "chm_get_home_channel"},
            "ht_send_action_ba_addba": {"wifi_log", "ieee80211_get_robustmgtframe", "ht_action_output", "ampdu_rx_stop"},
            "ieee80211_decap_amsdu": {"ieee80211_decap1", "ic_ebuf_alloc", "ieee80211_output", "ic_ebuf_recycle_rx"},
        }
        selected = w25_per_target[name]
        same_member = selected & (w25_locals | {
            "ieee80211_ampdu_start_age_timer", "ieee80211_ampdu_enable",
            "ieee80211_ampdu_reorder", "ieee80211_ampdu_request",
            "ieee80211_has_ht40_bss", "ieee80211_ht_updateparams",
            "ieee80211_ht_updatehtcap", "ieee80211_update_channel",
            "ieee80211_decap1", "hostap_ht_operation_update",
            "addba_get_rap_from_private", "ieee80211_process_bar_info",
            "ieee80211_ht_node_cleanup", "ieee80211_parse_htcap",
            "ieee80211_ht_attach", "ieee80211_ht_deattach",
        })
        if same_member:
            obj_path = directory / "retail.o"
            image = bytearray(obj_path.read_bytes())
            with obj_path.open("rb") as stream:
                elf = shared.ELFFile(stream)
                symtab = elf.get_section_by_name(".symtab")
                rm_secs = []
                for idx, sym in enumerate(symtab.iter_symbols()):
                    if sym.name in same_member and sym["st_shndx"] != "SHN_UNDEF":
                        sec = elf.get_section(sym["st_shndx"])
                        entry = sym.entry.copy()
                        entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                        pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                        image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None:
                                rm_secs.extend(["--remove-section", ro_name])
            obj_path.write_bytes(image)
            if rm_secs:
                subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
            if name == "wifi_station_get_config_local":
                subprocess.run([tool("objcopy"), "--globalize-symbol", name, obj_path], check=True)
        (directory / "w25callbacks.S").write_text(wave25_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w25callbacks.S", "-o", "w25callbacks.o"],
                       cwd=directory, check=True)
        (directory / "w25memmove.c").write_text(
            "#include <stddef.h>\n#include <stdint.h>\n"
            "void *memmove(void *d, const void *s, size_t n){uint8_t*a=d;const uint8_t*b=s;"
            "if(a<b){while(n--)*a++=*b++;}else{a+=n;b+=n;while(n--)*--a=*--b;}return d;}\n"
        )
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-Os", "-fno-builtin", "-c", "w25memmove.c", "-o", "w25memmove.o"],
                       cwd=directory, check=True)
        support.insert(0, "w25callbacks.o")
        support.append("w25memmove.o")
        sections.extend([
            f".wave25_callbacks {wave25_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave25_callbacks)) }}",
            f"PROVIDE(g_hmac_cnt = {shared.ARENA + 0x3380:#x});",
            f"PROVIDE(net80211_funcs = {shared.ARENA + 0x33e0:#x});",
            f".ht_rx_stbc {shared.ARENA + 0x34a0:#x} : {{ *(.data.g_phy_cap_rx_stbc) }}",
            f"PROVIDE(g_phy_cap_rx_stbc = {shared.ARENA + 0x34a0:#x});",
            f".ht_tokens {shared.ARENA + 0x34a4:#x} : {{ *(.bss.tokens.1) *(.sbss*) *(.bss*) }}",
            f"PROVIDE(gScanStruct = {shared.ARENA + 0x3580:#x});",
            f"PROVIDE(sta_rxcb = {shared.ARENA + 0x3600:#x});",
            f"PROVIDE(ap_rxcb = {shared.ARENA + 0x3604:#x});",
        ])
    if family == "wave24":
        w24_locals = {
            "ftm_burst_dur_to_usec", "public_recv_action_ftm_req",
            "ftm_get_phy_comp", "public_send_action_ftm_req",
            "public_recv_action_ftm_resp", "public_send_action_ftm_resp",
        }
        if name in w24_locals:
            subprocess.run([tool("objcopy"), "--globalize-symbol=" + name, directory / "retail.o"], check=True)
        w24_per_target = {
            "ftm_burst_dur_to_usec": set(),
            "ieee80211_ftm_measurement_txcb": set(),
            "ftm_session_timeout": {"ieee80211_timer_process"},
            "ftm_send_msmt_pkt": {"ieee80211_timer_process"},
            "ftm_request_timeout": {"ieee80211_timer_process"},
            "ftm_send_request": {"ieee80211_timer_process"},
            "ftm_is_supported": set(),
            "ftm_is_responder_supported": set(),
            "ftm_get_resp_session_for_peer": set(),
            "ftm_get_resp_session_by_cookie": set(),
            "ftm_responder_on_peer_leave": {"ftm_get_resp_session_for_peer", "ftm_free_resp_session"},
            "ieee80211_ftm_sess_timeout_process": {"ftm_get_resp_session_by_cookie", "ftm_free_resp_session"},
            "ftm_responder_set_offset": set(),
            "ftm_is_initiator_supported": set(),
            "ftm_get_estimated_dist": set(),
            "ieee80211_ftm_request_txcb": {"ftm_initiator_session_abort"},
            "ftm_initiator_on_disconnect": {"ftm_initiator_session_end"},
            "ftm_initiator_offchan_negotiate_sess": {"ftm_initiator_negotiate_session", "ftm_initiator_session_abort"},
            "ftm_initiator_end_session_local": {"ieee80211_send_action", "ftm_initiator_session_abort"},
            "ieee80211_ftm_detach": set(),
            # Wave 24b
            "ftm_record_t2t3_cb": {"wifi_log"},
            "ftm_add_resp_session": {"ic_get_random", "ftm_get_resp_session_by_cookie"},
            "ftm_free_resp_session": set(),
            "ftm_record_t1t4_cb": {"ftm_get_resp_session_for_peer", "ftm_free_resp_session"},
            "ftm_set_t1t4_cb": {"ftm_get_resp_session_for_peer", "ftm_free_resp_session"},
            "ftm_responder_cleanup": set(),
            "ftm_resp_get_burst_slot": set(),
            "ftm_resp_get_burst_inst_delay": {"__umoddi3"},
            "ieee80211_tx_ftm_msmt_process": {"ftm_get_resp_session_by_cookie", "ieee80211_send_action", "ftm_send_msmt_pkt"},
            "ftm_create_responder_session": {"ftm_resp_allocate_para", "ftm_add_resp_session", "chm_get_home_channel", "ftm_get_phy_comp"},
            "ftm_initiator_post_event": {"wifi_event_post"},
            "ftm_initiator_session_end": {"offchan_roc_req", "ftm_parse_data", "ftm_initiator_post_event", "pm_wake_done", "ic_rx_enable_bssid_check"},
            "ftm_initiator_session_abort": {"offchan_roc_req", "ftm_initiator_post_event", "pm_wake_done", "ic_rx_enable_bssid_check"},
            "ftm_initiator_negotiate_session": {"pm_wake_up", "ieee80211_send_action", "ftm_request_timeout"},
            "ftm_initiator_start_session": {"chm_get_current_channel", "ftm_get_phy_comp", "ftm_initiator_negotiate_session", "chm_get_band_from_chan", "chm_set_snd_chan", "ftm_burst_dur_to_usec", "offchan_roc_req"},
            "ieee80211_ftm_req_timeout_process": {"ftm_initiator_session_end", "ftm_initiator_start_session", "ftm_initiator_session_abort"},
            "ftm_initiator_cleanup": {"ftm_initiator_post_event"},
            "ftm_initiator_get_report_local": set(),
            "ftm_validate_initiator_config": {"wifi_log", "ieee80211_sta_is_connected", "ieee80211_regdomain_chan_in_range"},
            "ieee80211_ftm_attach": {
                "ieee80211_register_ftm_timer", "ieee80211_send_action_register",
                "ieee80211_recv_action_register", "ic_register_tx_cb", "ic_register_ftm_callbacks",
                "public_send_action_ftm_req", "public_send_action_ftm_resp",
                "public_recv_action_ftm_req", "public_recv_action_ftm_resp",
                "ieee80211_ftm_request_txcb", "ieee80211_ftm_measurement_txcb",
                "ftm_record_t1t4_cb", "ftm_record_t2t3_cb", "ftm_set_t1t4_cb",
            },
            # Wave 24c
            "ftm_get_phy_comp": {"ieee80211_sta_is_connected", "cnx_is_any_node_connected"},
            "public_send_action_ftm_req": {"wifi_get_macaddr", "ieee80211_getmgtframe", "wifi_log", "ic_get_default_sched", "ieee80211_post_hmac_tx"},
            "public_send_action_ftm_resp": {"wifi_get_macaddr", "ieee80211_getmgtframe", "hal_get_tsf_time", "ftm_resp_get_burst_inst_delay", "__udivdi3", "ic_get_default_sched", "ieee80211_post_hmac_tx", "wifi_log"},
            "ftm_resp_allocate_para": {"ftm_resp_get_burst_slot", "ftm_burst_dur_to_usec", "chm_get_home_channel"},
            "ftm_send_initial_resp": {"cnx_is_any_node_connecting", "ieee80211_send_action", "ftm_create_responder_session", "ftm_session_timeout", "ftm_burst_dur_to_usec", "ftm_send_msmt_pkt"},
            "public_recv_action_ftm_req": {"ftm_is_responder_supported", "wifi_log", "ftm_get_resp_session_for_peer", "ftm_free_resp_session", "ftm_send_initial_resp", "ftm_session_timeout", "ftm_send_msmt_pkt"},
            "ftm_parse_data": {"wifi_log", "__divdi3", "__moddi3"},
            "ieee80211_send_ftmr_process": {"ieee80211_send_action", "ftm_send_request", "ftm_request_timeout"},
            "ftm_initiator_process_resp": {"chm_get_current_channel", "ftm_get_phy_comp", "wifi_log", "ftm_burst_dur_to_usec", "ftm_request_timeout", "ftm_send_request"},
            "public_recv_action_ftm_resp": {"wifi_log", "ftm_initiator_session_end", "ftm_initiator_process_resp", "ftm_initiator_session_abort", "ftm_request_timeout"},
            "ftm_start_initiator_local": {"wifi_log", "ftm_initiator_session_abort", "ieee80211_sta_is_connected", "ic_rx_disable_bssid_check", "ftm_initiator_start_session", "chm_get_home_channel", "chm_get_band_from_chan", "chm_set_snd_chan", "chm_set_home_channel", "chm_set_current_channel"},
        }
        selected = w24_per_target[name]
        same_member = selected & {
            "ftm_get_resp_session_for_peer", "ftm_get_resp_session_by_cookie",
            "ftm_free_resp_session", "ftm_initiator_session_abort",
            "ftm_initiator_session_end", "ftm_initiator_negotiate_session",
            "ftm_resp_get_burst_slot", "ftm_resp_get_burst_inst_delay",
            "ftm_add_resp_session", "ftm_create_responder_session",
            "ftm_validate_initiator_config", "ftm_initiator_start_session",
            "ftm_send_initial_resp", "ftm_resp_allocate_para",
            "ftm_parse_data", "ftm_get_phy_comp", "ftm_burst_dur_to_usec",
            "ftm_is_initiator_supported", "ftm_is_responder_supported",
            "ftm_is_supported", "ftm_get_estimated_dist",
            "ftm_initiator_post_event", "ftm_initiator_cleanup",
            "ftm_responder_cleanup", "ftm_initiator_process_resp",
            "ftm_initiator_offchan_negotiate_sess", "ftm_record_t1t4_cb",
            "ftm_record_t2t3_cb", "ftm_set_t1t4_cb",
            "ftm_send_request", "ftm_request_timeout",
            "ftm_send_msmt_pkt", "ftm_session_timeout",
            "ieee80211_ftm_request_txcb", "ieee80211_ftm_measurement_txcb",
            "public_send_action_ftm_req", "public_recv_action_ftm_req",
            "public_send_action_ftm_resp", "public_recv_action_ftm_resp",
        }
        if same_member:
            obj_path = directory / "retail.o"
            image = bytearray(obj_path.read_bytes())
            with obj_path.open("rb") as stream:
                elf = shared.ELFFile(stream)
                symtab = elf.get_section_by_name(".symtab")
                rm_secs = []
                for idx, sym in enumerate(symtab.iter_symbols()):
                    if sym.name in same_member and sym["st_shndx"] != "SHN_UNDEF":
                        sec = elf.get_section(sym["st_shndx"])
                        entry = sym.entry.copy()
                        entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                        pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                        image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None:
                                rm_secs.extend(["--remove-section", ro_name])
            obj_path.write_bytes(image)
            if rm_secs:
                subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
            if name == "wifi_station_get_config_local":
                subprocess.run([tool("objcopy"), "--globalize-symbol", name, obj_path], check=True)
        if name == "ftm_get_phy_comp":
            # Link the image's own ieee80211_ftm.o data source on the C side, as the firmware does
            # (fixtures/ftm-fix-01). The est_PHY_*_FTM_COMP words are ESP-IDF's (ftm_load_calibration.c,
            # pulled from libesp_wifi.a by retail's undefined references); a C definition of them, even
            # a weak one, keeps the linker from pulling that member, and PROVIDE then stays unused.
            data_source = HERE.parents[1] / "targets/esp32c3/baseline/main/rate_helpers/ieee80211_ftm_data.c"
            subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-Os", "-msmall-data-limit=0",
                            "-ffreestanding", "-fno-common", "-fdata-sections", "-c", data_source,
                            "-o", "w24data.o"], cwd=directory, check=True)
            candidate_only.append("w24data.o")
        (directory / "w24callbacks.S").write_text(wave24_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w24callbacks.S", "-o", "w24callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w24callbacks.o")
        sections.extend([
            f".wave24_callbacks {wave24_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave24_callbacks)) }}",
            f".ftm_s_init {shared.ARENA + 0x3400:#x} : {{ *(.bss.s_ftm_initiator) }}",
            f"PROVIDE(s_ftm_initiator = {shared.ARENA + 0x3400:#x});",
            f".ftm_resp_ctx {shared.ARENA + 0x3410:#x} : {{ *(.bss.ftm_resp_ctx) }}",
            f"PROVIDE(ftm_resp_ctx = {shared.ARENA + 0x3410:#x});",
            f".ftm_t1_off {shared.ARENA + 0x3420:#x} : {{ *(.bss.g_t1_offset_psec) }}",
            f"PROVIDE(g_t1_offset_psec = {shared.ARENA + 0x3420:#x});",
            f".ftm_rep_data {shared.ARENA + 0x3430:#x} : {{ *(.bss.g_ftm_report_data) }}",
            f"PROVIDE(g_ftm_report_data = {shared.ARENA + 0x3430:#x});",
            f".ftm_rep_num {shared.ARENA + 0x3438:#x} : {{ *(.bss.g_ftm_report_num_entries) }}",
            f"PROVIDE(g_ftm_report_num_entries = {shared.ARENA + 0x3438:#x});",
            f".ftm_timer1 {shared.ARENA + 0x3440:#x} : {{ *(.bss.ftmr_timer) }}",
            f"PROVIDE(ftmr_timer = {shared.ARENA + 0x3440:#x});",
            f".ftm_timer2 {shared.ARENA + 0x3460:#x} : {{ *(.bss.ftm_req_expiry_timer) }}",
            f"PROVIDE(ftm_req_expiry_timer = {shared.ARENA + 0x3460:#x});",
            f"PROVIDE(ieee80211_ethbroadcast = {shared.ARENA + 0x3480:#x});",
        ] + [
            f"PROVIDE({sym} = {shared.ARENA + 0x3800 + i * 4:#x});"
            for i, sym in enumerate((
                "est_PHY_INIT_FTM_COMP_20_20U_MHZ", "est_PHY_INIT_FTM_COMP_20_20D_MHZ",
                "est_PHY_INIT_FTM_COMP_20_20U_MHZ_DIS", "est_PHY_INIT_FTM_COMP_20_20D_MHZ_DIS",
                "est_PHY_INIT_FTM_COMP_20_40U_MHZ", "est_PHY_INIT_FTM_COMP_20_40D_MHZ",
                "est_PHY_INIT_FTM_COMP_20_40U_MHZ_DIS", "est_PHY_INIT_FTM_COMP_20_40D_MHZ_DIS",
                "est_PHY_INIT_FTM_COMP_40_40U_MHZ", "est_PHY_INIT_FTM_COMP_40_40D_MHZ",
                "est_PHY_INIT_FTM_COMP_40_40U_MHZ_DIS", "est_PHY_INIT_FTM_COMP_40_40D_MHZ_DIS",
                "est_PHY_RESP_FTM_COMP_20_20U_MHZ", "est_PHY_RESP_FTM_COMP_20_20D_MHZ",
                "est_PHY_RESP_FTM_COMP_20_20U_MHZ_DIS", "est_PHY_RESP_FTM_COMP_20_20D_MHZ_DIS",
                "est_PHY_RESP_FTM_COMP_20_40U_MHZ", "est_PHY_RESP_FTM_COMP_20_40D_MHZ",
                "est_PHY_RESP_FTM_COMP_20_40U_MHZ_DIS", "est_PHY_RESP_FTM_COMP_20_40D_MHZ_DIS",
                "est_PHY_RESP_FTM_COMP_40_40U_MHZ", "est_PHY_RESP_FTM_COMP_40_40D_MHZ",
                "est_PHY_RESP_FTM_COMP_40_40U_MHZ_DIS", "est_PHY_RESP_FTM_COMP_40_40D_MHZ_DIS",
            ))
        ])
    if family == "wave23":
        if name in {"ieee80211_probe_send", "ieee80211_send_beacon"}:
            subprocess.run([tool("objcopy"), "--globalize-symbol=" + name, directory / "retail.o"], check=True)
        w23_per_target = {
            "chm_is_at_home_channel": set(),
            "ieee80211_probe_send": {"wifi_log", "mgd_probe_send_timeout_process"},
            "ieee80211_send_beacon": {"wifi_log", "ieee80211_hostap_send_beacon_process"},
            "esp_test_sta_create_addba": {"ieee80211_ampdu_request", "wifi_log"},
            "esp_test_ap_create_addba": {"cnx_node_search", "ieee80211_ampdu_request", "wifi_log"},
            "dbg_hmac_statis_dump": {"dbg_hmac_rxtx_statis_dump"},
            "dbg_hmac_rxtx_statis_dump": {"wifi_log"},
            "wifi_log": set(),
        }
        selected = w23_per_target[name]
        same_member = selected & {"wifi_log", "dbg_hmac_rxtx_statis_dump"}
        if same_member and TARGETS[name][0] == "ieee80211_debug.o":
            obj_path = directory / "retail.o"
            image = bytearray(obj_path.read_bytes())
            with obj_path.open("rb") as stream:
                elf = shared.ELFFile(stream)
                symtab = elf.get_section_by_name(".symtab")
                rm_secs = []
                for idx, sym in enumerate(symtab.iter_symbols()):
                    if sym.name in same_member and sym["st_shndx"] != "SHN_UNDEF":
                        sec = elf.get_section(sym["st_shndx"])
                        entry = sym.entry.copy()
                        entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                        pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                        image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None:
                                rm_secs.extend(["--remove-section", ro_name])
            obj_path.write_bytes(image)
            if rm_secs:
                subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
            if name == "wifi_station_get_config_local":
                subprocess.run([tool("objcopy"), "--globalize-symbol", name, obj_path], check=True)
        (directory / "w23callbacks.S").write_text(wave23_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w23callbacks.S", "-o", "w23callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w23callbacks.o")
        sections.extend([
            f".wave23_callbacks {wave23_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave23_callbacks)) }}",
            f"PROVIDE(g_log_level = {shared.ARENA + 0x3360:#x});",
            f".dbg_hmac {shared.ARENA + 0x3380:#x} : {{ *(.bss.g_hmac_cnt) }}",
            f"PROVIDE(g_hmac_cnt = {shared.ARENA + 0x3380:#x});",
        ])
        # The generic layout's earlier PROVIDE(g_hmac_cnt) would win for the
        # candidate (which has no .bss.g_hmac_cnt), so retail and candidate
        # would read different counters. Keep only the wave-23 placement.
        generic = f"PROVIDE(g_hmac_cnt = {shared.ARENA + 0x3800:#x});"
        sections[:] = [s for s in sections if s != generic]
    if family == "scan_beacon":
        # scan_parse_beacon and its two insertion clones (scan_beacon_callbacks.py). The
        # graded body keeps its retail code; every direct callee in PER_TARGET is a stub.
        sb = scan_beacon_callbacks
        selected = sb.PER_TARGET[name]
        obj_path = directory / "retail.o"
        pre_opts = []
        for lsym, esym in sb.RENAME.items():
            if esym in selected or name == esym:
                pre_opts.extend(["--redefine-sym", f"{lsym}={esym}"])
        for sym in ({name} | selected) & sb.LOCALS:
            pre_opts.append("--globalize-symbol=" + sym)
        if pre_opts:
            subprocess.run([tool("objcopy"), *pre_opts, obj_path], check=True)
        same_member = selected & sb.SAME_MEMBER
        image = bytearray(obj_path.read_bytes())
        rm_secs = []
        with obj_path.open("rb") as stream:
            elf = shared.ELFFile(stream)
            symtab = elf.get_section_by_name(".symtab")
            for idx, sym in enumerate(symtab.iter_symbols()):
                if sym.name in same_member and sym["st_shndx"] != "SHN_UNDEF":
                    sec = elf.get_section(sym["st_shndx"])
                    entry = sym.entry.copy()
                    entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                    pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                    image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                    rm_secs.extend(["--remove-section", sec.name])
        obj_path.write_bytes(image)
        if rm_secs:
            subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
        (directory / "sbcallbacks.S").write_text(sb.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "sbcallbacks.S", "-o", "sbcallbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "sbcallbacks.o")
        sections.extend([
            f".scan_beacon_callbacks {sb.CALLBACK_BASE:#x} : {{ KEEP(*(.scan_beacon_callbacks)) }}",
            f".scan_gstruct {shared.ARENA + 0x3200:#x} : {{ *(.bss.gScanStruct) }}",
            f"PROVIDE(gScanStruct = {shared.ARENA + 0x3200:#x});",
            f".scan_chlist {shared.ARENA + 0x3320:#x} : {{ *(.data.g_scan_chan_list) }}",
            f"PROVIDE(g_scan_chan_list = {shared.ARENA + 0x3320:#x});",
            f".scan_cflag {shared.ARENA + 0x3330:#x} : {{ *(.bss.connect_scan_flag) }}",
            f"PROVIDE(connect_scan_flag = {shared.ARENA + 0x3330:#x});",
            f".scan_pspr {shared.ARENA + 0x3338:#x} : {{ *(.bss.passive_scan_send_probereq) }}",
            f"PROVIDE(passive_scan_send_probereq = {shared.ARENA + 0x3338:#x});",
            f".scan_sch {shared.ARENA + 0x3340:#x} : {{ *(.bss.s_ch.0) }}",
            f"PROVIDE(s_ch = {shared.ARENA + 0x3340:#x});",
            f".scan_num {shared.ARENA + 0x3344:#x} : {{ *(.bss.scannum) }}",
            f"PROVIDE(scannum = {shared.ARENA + 0x3344:#x});",
            f"PROVIDE(g_authmode_incompatible = {shared.ARENA + 0x3f84:#x});",
            f"PROVIDE(g_rssi_threshold_failure = {shared.ARENA + 0x3f88:#x});",
            f"PROVIDE(g_in_blacklist_flag = {shared.ARENA + 0x3f8c:#x});",
            f"PROVIDE(g_in_blacklist_scanned_again = {shared.ARENA + 0x3f8d:#x});",
        ])
    if family == "wave22":
        w22_per_target = {
            "clear_bss_queue": {"wifi_log", "free_bss_info", "osi_lock_cb", "osi_unlock_cb"},
            "scan_check_hidden": set(),
            "scan_get_apnum": set(),
            "check_bss_queue": {"osi_lock_cb", "osi_unlock_cb"},
            "scan_enter_oper_channel": {"ieee80211_timer_process"},
            "scan_inter_channel_timeout": {"ieee80211_timer_process"},
            "scan_remove_bssid": set(),
            "cannel_scan_connect_state": set(),
            "cnx_get_authtype_strength": set(),
            "ieee80211_cipher_name": set(),
            "scan_enter_oper_channel_handler": {"wifi_log", "scan_next_channel"},
            "scan_remove_probe_ssid": set(),
            "scan_set_global_scan_times": set(),
            "scan_fill_wps_scan_ie": set(),
            "scan_add_bssid": set(),
            "ieee80211_scan_deattach": set(),
            "scan_enter_oper_channel_process": {"wifi_log", "scan_enter_oper_channel_handler", "scan_pm_offchan"},
            "scan_connect_state": {"ppCheckTxIdle", "scan_start"},
            "scan_pm_channel_op_cb": set(),
            "scan_pm_offchan": {"pm_offchan_ready_or_defer", "wifi_log"},
            "scan_parse_owe_opclass_chan": set(),
            "scan_reset_default_app_params": {"scan_set_global_scan_times", "wifi_log"},
            "owe_trans_data_del": {"sta_get_owe_data", "wifi_nvs_set", "wifi_nvs_commit"},
            "scan_owe_pref_chan": {"sta_get_owe_data", "chm_get_channel_index"},
            "scan_add_probe_ssid": set(),
            "scan_parse_ht2040_coex": {"wifi_log"},
            "wifi_sta_set_scan_default_params": {"wifi_log", "scan_set_default_params"},
            "scan_flush_all_tx_buf": {"wifi_log", "ic_tx_pkt", "ic_ebuf_recycle_tx"},
            "scan_set_default_params": {"scan_set_max_offchan_duration", "scan_set_global_scan_times"},
            "scan_inter_channel_timeout_process": {"wifi_log", "scan_next_channel"},
            "scan_add_owe_channel": {"chm_get_channel_index", "chm_get_current_channel"},
            "scan_owe_trans_bssid_valid": {"wifi_log"},
            "scan_cancel": {"wifi_log", "chm_cancel_op", "scan_set_global_scan_times", "scan_reset_offchan_duration"},
            "ieee80211_scan_attach": {"scan_reset_default_app_params", "scan_inter_channel_timeout", "scan_enter_oper_channel", "wifi_log"},
            "scan_op_start": {"wifi_log", "chm_get_chan_info", "ieee80211_regdomain_is_active_scan", "scan_send_probe"},
            "scan_build_chan_list": {"sta_get_owe_data", "chm_get_channel_index", "wifi_log"},
            "scan_start": {"chm_acquire_lock", "wifi_log", "wifi_gpio_debug", "scan_pm_offchan", "scan_done", "scan_start_handler"},
            "scan_start_handler": {"wifi_log", "wifi_set_rx_policy", "clear_bss_queue", "chm_get_channel_index", "scan_inter_channel_timeout_process"},
            "scan_send_probe": {"wifi_get_macaddr", "wifi_log", "ieee80211_send_probereq"},
            "scan_update_scan_history": {"wifi_log"},
            "scan_bitmap_to_channel_list": {"wifi_log"},
            "scan_done": {
                "wifi_log", "pm_offchan_is_waiting", "pm_offchan_execute_ready_cb",
                "chm_return_home_channel", "scan_flush_all_tx_buf", "chm_release_lock",
                "wifi_set_rx_policy", "scan_build_chan_list", "scan_set_global_scan_times",
                "scan_reset_offchan_duration", "pm_on_channel", "wifi_gpio_debug",
                "clear_bss_queue", "wifi_scan_restore_random_mac", "wifi_event_post",
            },
            "scan_next_channel": {
                "ieee80211_regdomain_chan_in_range", "chm_get_chan_info", "wifi_log",
                "chm_get_home_channel", "ieee80211_regdomain_is_active_scan",
                "wifi_gpio_debug", "pm_on_coex_schm_status_config",
                "pm_on_coex_schm_process_restart", "chm_start_op",
                "scan_op_start", "scan_op_end", "scan_done",
            },
            "scan_prefer_chan": {
                "chm_get_home_channel", "wifi_log", "sta_get_owe_data", "scan_owe_pref_chan",
            },
            "scan_op_end": {
                "wifi_log", "pm_is_open", "pm_on_coex_schm_status_config",
                "pm_on_coex_schm_process_restart", "sta_get_owe_data", "check_bss_queue",
                "cnx_rc_search", "scan_done", "pm_is_force_return_home_chan",
                "sta_reset_beacon_timeout", "scan_next_channel",
                "pm_coex_customized_wifi_time_slice", "pm_coex_update_wifi_time_slice_state",
                "chm_return_home_channel", "pm_on_channel", "scan_flush_all_tx_buf",
            },
            "scan_profile_check": {
                "sta_get_owe_data", "wifi_log", "scan_parse_owe_opclass_chan",
                "scan_add_owe_channel", "scan_check_hidden", "scan_reset_cipher_and_akm",
                "ieee80211_parse_rsn", "ieee80211_parse_wpa", "ieee80211_parse_wapi",
                "ieee80211_cipher_name", "wifi_sta_get_prof_password",
                "cnx_get_authtype_strength", "cnx_check_bssid_in_blacklist",
            },
        }
        selected = w22_per_target[name]
        w22_rename = {
            "scan_set_global_scan_times.constprop.0": "scan_set_global_scan_times",
            "scan_parse_owe_opclass_chan.constprop.0.isra.0": "scan_parse_owe_opclass_chan",
        }
        w22_locals = {
            "scan_enter_oper_channel", "scan_inter_channel_timeout",
            "scan_set_global_scan_times", "scan_parse_owe_opclass_chan",
            "scan_add_owe_channel", "scan_owe_trans_bssid_valid",
            "scan_op_start", "scan_send_probe", "scan_done", "scan_next_channel", "scan_op_end",
        }
        pre_opts = []
        for lsym, esym in w22_rename.items():
            if esym in selected or name == esym:
                pre_opts.extend(["--redefine-sym", f"{lsym}={esym}"])
        for sym in ({name} | selected) & w22_locals:
            pre_opts.append("--globalize-symbol=" + sym)
        if pre_opts:
            subprocess.run([tool("objcopy"), *pre_opts, directory / "retail.o"], check=True)
        same_member = selected & {
            "scan_next_channel", "scan_enter_oper_channel_handler", "scan_pm_offchan",
            "scan_start", "scan_set_global_scan_times", "scan_set_default_params",
            "scan_set_max_offchan_duration", "scan_parse_owe_opclass_chan",
            "scan_reset_default_app_params", "scan_enter_oper_channel", "scan_inter_channel_timeout",
            "scan_done", "scan_op_start", "scan_op_end", "scan_send_probe",
            "scan_build_chan_list", "scan_flush_all_tx_buf", "scan_owe_pref_chan",
            "scan_add_owe_channel", "scan_inter_channel_timeout_process",
            "scan_start_handler", "scan_reset_offchan_duration", "scan_check_hidden",
            "scan_reset_cipher_and_akm", "cnx_get_authtype_strength", "ieee80211_cipher_name",
            "clear_bss_queue", "free_bss_info", "check_bss_queue",
        }
        if same_member:
            obj_path = directory / "retail.o"
            image = bytearray(obj_path.read_bytes())
            with obj_path.open("rb") as stream:
                elf = shared.ELFFile(stream)
                symtab = elf.get_section_by_name(".symtab")
                rm_secs = []
                for idx, sym in enumerate(symtab.iter_symbols()):
                    if sym.name in same_member and sym["st_shndx"] != "SHN_UNDEF":
                        sec = elf.get_section(sym["st_shndx"])
                        entry = sym.entry.copy()
                        entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                        pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                        image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None:
                                rm_secs.extend(["--remove-section", ro_name])
            obj_path.write_bytes(image)
            if rm_secs:
                subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
            if name == "wifi_station_get_config_local":
                subprocess.run([tool("objcopy"), "--globalize-symbol", name, obj_path], check=True)
        (directory / "w22callbacks.S").write_text(wave22_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w22callbacks.S", "-o", "w22callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w22callbacks.o")
        sections.extend([
            f".wave22_callbacks {wave22_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave22_callbacks)) }}",
            f".scan_gstruct {shared.ARENA + 0x3200:#x} : {{ *(.bss.gScanStruct) }}",
            f"PROVIDE(gScanStruct = {shared.ARENA + 0x3200:#x});",
            f".scan_chlist {shared.ARENA + 0x3320:#x} : {{ *(.data.g_scan_chan_list) }}",
            f"PROVIDE(g_scan_chan_list = {shared.ARENA + 0x3320:#x});",
            f".scan_cflag {shared.ARENA + 0x3330:#x} : {{ *(.bss.connect_scan_flag) }}",
            f"PROVIDE(connect_scan_flag = {shared.ARENA + 0x3330:#x});",
            f".scan_pspr {shared.ARENA + 0x3338:#x} : {{ *(.bss.passive_scan_send_probereq) }}",
            f"PROVIDE(passive_scan_send_probereq = {shared.ARENA + 0x3338:#x});",
            f".scan_sch {shared.ARENA + 0x3340:#x} : {{ *(.bss.s_ch.0) }}",
            f"PROVIDE(s_ch = {shared.ARENA + 0x3340:#x});",
            f".scan_num {shared.ARENA + 0x3344:#x} : {{ *(.bss.scannum) }}",
            f"PROVIDE(scannum = {shared.ARENA + 0x3344:#x});",
            f"PROVIDE(g_authmode_incompatible = {shared.ARENA + 0x3f84:#x});",
            f"PROVIDE(g_rssi_threshold_failure = {shared.ARENA + 0x3f88:#x});",
            f"PROVIDE(g_in_blacklist_flag = {shared.ARENA + 0x3f8c:#x});",
            f"PROVIDE(g_in_blacklist_scanned_again = {shared.ARENA + 0x3f8d:#x});",
        ])
    if family == "wave21":
        w21_per_target = {
            "is_non_esp_oui": set(),
            "is_esp_manufacturer_oui": set(),
            "ieee80211_is_action_category_robust": set(),
            "ieee80211_hostapd_beacon_txcb": {
                "ic_get_next_tbtt", "ieee80211_sta_is_connected", "pm_is_open", "pwrsave_flushq",
            },
            "ieee80211_hostap_send_beacon": {"ieee80211_timer_process"},
            "hostap_handle_timer": {"ieee80211_timer_process"},
            "ap_try_sa_query": {"ieee80211_timer_process"},
            "ap_sa_query_timeout": {"ieee80211_timer_process"},
            "free_mac_info": {"wifi_log"},
            "clear_mac_queue": {"wifi_log", "free_mac_info"},
            "ieee80211_hostapd_ps_txcb": {"cnx_node_search", "ieee80211_pwrsave_txcb"},
            "cipher_type_map_public_to_internal": set(),
            "ieee80211_free_beacon_eb": {"ic_ebuf_recycle_tx"},
            "hostap_delete_ptk": {"wifi_softap_max_support_num", "ic_del_key"},
            "hostap_deliver_data": {"ic_ebuf_recycle_rx", "ieee80211_output"},
            "ieee80211_hostapd_data_txcb": {"cnx_node_search"},
            "wifi_ap_reg_rxcb": set(),
            "hostap_query_mac_in_list": {"wifi_log"},
            "hostap_add_in_mac_list": {"wifi_log", "hostap_query_mac_in_list"},
            "hostap_del_mac_info_from_list": {"wifi_log", "free_mac_info"},
            "ap_rx_cb": set(),
            "create_new_bss_for_sa_query_failed_sta": {
                "cnx_node_alloc", "wifi_log", "ieee80211_send_deauth_no_bss",
                "ieee80211_psq_init", "hostap_handle_timer",
            },
            "ap_sa_query_timeout_process": {
                "cnx_node_is_existing", "wifi_log", "ieee80211_send_mgmt", "pwrsave_flushq",
                "cnx_node_leave", "hostap_query_mac_in_list",
                "create_new_bss_for_sa_query_failed_sta", "hostap_del_mac_info_from_list",
            },
            "add_mic_ie_bip": {
                "ieee80211w_get_active_igtk_key_id", "ieee80211_crypto_bip_encrypt",
                "ieee80211_is_action_category_robust",
            },
            "wifi_softap_cur_max_ap_bss_num": set(),
            "ieee80211_hostap_attach": {
                "hostap_delete_ptk", "wifi_log", "wifi_get_macaddr", "ieee80211_gpsq_init",
                "ic_register_tx_cb", "ieee80211_hostapd_beacon_txcb", "ieee80211_hostapd_ps_txcb",
                "ieee80211_beacon_alloc", "ieee80211_hostap_send_beacon", "ic_reset_tbtt",
                "ic_get_next_tbtt",
            },
            "hostap_handle_timer_process": {
                "wifi_log", "cnx_node_is_existing", "pwrsave_flushq", "ieee80211_send_mgmt",
                "cnx_node_leave",
            },
            "hostap_auth_open": {
                "wifi_log", "cnx_node_search", "cnx_node_alloc", "ieee80211_send_deauth_no_bss",
                "wifi_event_post", "hostap_query_mac_in_list", "pwrsave_flushq",
                "ieee80211_psq_init", "hostap_handle_timer", "hostap_add_in_mac_list",
                "ieee80211_send_mgmt", "hostap_del_mac_info_from_list",
            },
            "hostap_recv_ctl": {
                "wifi_log", "ieee80211_send_deauth_no_bss", "ieee80211_send_mgmt", "cnx_node_leave",
                "ieee80211_send_nulldata", "ieee80211_set_tim", "chm_is_at_home_channel",
                "ic_tx_pkt", "ieee80211_recv_bar",
            },
            "wifi_softap_stop": {
                "ftm_responder_cleanup", "ieee80211_empty_txq", "clear_mac_queue",
                "hal_disable_softap_tsf", "ic_disable_crypto", "ic_del_key_all", "clear_ic_key",
                "ic_set_vif", "wifi_log", "pwrsave_flushq", "ieee80211_send_mgmt",
                "cnx_node_leave", "wifi_event_post",
            },
            "ap_try_sa_query_process": {
                "cnx_node_is_existing", "wifi_log", "ap_sa_query_timeout", "ap_try_sa_query",
                "ieee80211_send_action", "ap_sa_query_timeout_process",
            },
            "ieee80211_hostap_send_beacon_process": {
                "ic_interface_enabled", "wifi_log", "ieee80211_sta_is_connected",
                "esp_mesh_get_running_active_duty_cycle", "wifi_mesh_event_post",
                "ieee80211_beacon_alloc", "ic_get_next_tbtt", "chm_get_home_channel",
                "hal_get_tsf_time", "__divdi3", "__moddi3", "chm_get_band_from_chan",
                "chm_is_at_home_channel", "wifi_gpio_debug", "ic_tx_pkt",
            },
            "wifi_softap_start": {
                "wifi_set_default_ssid", "ic_set_beacon_int", "ic_set_vif",
                "chm_get_current_band", "chm_set_snd_chan", "wifi_nvs_get", "wifi_nvs_set",
                "ieee80211_adjust_2nd_chan", "wifi_nvs_commit", "wifi_log",
                "ieee80211_phy_init", "ieee80211_ht_deattach", "ieee80211_set_phy_bw",
                "ieee80211_is_40mhz_valid_bw", "chm_set_home_channel", "chm_set_current_channel",
                "ieee80211_hostap_attach", "wifi_event_post", "ieee80211_update_channel",
            },
            "hostap_input": {
                "wifi_get_macaddr", "wifi_log", "ieee80211_rfid_locp_recv", "cnx_node_search",
                "ieee80211_send_deauth_no_bss", "ieee80211_gettid", "cnx_rc_update_rssi",
                "ieee80211_crypto_decap", "hostap_recv_mgmt", "ic_ebuf_recycle_rx",
                "ieee80211_send_mgmt", "cnx_node_leave", "ieee80211_node_pwrsave",
                "ieee80211_ampdu_reorder", "ieee80211_decap", "ieee80211_decap_amsdu",
                "hostap_deliver_data", "hostap_recv_ctl",
            },
            "hostap_recv_mgmt": {
                "wifi_log", "wifi_get_macaddr", "ieee80211_find_ie", "cnx_node_search",
                "is_esp_mesh_assoc", "hostap_auth_open", "get_iav_key",
                "ic_is_mgmt_hwdecr_enabled", "offchan_in_progress", "offchan_recv_action",
                "ieee80211_recv_action", "ieee80211_parse_beacon", "is_esp_manufacturer_oui",
                "is_non_esp_oui", "esp_wifi_get_event_mask", "wifi_event_post",
                "ieee80211_send_proberesp", "ieee80211_send_deauth_no_bss", "cnx_node_alloc",
                "hostap_handle_timer", "cnx_node_leave", "hostap_query_mac_in_list",
                "hostap_add_in_mac_list", "ieee80211_send_mgmt", "hostap_del_mac_info_from_list",
                "ap_try_sa_query_process", "ic_del_key", "ieee80211_pwrsave_node_cleanup",
                "chm_get_current_band", "ieee80211_set_phy_bw", "ieee80211_update_channel",
                "ieee80211_ht_node_cleanup", "hostap_ht_operation_update", "ieee80211_psq_init",
                "ieee80211_setup_lr_rates", "ieee80211_ht_node_init", "ieee80211_ht_updatehtcap",
                "ieee80211_setup_rates", "ieee80211_is_lr_only", "ieee80211_setup_phy_mode",
                "cnx_rc_update_rssi", "cnx_node_join", "ieee80211_ccmp_decrypt",
                "ieee80211_decrypt_espnow_pkt", "ieee80211_is_action_category_robust",
            },
        }
        selected = w21_per_target[name]
        w21_locals = {
            "is_non_esp_oui", "is_esp_manufacturer_oui", "ieee80211_is_action_category_robust",
            "ieee80211_hostap_send_beacon", "ap_try_sa_query", "ap_sa_query_timeout",
            "free_mac_info", "clear_mac_queue",
        }
        if name in w21_locals:
            subprocess.run([tool("objcopy"), "--globalize-symbol=" + name, directory / "retail.o"], check=True)
        for loc in (selected & w21_locals):
            subprocess.run([tool("objcopy"), "--globalize-symbol=" + loc, directory / "retail.o"], check=True)
        same_member = selected & (w21_locals | {
            "hostap_query_mac_in_list", "hostap_add_in_mac_list", "hostap_del_mac_info_from_list",
            "hostap_handle_timer", "create_new_bss_for_sa_query_failed_sta",
            "hostap_delete_ptk", "ieee80211_hostapd_beacon_txcb", "ieee80211_hostapd_ps_txcb",
            "ap_sa_query_timeout_process", "ieee80211_hostap_attach", "hostap_deliver_data",
            "hostap_recv_ctl", "hostap_recv_mgmt", "hostap_auth_open", "ap_try_sa_query_process",
        })
        if same_member:
            obj_path = directory / "retail.o"
            image = bytearray(obj_path.read_bytes())
            with obj_path.open("rb") as stream:
                elf = shared.ELFFile(stream)
                symtab = elf.get_section_by_name(".symtab")
                rm_secs = []
                for idx, sym in enumerate(symtab.iter_symbols()):
                    if sym.name in same_member and sym["st_shndx"] != "SHN_UNDEF":
                        sec = elf.get_section(sym["st_shndx"])
                        entry = sym.entry.copy()
                        entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                        pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                        image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None:
                                rm_secs.extend(["--remove-section", ro_name])
            obj_path.write_bytes(image)
            if rm_secs:
                subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
            if name == "wifi_station_get_config_local":
                subprocess.run([tool("objcopy"), "--globalize-symbol", name, obj_path], check=True)
        (directory / "w21callbacks.S").write_text(wave21_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w21callbacks.S", "-o", "w21callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w21callbacks.o")
        sections.append(f".wave21_callbacks {wave21_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave21_callbacks)) }}")
    if family == "wave20":
        w20_per_target = {
            "wifi_nvs_cfg_item_init": set(),
            "wifi_nvs_sta_restore": set(),
            "wifi_nvs_ap_restore": set(),
            "ieee80211_nvs_set_default_ssid": {"sprintf"},
            "wifi_nvs_commit": set(),
            "wifi_nvs_set": {"strncpy"},
            "ieee80211_adjust_2nd_chan": {"chm_get_snd_chan_mode", "wifi_nvs_set"},
            "wifi_nvs_compare_cfg_diff": set(),
            "wifi_set_default_ssid": {"sprintf"},
            "wifi_nvs_validate_ap_ssid": {"wifi_set_default_ssid"},
            "wifi_nvs_validate_ap_password": set(),
            "wifi_nvs_validate_sta_password": set(),
            "wifi_nvs_validate_sta_sae_identifier": set(),
            "wifi_nvs_validate_country": set(),
            "wifi_nvs_validate_ap_chan": {"ieee80211_regdomain_check_ap_channel", "ieee80211_regdomain_ap_min_chan", "wifi_nvs_set"},
            "wifi_nvs_reset_current_ap_info": {"wifi_nvs_set", "wifi_nvs_commit"},
            "wifi_nvs_restore": {"wifi_nvs_load"},
            "wifi_nvs_deinit": set(),
            "wifi_nvs_init": {"wifi_nvs_cfg_init", "wifi_nvs_load", "wifi_nvs_deinit"},
            "wifi_nvs_load": {
                "wifi_nvs_validate_sta_sae_identifier", "wifi_nvs_validate_sta_password",
                "wifi_nvs_validate_sta_listen_interval", "wifi_nvs_validate_country",
                "wifi_nvs_validate_ap_ssid", "wifi_nvs_validate_ap_password",
                "wifi_nvs_validate_ap_chan", "wifi_nvs_validate_ap_num",
                "ieee80211_adjust_2nd_chan", "wifi_nvs_validate_lr_info", "wifi_nvs_commit",
            },
            "wifi_nvs_cfg_init": {"wifi_nvs_cfg_item_init"},
        }
        selected = w20_per_target[name]
        w20_locals = {"wifi_nvs_load"}
        if name in w20_locals:
            subprocess.run([tool("objcopy"), "--globalize-symbol=" + name, directory / "retail.o"], check=True)
        same_member = selected & (w20_locals | {
            "wifi_nvs_cfg_item_init", "wifi_nvs_cfg_init", "wifi_nvs_set", "wifi_nvs_commit",
            "wifi_set_default_ssid", "wifi_nvs_deinit", "ieee80211_adjust_2nd_chan",
            "wifi_nvs_validate_ap_ssid", "wifi_nvs_validate_ap_password",
            "wifi_nvs_validate_sta_password", "wifi_nvs_validate_sta_sae_identifier",
            "wifi_nvs_validate_country", "wifi_nvs_validate_ap_chan",
            "wifi_nvs_validate_ap_num", "wifi_nvs_validate_sta_listen_interval",
            "wifi_nvs_validate_lr_info",
        })
        if same_member:
            obj_path = directory / "retail.o"
            image = bytearray(obj_path.read_bytes())
            with obj_path.open("rb") as stream:
                elf = shared.ELFFile(stream)
                symtab = elf.get_section_by_name(".symtab")
                rm_secs = []
                for idx, sym in enumerate(symtab.iter_symbols()):
                    if sym.name in same_member and sym["st_shndx"] != "SHN_UNDEF":
                        sec = elf.get_section(sym["st_shndx"])
                        entry = sym.entry.copy()
                        entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                        pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                        image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None:
                                rm_secs.extend(["--remove-section", ro_name])
                        if sec.name == ".text.wifi_nvs_set":
                            rm_secs.extend(["--remove-section", ".rodata.wifi_nvs_set"])
            obj_path.write_bytes(image)
            if rm_secs:
                subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
            if name == "wifi_station_get_config_local":
                subprocess.run([tool("objcopy"), "--globalize-symbol", name, obj_path], check=True)
        (directory / "w20callbacks.S").write_text(wave20_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w20callbacks.S", "-o", "w20callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w20callbacks.o")
        sections.append(f".wave20_callbacks {wave20_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave20_callbacks)) }}")
    if family == "wave19":
        w19_per_target = {
            "is_rsne_override_oui": set(),
            "wpa_cipher": set(),
            "rsn_cipher": set(),
            "ieee80211_deliver_data": set(),
            "ieee80211_decap": {"ic_ebuf_recycle_rx"},
            "ieee80211_is_11b_rate": set(),
            "ieee80211_alloc_challenge": set(),
            "ieee80211_parse_wpa": {"wpa_cipher"},
            "ieee80211_rsn_cipher_priority": set(),
            "ieee80211_better_rsn_pairwise_cipher": {"ieee80211_rsn_cipher_priority"},
            "ieee80211_amsdu_negotiate": set(),
            "ieee80211_is_ht_cipher": set(),
            "ieee80211_parse_wapi": set(),
            "ieee80211_parse_action": set(),
            "ieee80211_setup_rateset": set(),
            "ieee80211_parse_beacon": {"is_rsne_override_oui", "ieee80211_regdomain_chan_in_range"},
            "ieee80211_parse_rsn": {
                "is_rsne_override_oui", "rsn_cipher", "ieee80211_better_rsn_pairwise_cipher",
                "sta_is_wifi_ent_enabled", "sta_is_wpa3_enabled", "sta_is_11r_enabled",
            },
        }
        selected = w19_per_target[name]
        w19_locals = {"is_rsne_override_oui", "wpa_cipher", "rsn_cipher"}
        if name in w19_locals:
            subprocess.run([tool("objcopy"), "--globalize-symbol=" + name, directory / "retail.o"], check=True)
        same_member = selected & (w19_locals | {"ieee80211_rsn_cipher_priority", "ieee80211_better_rsn_pairwise_cipher"})
        if same_member:
            obj_path = directory / "retail.o"
            image = bytearray(obj_path.read_bytes())
            with obj_path.open("rb") as stream:
                elf = shared.ELFFile(stream)
                symtab = elf.get_section_by_name(".symtab")
                rm_secs = []
                for idx, sym in enumerate(symtab.iter_symbols()):
                    if sym.name in same_member and sym["st_shndx"] != "SHN_UNDEF":
                        sec = elf.get_section(sym["st_shndx"])
                        entry = sym.entry.copy()
                        entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                        pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                        image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None:
                                rm_secs.extend(["--remove-section", ro_name])
                        if sec.name == ".text.wifi_nvs_set":
                            rm_secs.extend(["--remove-section", ".rodata.wifi_nvs_set"])
            obj_path.write_bytes(image)
            if rm_secs:
                subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
            if name == "wifi_station_get_config_local":
                subprocess.run([tool("objcopy"), "--globalize-symbol", name, obj_path], check=True)
        (directory / "w19callbacks.S").write_text(wave19_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w19callbacks.S", "-o", "w19callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w19callbacks.o")
        sections.append(f".wave19_callbacks {wave19_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave19_callbacks)) }}")
    if family == "wave18":
        w18_per_target = {
            "offchan_in_progress": set(),
            "offchan_tx_in_progress": set(),
            "offchan_roc_in_progress": set(),
            "offchan_trigger_in_progress": {"offchan_in_progress"},
            "offchan_recv_action": set(),
            "offchan_send_action_tx_status": {"wifi_event_post"},
            "roc_op_end": {
                "pm_offchan_is_waiting", "pm_offchan_execute_ready_cb", "chm_get_home_channel",
                "chm_return_home_channel", "chm_release_lock", "pm_on_channel", "pm_wake_done",
                "sta_reset_beacon_timeout", "wifi_set_rx_policy", "wifi_event_post",
            },
            "roc_sess_handler": {
                "roc_op_start", "roc_op_end", "chm_start_op", "chm_release_lock",
                "pm_on_channel", "pm_wake_done", "wifi_event_post",
            },
            "roc_op_start": {
                "chm_cancel_op", "wifi_set_rx_policy", "ieee80211_sta_is_connected",
                "chm_get_current_channel", "ftm_initiator_offchan_negotiate_sess",
            },
            "offchan_txop_start": {
                "chm_cancel_op", "ieee80211_sta_is_connected", "mt_get_peer_info",
                "ieee80211_construct_action_vendor_spec", "wifi_get_macaddr", "cnx_node_search",
                "ieee80211_get_robustmgtframe", "ieee80211_getmgtframe", "ieee80211_set_tx_desc",
                "ieee80211_setup_robust_mgmtframe", "ieee80211_post_hmac_tx",
            },
            "offchan_txop_end": {
                "pm_offchan_is_waiting", "pm_offchan_execute_ready_cb", "chm_get_home_channel",
                "chm_return_home_channel", "pm_on_channel", "pm_wake_done",
                "sta_reset_beacon_timeout", "offchan_send_action_tx_status", "chm_release_lock",
                "ic_ebuf_recycle_tx",
            },
            "offchan_action_tx_sess_handler": {
                "offchan_txop_start", "offchan_txop_end", "chm_start_op",
            },
            "offchan_roc_req": {
                "wifi_check_chan_param", "chm_acquire_lock", "chm_release_lock",
                "chm_get_current_channel", "pm_wake_up", "pm_offchan_ready_or_defer",
                "roc_sess_handler", "roc_op_end", "pm_wake_done", "chm_cancel_op",
            },
            "offchan_action_tx_req": {
                "wifi_check_chan_param", "chm_acquire_lock", "chm_release_lock",
                "chm_get_current_channel", "pm_wake_up", "pm_offchan_ready_or_defer",
                "offchan_action_tx_sess_handler", "offchan_txop_end", "pm_wake_done", "chm_cancel_op",
            },
        }
        selected = w18_per_target[name]
        w18_locals = {
            "roc_op_end", "roc_sess_handler", "roc_op_start",
            "offchan_txop_start", "offchan_txop_end", "offchan_action_tx_sess_handler",
        }
        if name in w18_locals:
            subprocess.run([tool("objcopy"), "--globalize-symbol=" + name, directory / "retail.o"], check=True)
        same_member = selected & (w18_locals | {"offchan_in_progress", "offchan_send_action_tx_status"})
        if same_member:
            obj_path = directory / "retail.o"
            image = bytearray(obj_path.read_bytes())
            with obj_path.open("rb") as stream:
                elf = shared.ELFFile(stream)
                symtab = elf.get_section_by_name(".symtab")
                rm_secs = []
                for idx, sym in enumerate(symtab.iter_symbols()):
                    if sym.name in same_member and sym["st_shndx"] != "SHN_UNDEF":
                        sec = elf.get_section(sym["st_shndx"])
                        entry = sym.entry.copy()
                        entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                        pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                        image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None:
                                rm_secs.extend(["--remove-section", ro_name])
                        if sec.name == ".text.wifi_nvs_set":
                            rm_secs.extend(["--remove-section", ".rodata.wifi_nvs_set"])
            obj_path.write_bytes(image)
            if rm_secs:
                subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
            if name == "wifi_station_get_config_local":
                subprocess.run([tool("objcopy"), "--globalize-symbol", name, obj_path], check=True)
        (directory / "w18callbacks.S").write_text(wave18_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w18callbacks.S", "-o", "w18callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w18callbacks.o")
        sections.append(f".wave18_callbacks {wave18_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave18_callbacks)) }}")
    if family == "wave17":
        w17_per_target = {
            "ieee80211_crypto_attach": set(),
            "ieee80211_crypto_available": set(),
            "ieee80211_crypto_setkey": set(),
            "ieee80211_get_cipher_mic_len": set(),
            "ieee80211_crypto_encap": set(),
            "ieee80211_crypto_decap": set(),
            "ieee80211_crypto_bip_encrypt": {
                "ieee80211w_get_active_igtk_key_id", "ieee80211w_get_igtk_from_keyidx",
            },
            "ieee80211_crypto_bip_encrypt_with_key": set(),
            "ieee80211_crypto_bip_verify_with_key": set(),
            "ieee80211_crypto_aes_128_cmac_decrypt": {"ieee80211w_get_igtk_from_keyidx"},
            "ieee80211_crypto_gmac_decrypt": {"ieee80211w_get_igtk_from_keyidx"},
        }
        selected = w17_per_target[name]
        (directory / "w17callbacks.S").write_text(wave17_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w17callbacks.S", "-o", "w17callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w17callbacks.o")
        sections.append(f".wave17_callbacks {wave17_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave17_callbacks)) }}")
    if family == "wave16":
        w16_per_target = {
            "ieee80211_public_action_recv_mesh_awake": set(),
            "ieee80211_mesh_quick_init": {
                "pp_register_tx_cb", "ieee80211_hostapd_data_txcb", "ieee80211_init_mesh_assoc_ie",
                "esp_wifi_internal_set_msdu_lifetime", "esp_wifi_internal_set_retry_counter",
                "wDev_Mesh_Enable_Tsf", "ieee80211_recv_action_register",
                "ieee80211_public_action_recv_mesh_awake",
            },
            "ieee80211_mesh_quick_deinit": {"wDev_Mesh_Disable_Tsf", "pp_unregister_tx_cb"},
            "ieee80211_vnd_mesh_update_beacon": set(),
            "ieee80211_vnd_mesh_fully_associated": set(),
            "is_esp_mesh_assoc": set(),
            "ieee80211_public_action_send_mesh_awake": {
                "wifi_get_macaddr", "ieee80211_getmgtframe", "ieee80211_send_setup",
                "ieee80211_set_tx_desc", "chm_is_at_home_channel", "ic_tx_pkt",
            },
            "get_iav_key": set(),
            "register_ieee80211_action_vendor_get_key_cb": set(),
            "unregister_ieee80211_action_vendor_get_key_cb": set(),
            "ieee80211_add_action_vendor_spec_esp": {"ic_get_random"},
            "ieee80211_alloc_action_vendor_spec": {
                "roundup2", "ieee80211_alloc_tx_buf",
                "ieee80211_add_action_vendor_spec_esp", "ieee80211_add_ie_vendor_esp_now",
            },
            "ieee80211_construct_action_vendor_spec": {
                "chm_get_current_band", "wifi_get_macaddr", "get_iav_key", "cnx_node_search",
                "ieee80211_alloc_action_vendor_spec", "ic_get_default_sched",
                "ic_get_espnow_rate", "ieee80211_set_tx_pti", "ieee80211_espnow_get_init_flag",
            },
            "ieee80211_send_action_vendor_spec": {"ieee80211_construct_action_vendor_spec", "ieee80211_post_hmac_tx"},
            "ieee80211_recv_action_vendor_esp_now": set(),
            "ieee80211_recv_action_vendor_spec": {"get_iav_key", "ieee80211_recv_action_vendor_esp_now"},
            "ieee80211_action_vendor_spec_attach": {"ieee80211_recv_action_register", "ieee80211_recv_action_vendor_spec"},
            "register_ieee80211_action_vendor_spec_cb": set(),
            "unregister_ieee80211_action_vendor_spec_cb": set(),
            "ieee80211_action_vendor_reset_seq_state": set(),
        }
        selected = w16_per_target[name]
        same_member = selected & {
            "ieee80211_public_action_recv_mesh_awake", "ieee80211_add_action_vendor_spec_esp",
            "get_iav_key", "ieee80211_alloc_action_vendor_spec",
            "ieee80211_construct_action_vendor_spec", "ieee80211_recv_action_vendor_esp_now",
            "ieee80211_recv_action_vendor_spec",
        }
        if same_member:
            obj_path = directory / "retail.o"
            image = bytearray(obj_path.read_bytes())
            with obj_path.open("rb") as stream:
                elf = shared.ELFFile(stream)
                symtab = elf.get_section_by_name(".symtab")
                rm_secs = []
                for idx, sym in enumerate(symtab.iter_symbols()):
                    if sym.name in same_member and sym["st_shndx"] != "SHN_UNDEF":
                        sec = elf.get_section(sym["st_shndx"])
                        entry = sym.entry.copy()
                        entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                        pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                        image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None:
                                rm_secs.extend(["--remove-section", ro_name])
                        if sec.name == ".text.wifi_nvs_set":
                            rm_secs.extend(["--remove-section", ".rodata.wifi_nvs_set"])
            obj_path.write_bytes(image)
            if rm_secs:
                subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
            if name == "wifi_station_get_config_local":
                subprocess.run([tool("objcopy"), "--globalize-symbol", name, obj_path], check=True)
        (directory / "w16callbacks.S").write_text(wave16_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w16callbacks.S", "-o", "w16callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w16callbacks.o")
        sections.append(f".wave16_callbacks {wave16_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave16_callbacks)) }}")
    if family == "wave15":
        w15_per_target = {
            "ieee80211w_get_active_igtk_key_id": set(),
            "ieee80211w_get_igtk_from_keyidx": set(),
            "esp_wifi_set_igtk_internal": {"wifi_log"},
            "esp_wifi_sta_disable_wpa2_authmode_internal": {"wifi_log"},
            "esp_wifi_set_wps_cb_internal": {"wifi_init_completed", "wifi_set_wps_cb_process", "ieee80211_ioctl"},
            "esp_wifi_set_rssi_threshold": {"wifi_init_completed", "wifi_set_rssi_threshold", "ieee80211_ioctl"},
            "esp_wifi_get_sta_key_internal": {"esp_wifi_get_sta_hw_key_idx_internal", "ic_get_key"},
            "esp_wifi_sta_get_bss_channel_internal": {"wifi_sta_get_bss_channel_process", "ieee80211_ioctl"},
            "esp_wifi_set_sta_key_internal": {"esp_wifi_get_sta_hw_key_idx_internal", "ppInstallKey"},
            "esp_wifi_register_mgmt_frame_internal": {"wifi_init_completed", "wifi_register_mgmt_frame", "ieee80211_ioctl"},
            "wifi_sta_get_bss_channel_process": {"cnx_rc_search", "wifi_log"},
            "esp_wifi_ap_deauth_internal": {"esp_mesh_map_deauth", "wifi_ap_remove_sta_node_process", "ieee80211_ioctl"},
            "esp_wifi_sta_wpa2_ent_enable_internal": {"wifi_init_completed", "wifi_wpa2_ent_enable_process", "ieee80211_ioctl"},
            "esp_wifi_sta_wpa2_ent_disable_internal": {"wifi_init_completed", "wifi_wpa2_ent_disable_process", "ieee80211_ioctl"},
            "esp_wifi_set_appie_internal": {"wifi_init_completed", "wifi_set_appie_process", "ieee80211_ioctl"},
            "esp_wifi_get_assoc_bssid_internal": set(),
            "esp_wifi_wpa_ptk_init_done_internal": {"cnx_node_search", "wifi_log", "wifi_event_post"},
            "esp_wifi_sta_get_ie": {"cnx_rc_search", "wifi_log"},
            "esp_wifi_remain_on_channel": {"wifi_init_completed", "wifi_log", "wifi_roc_process", "ieee80211_ioctl"},
            "esp_wifi_send_mgmt_frm_internal": {"wifi_init_completed", "wifi_log", "wifi_send_mgmt_frame", "ieee80211_ioctl"},
            "esp_wifi_action_tx_req": {"wifi_init_completed", "wifi_log", "wifi_action_tx_process", "ieee80211_ioctl"},
            "ppInstallKey": {
                "ieee80211_set_sta_gtk_index", "ppClearRxFragment", "ic_del_key",
                "ieee80211_get_spp", "ic_set_key", "wifi_init_key", "ieee80211_set_key",
            },
            "esp_wifi_set_ap_key_internal": {
                "ieee80211_set_gtk", "ieee80211_get_ptk", "ic_del_key", "ic_del_ptk_and_gtk_alg",
                "ieee80211_get_spp", "ic_set_key", "ppClearRxFragment", "wifi_init_key", "ieee80211_set_key",
            },
            "wifi_set_rx_policy": {"ic_set_mac", "ic_set_bssid", "ic_set_rx_policy", "ic_set_rx_policy_ubssid_check"},
            "esp_wifi_op_class_supported_internal": {
                "esp_wifi_get_country_code", "ieee80211_get_regdomain", "esp_wifi_get_band_mode",
                "ieee80211_regdomain_chan_in_range", "get_channel_max_bandwidth", "chm_get_band_from_chan",
            },
        }
        selected = w15_per_target[name]
        if "esp_wifi_get_sta_hw_key_idx_internal" in selected:
            subprocess.run([tool("objcopy"), "--globalize-symbol=esp_wifi_get_sta_hw_key_idx_internal",
                            directory / "retail.o"], check=True)
        same_member = selected & {
            "esp_wifi_get_sta_hw_key_idx_internal", "wifi_sta_get_bss_channel_process", "ppInstallKey",
            "ieee80211_set_sta_gtk_index", "ieee80211_get_spp", "wifi_init_key",
            "ieee80211_set_key", "ieee80211_set_gtk", "ieee80211_get_ptk",
        }
        if same_member:
            obj_path = directory / "retail.o"
            image = bytearray(obj_path.read_bytes())
            with obj_path.open("rb") as stream:
                elf = shared.ELFFile(stream)
                symtab = elf.get_section_by_name(".symtab")
                rm_secs = []
                for idx, sym in enumerate(symtab.iter_symbols()):
                    if sym.name in same_member and sym["st_shndx"] != "SHN_UNDEF":
                        sec = elf.get_section(sym["st_shndx"])
                        entry = sym.entry.copy()
                        entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                        pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                        image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None:
                                rm_secs.extend(["--remove-section", ro_name])
                        if sec.name == ".text.wifi_nvs_set":
                            rm_secs.extend(["--remove-section", ".rodata.wifi_nvs_set"])
            obj_path.write_bytes(image)
            if "ppInstallKey" in same_member:
                rm_secs.extend(["--remove-section", ".rodata.ppInstallKey"])
            if rm_secs:
                subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
        (directory / "w15callbacks.S").write_text(wave15_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w15callbacks.S", "-o", "w15callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w15callbacks.o")
        sections.append(f".wave15_callbacks {wave15_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave15_callbacks)) }}")
    if family == "wave14":
        w14_per_target = {
            "esp_wifi_del_key_internal": {"ic_del_key"},
            "esp_wifi_get_key_internal": {"ic_get_key"},
            "esp_wifi_set_wps_start_flag_internal": {"wifi_set_wps_start_flag"},
            "esp_wifi_unset_appie_internal": {"esp_wifi_set_appie_internal"},
            "esp_wifi_auth_done_internal": {"cnx_auth_done"},
            "esp_wifi_register_eapol_txdonecb_internal": {"wifi_sta_reg_eapol_txdone_cb"},
            "esp_wifi_get_macaddr_internal": {"wifi_get_macaddr"},
            "esp_wifi_register_tx_cb_internal": {"ic_register_tx_cb"},
            "esp_wifi_ap_set_group_mgmt_cipher_internal": {"cipher_type_map_public_to_internal"},
            "ieee80211_get_ptk": {"cnx_node_search"},
            "esp_wifi_register_wpa2_cb_internal": {"esp_wifi_unregister_wpa2_cb_internal"},
            "ieee80211_register_wapi_cb": {"ieee80211_unregister_wapi_cb"},
            "esp_wifi_register_wpa_cb_internal": {"esp_wifi_unregister_wpa_cb_internal"},
            "wifi_init_key": set(),
            "wifi_sta_connect_internal_process": {"cnx_do_handoff_internal"},
            "esp_wifi_ap_is_sta_sae_reauth_node": {"cnx_node_search"},
            "esp_wifi_sta_update_ap_info_internal": {"wifi_nvs_set", "wifi_nvs_commit"},
            "esp_wifi_enable_sae_pk_only_mode_internal": {"wifi_log"},
            "esp_wifi_deauthenticate_internal": {"ieee80211_sta_new_state"},
            "esp_wifi_sta_notify_dpp_config_set_internal": {"wifi_log"},
            "esp_wifi_sta_connect_internal": {"wifi_init_completed", "wifi_sta_connect_internal_process", "esp_wifi_ipc_internal"},
            "esp_wifi_set_key_internal": {"ieee80211_get_spp", "ic_set_key"},
            "esp_wifi_get_config_sae_pwe_h2e_internal": {"wifi_log"},
            "ieee80211_get_spp": {"cnx_node_search"},
            "esp_wifi_sta_disable_owe_trans_internal": {"wifi_log"},
            "esp_wifi_ap_notify_node_sae_auth_done": {"wifi_ap_sta_sae_auth_done_process", "ieee80211_ioctl"},
            "ieee80211_set_gtk": {"wifi_log", "cnx_node_search"},
            "esp_wifi_internal_supplicant_header_md5_check": {"net80211_printf"},
            "esp_wifi_set_wps_type_internal": {"wifi_init_completed", "wifi_set_wps_type_process", "ieee80211_ioctl"},
            "esp_wifi_set_wps_status_internal": {"wifi_init_completed", "wifi_set_wps_status_process", "ieee80211_ioctl"},
        }
        selected = w14_per_target[name]
        same_member = selected & {
            "esp_wifi_set_appie_internal", "esp_wifi_unregister_wpa2_cb_internal",
            "ieee80211_unregister_wapi_cb", "esp_wifi_unregister_wpa_cb_internal",
            "wifi_sta_connect_internal_process", "ieee80211_get_spp",
        }
        if same_member:
            obj_path = directory / "retail.o"
            image = bytearray(obj_path.read_bytes())
            with obj_path.open("rb") as stream:
                elf = shared.ELFFile(stream)
                symtab = elf.get_section_by_name(".symtab")
                rm_secs = []
                for idx, sym in enumerate(symtab.iter_symbols()):
                    if sym.name in same_member and sym["st_shndx"] != "SHN_UNDEF":
                        sec = elf.get_section(sym["st_shndx"])
                        entry = sym.entry.copy()
                        entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                        pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                        image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None:
                                rm_secs.extend(["--remove-section", ro_name])
                        if sec.name == ".text.wifi_nvs_set":
                            rm_secs.extend(["--remove-section", ".rodata.wifi_nvs_set"])
            obj_path.write_bytes(image)
            if rm_secs:
                subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
            if name == "wifi_station_get_config_local":
                subprocess.run([tool("objcopy"), "--globalize-symbol", name, obj_path], check=True)
        (directory / "w14callbacks.S").write_text(wave14_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w14callbacks.S", "-o", "w14callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w14callbacks.o")
        sections.append(f".wave14_callbacks {wave14_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave14_callbacks)) }}")
    if family == "wave13":
        if name == "esp_wifi_get_sta_hw_key_idx_internal":
            subprocess.run([tool("objcopy"), "--globalize-symbol=" + name, directory / "retail.o"], check=True)
        (directory / "w13callbacks.S").write_text(wave13_callbacks.stub_asm())
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w13callbacks.S", "-o", "w13callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w13callbacks.o")
        sections.append(f".wave13_callbacks {wave13_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave13_callbacks)) }}")
    if family == "wave11":
        w11_per_target = {
            "ieee80211_send_sa_query": {"ieee80211_get_robustmgtframe", "ieee80211_set_tx_desc", "ieee80211_mgmt_output"},
            "ieee80211_send_sa_query_resp": {"ieee80211_send_sa_query"},
            "ieee80211_send_sa_query_req": {"ieee80211_send_sa_query"},
            "ieee80211_recv_sa_query_req": {"ieee80211_send_action"},
            "ieee80211_recv_sa_query_resp": {"hostap_query_mac_in_list", "hostap_del_mac_info_from_list"},
            "band2str": set(),
            "ieee80211_ifattach": {
                "ieee80211_phy_init", "ieee80211_crypto_attach", "ieee80211_proto_attach",
                "ieee80211_ht_attach", "ieee80211_rate_ref_init", "ieee80211_scan_attach",
                "ieee80211_action_vendor_spec_attach", "ieee80211_ftm_attach",
                "ieee80211_user_ie_init", "ieee80211_freedom_init", "ieee80211_rfid_locp_recv_reset",
            },
            "ieee80211_ifdetach": {
                "ieee80211_freedom_deinit", "ieee80211_ftm_detach",
                "ieee80211_scan_deattach", "ieee80211_phy_deinit",
            },
            "wifi_destroy_softap": {
                "ieee80211_ht_deattach", "ftm_responder_cleanup",
                "ic_register_rx_cb", "ic_set_interface", "ieee80211_free_beacon_eb",
            },
            "wifi_destroy_sta": {
                "ieee80211_ht_deattach", "cnx_clear_blacklist", "cnx_remove_all_rc",
                "ic_register_rx_cb", "ic_set_interface",
            },
            "wifi_create_softap": {
                "chm_get_current_band", "ieee80211_phy_init", "ieee80211_ht_attach",
                "ap_rx_cb", "ic_register_rx_cb", "ieee80211_setup_pmf", "ic_set_interface",
            },
            "wifi_create_sta": {
                "chm_get_current_band", "ieee80211_phy_init", "ieee80211_ht_attach",
                "sta_rx_cb", "ic_register_rx_cb", "sta_michael_mic_failure",
                "ic_register_michael_mic_failure_cb", "ieee80211_setup_pmf", "ic_set_interface",
            },
            "wifi_mode_set": {"wifi_create_sta", "wifi_destroy_sta"},
        }
        selected = w11_per_target[name]
        w11_locals = {
            "ieee80211_send_sa_query", "ieee80211_send_sa_query_resp",
            "ieee80211_send_sa_query_req", "ieee80211_recv_sa_query_req",
            "ieee80211_recv_sa_query_resp",
        }
        glob_syms = ({name} & w11_locals) | (selected & w11_locals)
        if glob_syms:
            subprocess.run([tool("objcopy"), *["--globalize-symbol=" + s for s in glob_syms],
                            directory / "retail.o"], check=True)
        same_member = selected & {
            "ieee80211_send_sa_query", "ieee80211_rate_ref_init", "ieee80211_user_ie_init",
            "ieee80211_freedom_init", "ieee80211_freedom_deinit", "ieee80211_setup_pmf",
            "wifi_create_sta", "wifi_destroy_sta",
        }
        if same_member:
            obj_path = directory / "retail.o"
            image = bytearray(obj_path.read_bytes())
            with obj_path.open("rb") as stream:
                elf = shared.ELFFile(stream)
                symtab = elf.get_section_by_name(".symtab")
                rm_secs = []
                for idx, sym in enumerate(symtab.iter_symbols()):
                    if sym.name in same_member and sym["st_shndx"] != "SHN_UNDEF":
                        sec = elf.get_section(sym["st_shndx"])
                        entry = sym.entry.copy()
                        entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                        pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                        image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None:
                                rm_secs.extend(["--remove-section", ro_name])
                        if sec.name == ".text.wifi_nvs_set":
                            rm_secs.extend(["--remove-section", ".rodata.wifi_nvs_set"])
            obj_path.write_bytes(image)
            if rm_secs:
                subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
            if name == "wifi_station_get_config_local":
                subprocess.run([tool("objcopy"), "--globalize-symbol", name, obj_path], check=True)
        (directory / "w11callbacks.S").write_text(wave11_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w11callbacks.S", "-o", "w11callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w11callbacks.o")
        sections.append(f".wave11_callbacks {wave11_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave11_callbacks)) }}")
    if family == "wave10":
        w10_per_target = {
            "ieee80211_rate_ref_init": set(),
            "ieee80211_get_tx_info_from_eb": set(),
            "ieee80211_freedom_inside_cb": {"ieee80211_get_tx_info_from_eb"},
            "ieee80211_freedom_init": {"ieee80211_freedom_inside_cb", "ic_register_tx_cb"},
            "ieee80211_freedom_deinit": {"pp_unregister_tx_cb"},
            "ieee80211_user_ie_init": set(),
            "wifi_recycle_rx_pkt": {"ic_ebuf_recycle_rx"},
            "ieee80211_find_elem_match": set(),
            "ieee80211_find_ie_match": {"ieee80211_find_elem_match"},
            "ieee80211_find_elem": {"ieee80211_find_elem_match"},
            "ieee80211_find_ext_elem": {"ieee80211_find_elem_match"},
            "ieee80211_find_ie": {"ieee80211_find_elem"},
            "ieee80211_find_ext_ie": {"ieee80211_find_ext_elem"},
            "ieee80211_setup_pmf": {
                "ieee80211_recv_action_register", "ieee80211_send_action_register",
                "ieee80211_recv_sa_query_req", "ieee80211_recv_sa_query_resp",
                "ieee80211_send_sa_query_req", "ieee80211_send_sa_query_resp",
            },
            "ieee80211_is_robust_mgmt_frm": set(),
        }
        selected = w10_per_target[name]
        same_member = selected & {
            "ieee80211_get_tx_info_from_eb", "ieee80211_freedom_inside_cb",
            "ieee80211_find_elem_match", "ieee80211_find_elem", "ieee80211_find_ext_elem",
            "ieee80211_recv_sa_query_req", "ieee80211_recv_sa_query_resp",
            "ieee80211_send_sa_query_req", "ieee80211_send_sa_query_resp",
        }
        if same_member:
            local_sa = same_member & {
                "ieee80211_recv_sa_query_req", "ieee80211_recv_sa_query_resp",
                "ieee80211_send_sa_query_req", "ieee80211_send_sa_query_resp",
            }
            if local_sa:
                subprocess.run([tool("objcopy"), *["--globalize-symbol=" + s for s in local_sa],
                                directory / "retail.o"], check=True)
            obj_path = directory / "retail.o"
            image = bytearray(obj_path.read_bytes())
            with obj_path.open("rb") as stream:
                elf = shared.ELFFile(stream)
                symtab = elf.get_section_by_name(".symtab")
                rm_secs = []
                for idx, sym in enumerate(symtab.iter_symbols()):
                    if sym.name in same_member and sym["st_shndx"] != "SHN_UNDEF":
                        sec = elf.get_section(sym["st_shndx"])
                        entry = sym.entry.copy()
                        entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                        pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                        image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None:
                                rm_secs.extend(["--remove-section", ro_name])
                        if sec.name == ".text.wifi_nvs_set":
                            rm_secs.extend(["--remove-section", ".rodata.wifi_nvs_set"])
            obj_path.write_bytes(image)
            if rm_secs:
                subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
            if name == "wifi_station_get_config_local":
                subprocess.run([tool("objcopy"), "--globalize-symbol", name, obj_path], check=True)
        (directory / "w10callbacks.S").write_text(wave10_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w10callbacks.S", "-o", "w10callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w10callbacks.o")
        sections.append(f".wave10_callbacks {wave10_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave10_callbacks)) }}")
    if family == "wave9":
        w9_per_target = {
            "ieee80211_timer_connect": set(),
            "ieee80211_ampdu_age_handle": {"ieee80211_ampdu_age_all"},
            "ieee80211_addba": {"addba_timeout_process"},
            "ieee80211_chm_dwell": {"chm_end_op_timeout_process"},
            "ieee80211_csa": {"cnx_csa_fn_process"},
            "ieee80211_ftm_sess_timeout": {"ieee80211_ftm_sess_timeout_process"},
            "ieee80211_ftm_req_timeout": {"ieee80211_ftm_req_timeout_process"},
            "ieee80211_tx_ftm_msmt": {"ieee80211_tx_ftm_msmt_process"},
            "ieee80211_send_ftmr": {"ieee80211_send_ftmr_process"},
            "ieee80211_ap_try_sa_query": {"ap_try_sa_query_process"},
            "ieee80211_ap_sa_query_timeout": {"ap_sa_query_timeout_process"},
            "ieee80211_sta_reset_rmac": {"esp_sta_reset_rmac_process"},
            "ieee80211_send_wake_null": {"send_wake_null_timeout_process"},
            "ieee80211_cnx_connect_next_ap": {"cnx_connect_next_ap_timeout_process"},
            "ieee80211_sta_retry_assoc": {"sta_retry_assoc"},
            "ieee80211_sta_sa_query_timeout": {"sta_sa_query_process_timeout"},
            "ieee80211_sta_try_sa_query": {"sta_try_sa_query_process"},
            "ieee80211_assoc": {"cnx_assoc_timeout_process"},
            "ieee80211_auth": {"cnx_auth_timeout_process"},
            "ieee80211_handshake": {"cnx_handshake_timeout_process"},
            "ieee80211_beacon": {"cnx_beacon_timeout_process"},
            "ieee80211_probe_send": {"mgd_probe_send_timeout_process"},
            "ieee80211_scan_enter_op_chan": {"scan_enter_oper_channel_process"},
            "ieee80211_scan_inter_chan": {"scan_inter_channel_timeout_process"},
            "ieee80211_hostap_handle": {"hostap_handle_timer_process"},
            "ieee80211_send_beacon": {"ieee80211_hostap_send_beacon_process"},
            "ieee80211_register_ftm_timer": {
                "ieee80211_send_ftmr", "ieee80211_tx_ftm_msmt",
                "ieee80211_ftm_req_timeout", "ieee80211_ftm_sess_timeout",
            },
            "ieee80211_register_hostap_timer": {"ieee80211_send_beacon", "ieee80211_hostap_handle"},
            "ieee80211_timer_do_process": set(),
            "ieee80211_timer_process": {"wifi_api_lock", "wifi_get_init_state", "wifi_api_unlock", "pp_post"},
        }
        selected = w9_per_target[name]
        w9_globals = {
            "ieee80211_ap_try_sa_query", "ieee80211_ap_sa_query_timeout",
            "ieee80211_register_ftm_timer", "ieee80211_register_hostap_timer",
            "ieee80211_timer_do_process", "ieee80211_timer_process",
        }
        if name not in w9_globals:
            subprocess.run([tool("objcopy"), "--globalize-symbol=" + name, directory / "retail.o"], check=True)
        # For register_ftm_timer / register_hostap_timer / timer_do_process, strip .data.g_timer_info
        # from retail.o so .data.g_timer_info doesn't pull in unrelated static handlers, and globalize+strip
        # any same-member handlers referenced by register_*.
        if name in ("ieee80211_register_ftm_timer", "ieee80211_register_hostap_timer", "ieee80211_timer_do_process"):
            same_handlers = selected & {
                "ieee80211_send_ftmr", "ieee80211_tx_ftm_msmt",
                "ieee80211_ftm_req_timeout", "ieee80211_ftm_sess_timeout",
                "ieee80211_send_beacon", "ieee80211_hostap_handle",
            }
            if same_handlers:
                subprocess.run([tool("objcopy"), *["--globalize-symbol=" + s for s in same_handlers],
                                directory / "retail.o"], check=True)
            obj_path = directory / "retail.o"
            image = bytearray(obj_path.read_bytes())
            with obj_path.open("rb") as stream:
                elf = shared.ELFFile(stream)
                symtab = elf.get_section_by_name(".symtab")
                rm_secs = ["--remove-section", ".data.g_timer_info"]
                for idx, sym in enumerate(symtab.iter_symbols()):
                    if sym.name in same_handlers and sym["st_shndx"] != "SHN_UNDEF":
                        sec = elf.get_section(sym["st_shndx"])
                        entry = sym.entry.copy()
                        entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                        pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                        image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None:
                                rm_secs.extend(["--remove-section", ro_name])
                        if sec.name == ".text.wifi_nvs_set":
                            rm_secs.extend(["--remove-section", ".rodata.wifi_nvs_set"])
                    elif sym.name in ("g_timer_info", ".LANCHOR36") and sym["st_shndx"] != "SHN_UNDEF":
                        entry = sym.entry.copy()
                        entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                        pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                        image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
            obj_path.write_bytes(image)
            subprocess.run([tool("objcopy"), "--redefine-sym", ".LANCHOR36=g_timer_info",
                            *rm_secs, obj_path], check=True)
        (directory / "w9callbacks.S").write_text(wave9_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w9callbacks.S", "-o", "w9callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w9callbacks.o")
        sections.append(f".wave9_callbacks {wave9_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave9_callbacks)) }}")
    if family == "wave8":
        w8_per_target = {
            "send_inval": set(),
            "recv_inval": set(),
            "ieee80211_send_action_register": set(),
            "ieee80211_send_action_unregister": {"send_inval", "ieee80211_send_action_register"},
            "ieee80211_send_action": {"send_inval"},
            "ieee80211_recv_action_register": set(),
            "ieee80211_recv_action_unregister": {"recv_inval", "ieee80211_recv_action_register"},
            "ieee80211_recv_action": {"recv_inval"},
        }
        selected = w8_per_target.get(name, set())
        if name in ("send_inval", "recv_inval"):
            subprocess.run([tool("objcopy"), "--globalize-symbol=" + name, directory / "retail.o"], check=True)
        if selected:
            glob_opts = ["--globalize-symbol=" + s for s in selected if s in ("send_inval", "recv_inval")]
            if glob_opts:
                subprocess.run([tool("objcopy"), *glob_opts, directory / "retail.o"], check=True)
            obj_path = directory / "retail.o"
            image = bytearray(obj_path.read_bytes())
            with obj_path.open("rb") as stream:
                elf = shared.ELFFile(stream)
                symtab = elf.get_section_by_name(".symtab")
                rm_secs = []
                for idx, sym in enumerate(symtab.iter_symbols()):
                    if sym.name in selected and sym["st_shndx"] != "SHN_UNDEF":
                        sec = elf.get_section(sym["st_shndx"])
                        entry = sym.entry.copy()
                        entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                        pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                        image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None:
                                rm_secs.extend(["--remove-section", ro_name])
                        if sec.name == ".text.wifi_nvs_set":
                            rm_secs.extend(["--remove-section", ".rodata.wifi_nvs_set"])
            obj_path.write_bytes(image)
            if rm_secs:
                subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
            if name == "wifi_station_get_config_local":
                subprocess.run([tool("objcopy"), "--globalize-symbol", name, obj_path], check=True)
        (directory / "w8callbacks.S").write_text(wave8_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w8callbacks.S", "-o", "w8callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w8callbacks.o")
        sections.append(f".wave8_callbacks {wave8_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave8_callbacks)) }}")
    if family == "wave7":
        w7_per_target = {
            "ieee80211_psq_init": set(),
            "ieee80211_gpsq_init": set(),
            "ieee80211_psq_cleanup": set(),
            "ieee80211_psq_find_max_bss": set(),
            "ieee80211_set_tim": set(),
            "ieee80211_psq_take_head": set(),
            "ieee80211_psq_take_tail": set(),
            "ieee80211_psq_drop_one_pkt": {"ieee80211_psq_take_head", "ic_ebuf_recycle_tx", "ieee80211_set_tim"},
            "ieee80211_psq_send_one_pkt": {"ieee80211_psq_take_head", "chm_is_at_home_channel", "ic_tx_pkt"},
            "ieee80211_psq_is_buff_pkt": {"ieee80211_psq_find_max_bss", "ieee80211_psq_drop_one_pkt", "ieee80211_psq_send_one_pkt"},
            "ieee80211_pwrsave": {"ieee80211_psq_is_buff_pkt", "ic_ebuf_recycle_tx", "ieee80211_set_tim"},
            "pwrsave_flushq": {"chm_is_at_home_channel", "ic_tx_pkt", "ic_ebuf_recycle_tx"},
            "ieee80211_node_pwrsave": {"pwrsave_flushq", "ieee80211_set_tim"},
            "ieee80211_pwrsave_node_cleanup": {"pwrsave_flushq"},
            "ieee80211_pwrsave_txcb": {"ieee80211_set_tim"},
            "ieee80211_is_bufferable_mmpdu": set(),
        }
        selected = w7_per_target[name]
        same_member_callees = {
            "ieee80211_psq_take_head", "ieee80211_set_tim", "ieee80211_psq_find_max_bss",
            "ieee80211_psq_drop_one_pkt", "ieee80211_psq_send_one_pkt",
            "ieee80211_psq_is_buff_pkt", "pwrsave_flushq",
        }
        strip_map = {sym: ".text." + sym for sym in selected if sym in same_member_callees}
        if strip_map:
            remove_member = runpy.run_path(str(REMOVE))["remove_member"]
            remove_member(shared.sdk_archive(), directory / "retail.o", member,
                          strip_map, "ar", tool("objcopy"))
        (directory / "w7callbacks.S").write_text(wave7_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w7callbacks.S", "-o", "w7callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w7callbacks.o")
        sections.append(f".wave7_callbacks {wave7_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave7_callbacks)) }}")
    if family == "wave6":
        w6_per_target = {
            "ccmp_encap": {"ieee80211_gettid"},
            "ccmp_decap": {"ieee80211_gettid"},
            "ieee80211_decrypt_espnow_pkt": {"get_iav_key"},
            "ieee80211_ccmp_decrypt": {"ieee80211_gettid"},
            "ieee80211_ccmp_encrypt": set(),
            "gcmp_encap": {"ieee80211_gettid"},
            "gcmp_decap": {"ieee80211_gettid"},
            "sms4_encap": {"ieee80211_gettid"},
            "sms4_decap": {"ieee80211_gettid"},
        }
        selected = w6_per_target[name]
        if name in ("gcmp_encap", "gcmp_decap", "sms4_encap", "sms4_decap"):
            subprocess.run([tool("objcopy"), "--globalize-symbol=" + name, directory / "retail.o"], check=True)
        (directory / "w6callbacks.S").write_text(wave6_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w6callbacks.S", "-o", "w6callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w6callbacks.o")
        sections.append(f".wave6_callbacks {wave6_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave6_callbacks)) }}")
    if family == "wave5":
        w5_per_target = {
            "ieee80211_getmgtframe": {"roundup2", "ic_ebuf_alloc"},
            "ieee80211_getbcnframe": {"ic_ebuf_alloc"},
            "ieee80211_proto_attach": {"ic_register_tx_cb", "ieee80211_tx_mgt_cb"},
            "ieee80211_gettid": set(),
            "ieee80211_set_shortslottime": set(),
            "ieee80211_wme_initparams": set(),
            "ieee80211_wme_updateparams": {"ic_set_ac_param"},
            "ieee80211_mlme_connect_bss": {"ieee80211_sta_new_state"},
            "ieee80211_rfid_locp_recv_open": set(),
            "ieee80211_rfid_locp_recv_close": set(),
            "ieee80211_rfid_locp_recv_reset": set(),
            "ieee80211_rfid_locp_recv": set(),
            "register_ieee80211_rfid_locp_recv_cb": set(),
            "unregister_ieee80211_rfid_locp_recv_cb": set(),
            "wep_encap": set(),
            "wep_decap": set(),
            "tkip_encap": {"ieee80211_gettid"},
            "tkip_decap": {"ieee80211_gettid"},
        }
        selected = w5_per_target[name]
        (directory / "w5callbacks.S").write_text(wave5_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "w5callbacks.S", "-o", "w5callbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "w5callbacks.o")
        sections.append(f".wave5_callbacks {wave5_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.wave5_callbacks)) }}")
    if family == "chm_cb":
        chm_per_target = {
            "chm_acquire_lock": {"chm_cancel_op"},
            "chm_cancel_op": {"chm_end_op"},
            "chm_check_channel_is_valid": set(),
            "chm_end_op": set(),
            "chm_get_chan_info": set(),
            "chm_get_channel_index": set(),
            "chm_get_snd_chan_mode": {"ieee80211_regdomain_min_chan", "ieee80211_regdomain_max_chan"},
            "chm_release_lock": set(),
            "chm_deinit": set(),
            "chm_end_op_timeout_process": {"chm_end_op"},
            "chm_end_op_timeout": {"ieee80211_timer_process"},
            "chm_set_snd_chan": {"chm_get_snd_chan_mode"},
            "chm_phy_change_channel": {"pm_wake_up", "ic_mac_deinit", "phy_change_channel", "ic_mac_init", "pm_wake_done"},
            "chm_phy_change_channel.constprop.0": {"pm_wake_up", "ic_mac_deinit", "phy_change_channel", "ic_mac_init", "pm_wake_done"},
            "chm_return_home_channel": {"chm_set_current_channel"},
            "chm_set_home_channel": {"wifi_event_post"},
            "chm_start_op": {"chm_change_channel"},
            "chm_change_channel": {"chm_set_current_channel"},
            "chm_set_current_channel": {"chm_get_chan_info", "ic_set_current_channel", "chm_phy_change_channel"},
            "chm_init": {"chm_mhz2num", "ieee80211_regdomain_min_chan", "chm_set_home_channel", "chm_set_current_channel", "chm_end_op_timeout"},
        }
        selected = chm_per_target[name]
        # Strip any same-member callees that are stubbed, and globalize/rename local targets
        local_to_ext = {
            "chm_change_channel": "chm_change_channel",
            "chm_end_op_timeout": "chm_end_op_timeout",
            "chm_phy_change_channel.constprop.0": "chm_phy_change_channel",
        }
        pre_opts = []
        for lsym, esym in local_to_ext.items():
            if name == lsym:
                pre_opts.append("--globalize-symbol=" + lsym)
            elif esym in selected or name == esym:
                if lsym != esym:
                    pre_opts.extend(["--redefine-sym", f"{lsym}={esym}"])
                pre_opts.append("--globalize-symbol=" + esym)
        if pre_opts:
            subprocess.run([tool("objcopy"), *pre_opts, directory / "retail.o"], check=True)
        strip_syms = {sym for sym in ("chm_cancel_op", "chm_end_op", "chm_set_current_channel", "chm_set_home_channel",
                                      "chm_get_chan_info", "chm_mhz2num", "chm_change_channel",
                                      "chm_end_op_timeout", "chm_get_snd_chan_mode",
                                      "chm_phy_change_channel") if sym in selected}
        if strip_syms:
            obj_path = directory / "retail.o"
            image = bytearray(obj_path.read_bytes())
            with obj_path.open("rb") as stream:
                elf = shared.ELFFile(stream)
                symtab = elf.get_section_by_name(".symtab")
                rm_secs = []
                for idx, sym in enumerate(symtab.iter_symbols()):
                    if sym.name in strip_syms and sym["st_shndx"] != "SHN_UNDEF":
                        sec = elf.get_section(sym["st_shndx"])
                        entry = sym.entry.copy()
                        entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                        pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                        image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                        rm_secs.extend(["--remove-section", sec.name])
                        if sec.name.startswith(".text."):
                            ro_name = ".rodata." + sec.name[len(".text."):]
                            if elf.get_section_by_name(ro_name) is not None:
                                rm_secs.extend(["--remove-section", ro_name])
                        if sec.name == ".text.wifi_nvs_set":
                            rm_secs.extend(["--remove-section", ".rodata.wifi_nvs_set"])
            obj_path.write_bytes(image)
            if rm_secs:
                subprocess.run([tool("objcopy"), *rm_secs, obj_path], check=True)
            if name == "wifi_station_get_config_local":
                subprocess.run([tool("objcopy"), "--globalize-symbol", name, obj_path], check=True)
        (directory / "chmcallbacks.S").write_text(chm_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "chmcallbacks.S", "-o", "chmcallbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "chmcallbacks.o")
        sections.extend([f".chm_callbacks {chm_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.chm_callbacks)) }}",
                         f"PROVIDE(g_wifi_global_lock = {shared.ARENA + 0x844:#x});"])
    if family in ("phy", "regdomain_cb"):
        per_target = {
            "ieee80211_phy_deinit": {"esp_wifi_vnd_lora_disable"},
            "ieee80211_phy_mode_show": set(),
            "ieee80211_phy_init": {
                "ieee80211_setup_ratetable", "ic_trc_update_ifx_phy_mode",
                "wDev_enable_low_rate", "wDev_disable_low_rate",
                "esp_wifi_vnd_lora_enable", "esp_wifi_vnd_lora_disable",
            },
            "ieee80211_regdomain_max_tx_power": {"phy_get_most_tpw"},
            "ieee80211_update_phy_country": {"osi_set_country"},
            "ieee80211_regdomain_update": {"chm_get_current_band", "ieee80211_update_phy_country"},
            "ieee80211_regdomain_update_in_scan": {"ieee80211_regdomain_update"},
            "ieee80211_regdomain_update_in_connect": {"ieee80211_regdomain_update"},
        }
        selected = per_target[name]
        if name in ("ieee80211_regdomain_update_in_scan", "ieee80211_regdomain_update_in_connect"):
            # Strip ieee80211_regdomain_update from retail.o so the callback stub intercepts the tail call
            remove_member = runpy.run_path(str(REMOVE))["remove_member"]
            remove_member(shared.sdk_archive(), directory / "retail.o", member,
                          {"ieee80211_regdomain_update": ".text.ieee80211_regdomain_update"}, "ar", tool("objcopy"))
        elif name == "ieee80211_regdomain_update":
            remove_member = runpy.run_path(str(REMOVE))["remove_member"]
            remove_member(shared.sdk_archive(), directory / "retail.o", member,
                          {"ieee80211_update_phy_country": ".text.ieee80211_update_phy_country"}, "ar", tool("objcopy"))
        elif name == "ieee80211_phy_init":
            remove_member = runpy.run_path(str(REMOVE))["remove_member"]
            remove_member(shared.sdk_archive(), directory / "retail.o", member,
                          {"ieee80211_setup_ratetable": ".text.ieee80211_setup_ratetable"}, "ar", tool("objcopy"))
        (directory / "mcallbacks.S").write_text(member_callbacks.stub_asm(selected))
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "mcallbacks.S", "-o", "mcallbacks.o"],
                       cwd=directory, check=True)
        support.insert(0, "mcallbacks.o")
        sections.append(f".member_callbacks {member_callbacks.CALLBACK_BASE:#x} : {{ KEEP(*(.member_callbacks)) }}")
    if family == "scan_lock":
        (directory / "callbacks.S").write_text(
            '.section .fixture_callbacks,"ax"\n' + scan_lock.STUBS + "\n")
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c", "callbacks.S", "-o", "callbacks.o"],
                       cwd=directory, check=True)
        support.append("callbacks.o")
        sections.extend([f".fixture_callbacks {scan_lock.CALLBACK_BASE:#x} : {{ KEEP(*(.fixture_callbacks)) }}",
                         f"g_wifi_global_lock = {shared.ARENA + 0x844:#x};"])
    (directory / "layout.ld").write_text("SECTIONS {\n" + "\n".join(sections) + "\n}\n")
    ld = [tool("ld"), "-melf32lriscv", "--no-relax", "--gc-sections", "--require-defined", name,
          "-e", name, "-T", "layout.ld"]
    ld += [f"--undefined={root}" for root in extra_roots]
    subprocess.run([*ld, "retail.o", *support, "-o", "retail.elf"], cwd=directory, check=True)
    nested = log_reentry.NESTED.get(name, ()) if family == "wave30" else ()
    if nested:
        error = log_reentry_layout_check(directory, name, [*ld, "retail.o", *support, "-o", "retail.elf"],
                                         nested, "retail.elf")
        if error:
            raise ValueError(error)
    if candidate is None and candidate_object is None:
        return 0, ""
    cc = None
    if candidate_object is not None:
        candidate_input.install_relocatable(candidate_object, directory / "candidate.o")
    else:
        # Keep this command identical to the historical C-only verifier. The tier-1
        # candidate_input test pins every argument and its order.
        cc = candidate_input.c_compile_command(
            tool, candidate, strict_logs=os.environ.get("C3_STRICT_LOGS") == "1")
    dependencies = []
    if family == "rate_tail":
        remove_member = runpy.run_path(str(REMOVE))["remove_member"]
        remove_member(shared.sdk_archive(), directory / "dependencies.o", member,
                      {name: ".text." + name}, "ar", tool("objcopy"))
        dependencies.append("dependencies.o")
    if (family == "country" and name != COUNTRY) or name in ("ieee80211_regdomain_get_country_info", "ieee80211_update_phy_country", "wep_encap", "tkip_encap", "ccmp_encap", "gcmp_encap", "sms4_encap"):
        if name in ("gcmp_encap", "sms4_encap"):
            # Strip the local section so candidate.o supplies the symbol while .data.{gcmp,sms4} remains available.
            (directory / "dependencies.o").write_bytes(subprocess.check_output(["ar", "p", shared.sdk_archive(), member]))
            subprocess.run([tool("objcopy"), "--globalize-symbol=" + name, directory / "dependencies.o"], check=True)
            obj_path = directory / "dependencies.o"
            image = bytearray(obj_path.read_bytes())
            with obj_path.open("rb") as stream:
                elf = shared.ELFFile(stream)
                symtab = elf.get_section_by_name(".symtab")
                for idx, sym in enumerate(symtab.iter_symbols()):
                    if sym.name == name and sym["st_shndx"] != "SHN_UNDEF":
                        sec = elf.get_section(sym["st_shndx"])
                        entry = sym.entry.copy()
                        entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                        pos = symtab["sh_offset"] + idx * symtab["sh_entsize"]
                        image[pos:pos + symtab["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
            obj_path.write_bytes(image)
            subprocess.run([tool("objcopy"), "--remove-section", ".text." + name, obj_path], check=True)
        else:
            remove_member = runpy.run_path(str(REMOVE))["remove_member"]
            remove_member(shared.sdk_archive(), directory / "dependencies.o", member,
                          {name: ".text." + name}, "ar", tool("objcopy"))
        dependencies.append("dependencies.o")
    if family == "wave47" and member == "wapi_sms4_algo.o":
        dependencies.append("w47_sms4_ro.o")
    cand_support = [*support, *candidate_only]
    if "libc.o" not in cand_support:
        cand_support.append("libc.o")
    commands = [] if cc is None else [(cc, 20)]
    commands.append(([*ld, "candidate.o", *dependencies, *cand_support, "-o", "candidate.elf"], 21))
    for command, code in commands:
        result = subprocess.run(command, cwd=directory, capture_output=True, text=True)
        if result.returncode:
            return code, result.stderr.strip()
    if nested:
        error = log_reentry_layout_check(directory, name, commands[-1][0], nested, "candidate.elf")
        if error:
            raise ValueError(error)
    # spmem's extents come from a -g build of the same source (spmem_twin), made only for a body
    # that passes a stack pointer.
    SPMEM_TWIN[str(directory)] = None if cc is None else (
        [*(arg for arg in cc[:-2] if arg != "-g"), "-g", "-o", "candidate-g.o"],
        [*ld, "candidate-g.o", *dependencies, *cand_support, "-o", "candidate-g.elf"])
    return 0, ""


SPMEM_TWIN = {}  # build directory -> (compile, link) commands of the candidate's -g twin


def spmem_twin(directory, name, machines):
    """Build the candidate's -g twin, check that its code equals the graded build's byte for
    byte, and give its DWARF extents to MACHINES' spmem trackers. None, or why it failed: the
    body then fails closed as an infrastructure failure."""
    commands = SPMEM_TWIN[str(directory)]
    if commands is None:
        return "spmem -g build: unavailable for a prebuilt object candidate"
    for command in commands:
        result = subprocess.run(command, cwd=directory, capture_output=True, text=True)
        if result.returncode:
            return "spmem -g build: " + result.stderr.strip()
    differs = spmem_extent.identical_text(directory / "candidate.elf", directory / "candidate-g.elf")
    if differs:
        return "spmem -g build: " + differs
    extents = spmem_extent.Extents(directory / "candidate-g.elf", name, shared.INITIAL_SP)
    for machine in machines:
        if machine is not None and machine.spmem is not None:
            machine.spmem.extents = extents
    return None


def spmem_needs_twin(retail_side):
    """Whether retail's last run passed a stack address at some "SP" field, so the candidate's
    run of the same case needs extents."""
    return retail_side.spmem is not None and any(site[3] is not None for site in retail_side.spmem.observed)


def log_sites(elf, return_addresses):
    """file:line of each wifi_log call, from the strict-mode -g candidate build."""
    if not return_addresses:
        return []
    out = subprocess.run([shared.tool("addr2line"), "-e", str(elf), *(hex(ra - 4) for ra in return_addresses)],
                         capture_output=True, text=True).stdout.splitlines()
    sites = []
    for line in out:  # "path/file.c:123" or "path/file.c:123 (discriminator 2)"
        location = line.split(" (", 1)[0]
        file, _, number = location.rpartition(":")
        sites.append(f"{Path(file).name}:{number}" if file else location)
    return sites


# Store/call order (callmem; verifier-audit-01 class A, mutants A1 and A2): at every recorded
# callee call (each record a family observer appends to band_calls, except the "mmio_w" store
# records) the run hashes the 16 KiB arena, and the candidate's sequence of (record, hash)
# must equal retail's on every case. Without it a store may move across a call, a lock or
# unlock included, with the same final memory and the same call trace. A compiler may not
# move a store to memory the callee can see across an opaque call, so a difference means the
# C orders them differently from retail.
CALLMEM_SKIP = ("mmio_w",)
# Opt-out only: body name -> written reason. Empty: after the
# pm_unregister_connectionless_wake_window fix the whole-ledger survey found no body whose
# arena differs from retail's at a recorded call.
CALLMEM_EXEMPT = {}


def callmem_exempt_reason(name):
    reason = CALLMEM_EXEMPT.get(name)
    if reason is not None and not (isinstance(reason, str) and reason.strip()):
        raise ValueError(f"CALLMEM_EXEMPT[{name!r}] needs a written reason")
    return reason


class CallTrace(list):
    """band_calls that also records (record name, arena sha256) on machine.callmem whenever a
    family observer appends a call record, and spmem's stack-argument runs."""

    def __init__(self, machine, items=()):
        super().__init__(items)
        self.machine = machine

    def append(self, item):
        list.append(self, item)
        machine = self.machine
        tracker = getattr(machine, "spmem", None)  # absent on a bare callmem machine
        if tracker is not None:
            tracker.capture(item)
        refs = getattr(machine, "imgref", None)
        if refs is not None:
            refs.capture(item)
        args = getattr(machine, "calleeargs", None)
        if args is not None:
            args.capture(item)
        stores = getattr(machine, "mmiow", None)
        if stores is not None and not (isinstance(item, tuple) and item and item[0] in CALLMEM_SKIP):
            stores.on_call()
        if not getattr(machine, "_callmem_on", True):
            return
        if isinstance(item, tuple) and item and item[0] in CALLMEM_SKIP:
            return
        label = item[0] if isinstance(item, tuple) and item and isinstance(item[0], str) else "observe_band"
        machine.callmem.append((label, hashlib.sha256(machine.cpu.mem_read(shared.ARENA, shared.ARENA_BYTES)).digest()))


def callmem_difference(expected, actual):
    """None if the two sequences are equal, else where they first differ (for the receipt)."""
    if expected == actual:
        return None
    n = next((i for i, (x, y) in enumerate(zip(expected, actual)) if x != y), min(len(expected), len(actual)))
    show = lambda seq: [seq[n][0], seq[n][1].hex()[:16]] if n < len(seq) else None
    return dict(position=n, retail_calls=len(expected), candidate_calls=len(actual),
                retail=show(expected), candidate=show(actual))


# Stores outside the compared memory (widemem; verifier-audit-01 class L, mutant L1): after
# every run each writable mapped region other than the arena is hashed per 4 KiB page, and
# the candidate's (page, hash) list must equal retail's on every case. The arena is left
# out because the run's result already compares it byte for byte. Of the stack mapping
# (shared.STACK, 16 KiB, refilled each case) only the part above the incoming stack
# arguments is compared, [INITIAL_SP + 4 * stack args, STACK + 0x4000): it is the caller's
# frame. Below INITIAL_SP lie the body's own frame and its callees' frames, dead after the
# return, whose layout legitimately differs; the incoming stack-argument slots belong to
# the callee under the RISC-V psABI, which may reuse them. Without this a store to the
# libbtdm_app big-BSS block (0x410000), ENV_BUF (0x425000), the 0x3fcX0000 RAM block, any
# other mapped RAM or MMIO page, or the caller's frame was never compared.
WIDEMEM_PAGE = 0x1000
WIDEMEM_STACK_LO, WIDEMEM_STACK_HI = 0x700000, 0x900000  # the stack mapping lies in here
# Opt-out only: body name -> (written reason, ((lo, hi), ...) inclusive address ranges whose
# bytes are left out of the comparison for that body). An entry may only mask bytes that
# differ for a reason other than the body's behaviour (a harness artefact) and must argue it.
WIDEMEM_EXEMPT = {
    "llm_hci_env_init": (
        "The body memcpy()s 608 bytes from llm_hci_command_handler_tab_ro into the table it "
        "allocates (the fixture allocator hands out 0x425800, 0x425900, 0x425a00, 0x425b00 in "
        "turn, on both sides, and the table pointer and return are compared). Retail's source is its own local "
        ".rodata.llm_hci_command_handler_tab_ro in retail.o (opcode/handler-address pairs of "
        "the retail image, e.g. 0x2cf90); the candidate's extern of the same name is placed by "
        "wave57 LAYOUT in the fixture block, which holds fill words. Both copy the same "
        "symbol's 608 bytes to the same place (the memcpy call and its arguments are compared "
        "by the call trace); only the source bytes differ, by construction of the two images.",
        ((0x425800, 0x425b00 + 608 - 1),)),
    "r_lld_con_tx_prog": (
        "Searched case 18 gives a TX descriptor pointer 0xfffe, so the body reads the halfword "
        "at 0xfffe + 6 = 0x10004, inside the code image, and stores it masked to 10 bits at "
        "0x42d082. Those are the instruction bytes of the body under test (retail 0x1713 -> "
        "0x313, candidate 0x1141 -> 0x141) and differ between the images by construction.",
        ((0x42d082, 0x42d083),)),
    "r_lld_con_tx_prog_new_packet_hack": (
        "Searched case 30 points a descriptor at 0xfffe as in r_lld_con_tx_prog; the body "
        "copies the code-image bytes at 0x10006, 0x10004, 0x10005 to 0x3fcb0081..0x3fcb0083 "
        "(retail 25 13 17, candidate c7 83 a7: the instructions of each image's own body).",
        ((0x3fcb0081, 0x3fcb0083),)),
    "rx_pbus_set": (
        "Retail libphy/librftest wifi.o inlines rx_pbus_set's pbus writes into a 256-word local array at "
        "sp+16 of a 1040-byte frame, indexed by the MMIO start byte (0x600060e0 bits 0..7, then bits "
        "16..23) plus 0..3. When the start byte is >= 253 (the wave52 seed words give 0xff) retail "
        "stores past the array (rx_pbus_set up to 3 words, tx_pbus_set up to 7), i.e. above its own frame, into the caller's frame "
        "at INITIAL_SP..+11 (rx) or +27 (tx). The C does not keep the dead array, so it cannot reproduce that "
        "out-of-bounds store without undefined behaviour. A real retail difference, outside the "
        "domain a caller can rely on, reported in section-widemem.md; only those bytes are masked.",
        ((0x803000, 0x80300b),)),
    "tx_pbus_set": (
        "Retail libphy/librftest wifi.o inlines tx_pbus_set's pbus writes into a 256-word local array at "
        "sp+16 of a 1040-byte frame, indexed by the MMIO start byte (0x600060e0 bits 0..7, then bits "
        "16..23) plus 0..3. When the start byte is >= 253 (the wave52 seed words give 0xff) retail "
        "stores past the array (rx_pbus_set up to 3 words, tx_pbus_set up to 7), i.e. above its own frame, into the caller's frame "
        "at INITIAL_SP..+11 (rx) or +27 (tx). The C does not keep the dead array, so it cannot reproduce that "
        "out-of-bounds store without undefined behaviour. A real retail difference, outside the "
        "domain a caller can rely on, reported in section-widemem.md; only those bytes are masked.",
        ((0x803000, 0x80301b),)),
}


def widemem_exempt_ranges(name):
    entry = WIDEMEM_EXEMPT.get(name)
    if entry is None:
        return ()
    reason, ranges = entry
    if not (isinstance(reason, str) and reason.strip()) or not ranges:
        raise ValueError(f"WIDEMEM_EXEMPT[{name!r}] needs a written reason and at least one range")
    for lo, hi in ranges:
        if not (isinstance(lo, int) and isinstance(hi, int) and lo <= hi):
            raise ValueError(f"WIDEMEM_EXEMPT[{name!r}]: bad range {lo!r}..{hi!r}")
        if hi >= shared.ARENA and lo < shared.ARENA + shared.ARENA_BYTES:
            raise ValueError(f"WIDEMEM_EXEMPT[{name!r}]: range {lo:#x}..{hi:#x} overlaps the arena, which widemem does not mask")
    return tuple(ranges)


def widemem_parts(regions, stack_args):
    """The [lo, hi) parts widemem compares, from cpu.mem_regions() (inclusive ends, perms)."""
    parts = []
    for lo, hi, perms in regions:
        if not perms & shared.uc.UC_PROT_WRITE:
            continue
        hi += 1
        if WIDEMEM_STACK_LO <= lo < WIDEMEM_STACK_HI:
            if lo <= shared.INITIAL_SP < hi:
                parts.append((shared.INITIAL_SP + 4 * stack_args, hi))
            continue
        if lo <= shared.ARENA < hi:
            parts += [(lo, shared.ARENA), (shared.ARENA + shared.ARENA_BYTES, hi)]
        else:
            parts.append((lo, hi))
    return [(a, b) for a, b in parts if a < b]


def widemem_check_window(name, ranges, parts):
    """An exemption range must lie inside memory widemem compares."""
    for lo, hi in ranges:
        if not any(a <= lo and hi < b for a, b in parts):
            raise ValueError(f"WIDEMEM_EXEMPT[{name!r}]: range {lo:#x}..{hi:#x} outside the compared memory")


def widemem_observe(read, parts, exempt=()):
    """[(page address, sha256)] over the parts, exempt bytes zeroed on both sides."""
    out = []
    for a, b in parts:
        page = a
        while page < b:
            end = min(b, (page // WIDEMEM_PAGE + 1) * WIDEMEM_PAGE)
            data = bytes(read(page, end - page))
            for lo, hi in exempt:
                x, y = max(lo, page), min(hi + 1, end)
                if x < y:
                    data = data[:x - page] + bytes(y - x) + data[y - page:]
            out.append((page, hashlib.sha256(data).digest()))
            page = end
    return out


def widemem_difference(expected, actual):
    """None if equal, else the first differing page (for the receipt)."""
    if expected == actual:
        return None
    n = next((i for i, (x, y) in enumerate(zip(expected, actual)) if x != y), min(len(expected), len(actual)))
    show = lambda seq: [hex(seq[n][0]), seq[n][1].hex()[:16]] if n < len(seq) else None
    pages = sum(1 for x, y in zip(expected, actual) if x != y) + abs(len(expected) - len(actual))
    return dict(position=n, pages_differing=pages, retail_pages=len(expected),
                candidate_pages=len(actual), retail=show(expected), candidate=show(actual))


_CALLEEARGS_TABLE = None

# Labels whose records do not follow their family's generic recording rule (a special observer
# branch), so which register a field holds is not established (r3 audit,
# scans/dropped_live_args.md): no field of theirs is read as a register.
RECORD_UNALIGNED = frozenset({"nwk_frame", "osi_slot_332", "phy_printf", "sprintf", "snprintf",
                              "ip_slot_1348", "ip_slot_432", "coex_slot_32", "mod_slot_64"})


def record_registers_of(family, body):
    """label -> the argument register each record field 1.. holds, for FAMILY's observer.

    The BT families (wave53..57) record a callee in btdm_live_args order when it is not in ARITY
    (wave53: nor PAYLOAD_ARITY), e.g. plf_slot_8 as (a1, a2); the libmesh families (wave50/51) use
    wave51_callbacks.recorded_args (mesh_live_args order, ip_slot_1668 as (a0, a2)). Every other
    record is a0, a1, ... (spmem.record_registers). Field i is NOT always a(i-1): reading it so
    looked at the wrong register for 61 labels (integrator #954)."""
    module = globals().get(f"{family}_callbacks")
    if family in ("wave50", "wave51"):
        probe = type("Body", (), {"name": body})()
        recorded = wave51_callbacks.recorded_args

        def mesh(label):
            if label in RECORD_UNALIGNED:
                return []
            return list(recorded(probe, label))
        return mesh
    if family in ("wave53", "wave54", "wave55", "wave56", "wave57") and module is not None:
        arity, payload = getattr(module, "ARITY", {}), getattr(module, "PAYLOAD_ARITY", {}) if family == "wave53" else {}
        live = getattr(module, "LIVE_ARGS", {})

        def btdm(label):
            if label in RECORD_UNALIGNED:
                return []
            if label not in arity and label not in payload and label in live:
                return list(live[label])
            return spmem.record_registers(label)
        return btdm
    return lambda label: [] if label in RECORD_UNALIGNED else spmem.record_registers(label)
_IMAGES = {}


def image_of(path):
    """calleeargs.Image of the ELF at PATH, parsed once per file version. A body grades several
    machines on the same retail and candidate images (main, mutant, ROM-real, varied-fill and
    hiword passes), and calleeargs and imgref both need it; parsing it per tracker cost ~8%."""
    st = os.stat(path)
    key = (str(Path(path).resolve()), st.st_size, st.st_mtime_ns)
    if key not in _IMAGES:
        with open(path, "rb") as stream:
            _IMAGES[key] = calleeargs.Image(shared.ELFFile(stream))
    return _IMAGES[key]


def calleeargs_table():
    global _CALLEEARGS_TABLE
    if _CALLEEARGS_TABLE is None:
        _CALLEEARGS_TABLE = json.loads((HERE / "calleeargs_live.json").read_text())
    return _CALLEEARGS_TABLE


_CALLEEARGS_DROPPED = {}


def calleeargs_dropped_table(family):
    """calleeargs.dropped_table for FAMILY (calleeargs_live.json, and calleeargs_btdm.json's slots)."""
    key = family in calleeargs.BT_FAMILIES
    if key not in _CALLEEARGS_DROPPED:
        btdm = json.loads((HERE / "calleeargs_btdm.json").read_text()) if key else {}
        _CALLEEARGS_DROPPED[key] = calleeargs.dropped_table(family, calleeargs_table(), btdm)
    return _CALLEEARGS_DROPPED[key]


_IMGREF_LIVE = {}


def imgref_live(family):
    table = imgref.LIVE_TABLES.get(family, imgref.DEFAULT_TABLE)
    if table not in _IMGREF_LIVE:
        _IMGREF_LIVE[table] = json.loads((HERE / table).read_text())
    return _IMGREF_LIVE[table]


def imgref_of(machine):
    return list(machine.imgref.observed) if getattr(machine, "imgref", None) is not None else []


def calleeargs_of(machine):
    return list(machine.calleeargs.observed) if machine.calleeargs is not None else []


def mmiow_of(machine):
    return list(machine.mmiow.stores) if machine.mmiow is not None else []


def spmem_of(machine):
    return list(machine.spmem.observed) if machine.spmem is not None else []


def altfill_case(directory, retail_alt, replacement_alt, args, memory, index, receipt, spmem_ready=lambda side: None):
    """One case of the varied-fill pass; 22 on a candidate difference, else 0."""
    record = receipt["altfill"]
    try:
        expected = retail_alt.run(args, memory, index)
    except altfill.Unchanged:
        record["unchanged"] += 1
        return 0
    except altfill.Skip as exc:
        record["skipped"].append([index, str(exc)[:200]])
        return 0
    except (ValueError, shared.uc.UcError) as exc:
        record["skipped"].append([index, f"retail: {str(exc)[:200]}"])
        return 0
    if hasattr(memory, "world_ranges"):
        from btdm_world import asserted
        if asserted(expected[2]):
            record["skipped"].append([index, "retail: world case reached a retail assertion"])
            return 0
    expected_mmio = list(retail_alt.mmio_loads)
    expected_callmem = list(retail_alt.callmem)
    expected_spmem = spmem_of(retail_alt)
    expected_mmiow = mmiow_of(retail_alt)
    expected_args = calleeargs_of(retail_alt)
    expected_refs = imgref_of(retail_alt)
    error = spmem_ready(retail_alt)
    if error:
        receipt.update(case=index, diagnostic=error, altfill_failure=True)
        return 1
    try:
        actual = replacement_alt.run(args, memory, index)
    except altfill.Unchanged:
        receipt.update(case=index, diagnostic="altfill changed retail's memory but not the candidate's",
                       altfill_failure=True)
        return 22
    except (altfill.Skip, ValueError, shared.uc.UcError) as exc:
        receipt.update(case=index, diagnostic=str(exc), altfill_failure=True)
        return 22
    if actual != expected:
        diagnostic = shared.difference(expected, actual)
        if "candidate_logs" in diagnostic:
            diagnostic["candidate_log_sites"] = log_sites(directory / "candidate.elf", replacement_alt.log_sites)
        receipt.update(case=index, diagnostic=diagnostic, altfill_failure=True)
        return 22
    mmio = mmio_load_difference(expected_mmio, replacement_alt.mmio_loads)
    if mmio is not None:
        receipt.update(case=index, diagnostic=dict(mmio_loads=mmio), altfill_failure=True)
        return 22
    callmem = callmem_difference(expected_callmem, replacement_alt.callmem)
    if callmem is not None:
        receipt.update(case=index, diagnostic=dict(callmem=callmem), altfill_failure=True)
        return 22
    stores = mmiow.difference(expected_mmiow, mmiow_of(replacement_alt))
    if stores is not None:
        receipt.update(case=index, diagnostic=dict(mmiow=stores), altfill_failure=True)
        return 22
    args_diff = calleeargs.difference(expected_args, calleeargs_of(replacement_alt))
    if args_diff is not None:
        receipt.update(case=index, diagnostic=dict(calleeargs=args_diff), altfill_failure=True)
        return 22
    refs_diff = imgref.compare(expected_refs, imgref_of(replacement_alt))
    if refs_diff is not None:
        receipt.update(case=index, diagnostic=dict(imgref=refs_diff), altfill_failure=True)
        return 22
    sp = spmem.compare(expected_spmem, spmem_of(replacement_alt))
    if sp is not None:
        receipt.update(case=index, diagnostic=dict(spmem=sp), altfill_failure=True)
        return 22
    record["cases"] += 1
    return 0


def hiword_case(directory, retail, replacement, machines, args, memory, index, receipt,
                spmem_ready=lambda side: None):
    """One case of the high-word pass; 22 on a candidate difference, else 0. retail and
    replacement are the main pass's machines, which have just run this case: their call
    counters decide whether the case is Unchanged. machines() builds the pass's two machines
    the first time a case needs them (most bodies that link a pair stub never call it)."""
    record = receipt["hiword"]
    if not any(m is not None and m.hiword is not None and m.hiword.calls for m in (retail, replacement)):
        record["unchanged"] += 1
        return 0
    retail_hi, replacement_hi = machines()
    try:
        expected = retail_hi.run(args, memory, index)
    except _hiword.Skip as exc:
        record["skipped"].append([index, str(exc)[:200]])
        return 0
    except (ValueError, shared.uc.UcError) as exc:
        record["skipped"].append([index, f"retail: {str(exc)[:200]}"])
        return 0
    if hasattr(memory, "world_ranges"):
        from btdm_world import asserted
        if asserted(expected[2]):
            record["skipped"].append([index, "retail: world case reached a retail assertion"])
            return 0
    applied = list(retail_hi.hiword.applied) if retail_hi.hiword is not None else []
    expected_mmio = list(retail_hi.mmio_loads)
    expected_callmem = list(retail_hi.callmem)
    expected_widemem = list(retail_hi.widemem)
    expected_spmem = spmem_of(retail_hi)
    expected_mmiow = mmiow_of(retail_hi)
    expected_args = calleeargs_of(retail_hi)
    expected_refs = imgref_of(retail_hi)
    error = spmem_ready(retail_hi)
    if error:
        receipt.update(case=index, diagnostic=error, hiword_failure=True)
        return 1

    def fail(diagnostic):
        if isinstance(diagnostic, dict):
            diagnostic = dict(diagnostic, hiword_retail_calls=[[c, n, hex(lo), hex(hi)] for c, n, lo, hi in applied[:8]],
                              hiword_candidate_calls=[[c, n, hex(lo), hex(hi)] for c, n, lo, hi in
                                                      (replacement_hi.hiword.applied[:8] if replacement_hi.hiword else [])])
        receipt.update(case=index, diagnostic=diagnostic, hiword_failure=True)
        return 22
    try:
        actual = replacement_hi.run(args, memory, index)
    except (_hiword.Skip, ValueError, shared.uc.UcError) as exc:
        return fail(str(exc))
    if actual != expected:
        diagnostic = shared.difference(expected, actual)
        if "candidate_logs" in diagnostic:
            diagnostic["candidate_log_sites"] = log_sites(directory / "candidate.elf", replacement_hi.log_sites)
        return fail(diagnostic)
    for key, difference in (("mmio_loads", mmio_load_difference(expected_mmio, replacement_hi.mmio_loads)),
                            ("callmem", callmem_difference(expected_callmem, replacement_hi.callmem)),
                            ("widemem", widemem_difference(expected_widemem, replacement_hi.widemem)),
                            ("mmiow", mmiow.difference(expected_mmiow, mmiow_of(replacement_hi))),
                            ("calleeargs", calleeargs.difference(expected_args, calleeargs_of(replacement_hi))),
                            ("imgref", imgref.compare(expected_refs, imgref_of(replacement_hi))),
                            ("spmem", spmem.compare(expected_spmem, spmem_of(replacement_hi)))):
        if difference is not None:
            return fail({key: difference})
    record["cases"] += 1
    record["calls"] += len(applied)
    return 0


def gret_case(directory, retail, replacement, machines, args, memory, index, receipt,
              spmem_ready=lambda side: None):
    """One case of the distinct-return pass; 22 on a candidate difference, else 0. retail and
    replacement are the main pass's machines, which have just run this case: their fallback
    counters decide whether the case is Unchanged. machines() builds the pass's two machines
    the first time a case needs them."""
    record = receipt["gret"]
    if not any(m is not None and m.gret is not None and m.gret.calls for m in (retail, replacement)):
        record["unchanged"] += 1
        return 0
    skip = gret_skip(retail.name)
    if skip is not None:
        record["skipped"].append([index, f"GRET_SKIP: {skip}"])
        return 0
    retail_g, replacement_g = machines()
    try:
        expected = retail_g.run(args, memory, index)
    except _gret.Skip as exc:
        record["skipped"].append([index, str(exc)[:200]])
        return 0
    except (ValueError, shared.uc.UcError) as exc:
        record["skipped"].append([index, f"retail: {str(exc)[:200]}"])
        return 0
    if hasattr(memory, "world_ranges"):
        from btdm_world import asserted
        if asserted(expected[2]):
            record["skipped"].append([index, "retail: world case reached a retail assertion"])
            return 0
    applied = list(retail_g.gret.applied)
    expected_mmio = list(retail_g.mmio_loads)
    expected_callmem = list(retail_g.callmem)
    expected_widemem = list(retail_g.widemem)
    expected_spmem = spmem_of(retail_g)
    expected_mmiow = mmiow_of(retail_g)
    expected_args = calleeargs_of(retail_g)
    expected_refs = imgref_of(retail_g)
    error = spmem_ready(retail_g)
    if error:
        receipt.update(case=index, diagnostic=error, gret_failure=True)
        return 1

    def fail(diagnostic):
        if isinstance(diagnostic, dict):
            diagnostic = dict(diagnostic, gret_retail_calls=[[c, n, hex(w)] for c, n, w in applied[:8]],
                              gret_candidate_calls=[[c, n, hex(w)] for c, n, w in replacement_g.gret.applied[:8]])
        receipt.update(case=index, diagnostic=diagnostic, gret_failure=True)
        return 22
    try:
        actual = replacement_g.run(args, memory, index)
    except (_gret.Skip, ValueError, shared.uc.UcError) as exc:
        return fail(str(exc))
    if actual != expected:
        diagnostic = shared.difference(expected, actual)
        if "candidate_logs" in diagnostic:
            diagnostic["candidate_log_sites"] = log_sites(directory / "candidate.elf", replacement_g.log_sites)
        return fail(diagnostic)
    for key, difference in (("mmio_loads", mmio_load_difference(expected_mmio, replacement_g.mmio_loads)),
                            ("callmem", callmem_difference(expected_callmem, replacement_g.callmem)),
                            ("widemem", widemem_difference(expected_widemem, replacement_g.widemem)),
                            ("mmiow", mmiow.difference(expected_mmiow, mmiow_of(replacement_g))),
                            ("calleeargs", calleeargs.difference(expected_args, calleeargs_of(replacement_g))),
                            ("imgref", imgref.compare(expected_refs, imgref_of(replacement_g))),
                            ("spmem", spmem.compare(expected_spmem, spmem_of(replacement_g)))):
        if difference is not None:
            return fail({key: difference})
    record["cases"] += 1
    record["calls"] += len(applied)
    return 0


def evaluate(directory, name, candidate, receipt, candidate_object=None):
    code, error = build(directory, name, candidate, candidate_object)
    if code:
        receipt["diagnostic"] = error
        return code
    shared.MUTATIONS = {name: TARGETS[name][-1]}
    retail_elf = directory / "retail.elf"
    retail = Machine(retail_elf, name, track=True, image_loads=TARGETS[name][3] in IMAGE_LOAD_FAMILIES,
                     realize=TARGETS[name][3] in IMAGE_LOAD_FAMILIES or btdm_screen_active(name)
                     or phy_ptr_fields(name) is not None)
    mutant = Machine(retail_elf, name, mutate=True)
    has_candidate = candidate is not None or candidate_object is not None
    replacement = Machine(directory / "candidate.elf", name) if has_candidate else None
    # Opt-in second pass with real mask-ROM callees (rom_real.py); it only adds comparisons.
    rom_spec = rom_real.spec(name, TARGETS[name][3])
    retail_rom = replacement_rom = None
    if rom_spec is not None:
        retail_rom = Machine(retail_elf, name, track=True, rom_real=rom_spec)
        if has_candidate:
            replacement_rom = Machine(directory / "candidate.elf", name, rom_real=rom_spec)
        receipt["rom_real"] = {"callees": list(rom_spec.callees), "binds": rom_spec.binds, "cases": 0}
    retail_alt = replacement_alt = None
    if has_candidate:
        exempt = altfill_exempt(name)
        if exempt is None:
            retail_alt = Machine(retail_elf, name, altfill=True)
            replacement_alt = Machine(directory / "candidate.elf", name, altfill=True)
            receipt["altfill"] = {"cases": 0, "unchanged": 0, "skipped": []}
        else:
            receipt["altfill"] = {"exempt": exempt}
    retail_hi = replacement_hi = None
    if has_candidate and (retail.hiword is not None or (replacement is not None and replacement.hiword is not None)):
        exempt = hiword_exempt(name)
        if exempt is None:
            retail_hi = True  # built by hiword_machines() on the first case that calls a pair stub
            receipt["hiword"] = {"stubs": sorted(set(retail.hiword.stubs.values() if retail.hiword else ())
                                                 | set(replacement.hiword.stubs.values() if replacement.hiword else ())),
                                 "real": sorted(set(retail.hiword_real) | set(replacement.hiword_real)),
                                 "cases": 0, "unchanged": 0, "calls": 0, "skipped": []}
        else:
            receipt["hiword"] = {"exempt": exempt}
    hiword_pair = []
    retail_g = None
    if has_candidate and retail.gret is not None and not gret_enabled():
        receipt["gret"] = {"off": "gret runs under C3_STRICT_LOGS=1 only (cost; section-g.md)"}
    elif has_candidate and retail.gret is not None:
        exempt = gret_exempt(name)
        if exempt is None:
            retail_g = True  # built by gret_machines() on the first case that reaches a fallback
            receipt["gret"] = {"cases": 0, "unchanged": 0, "calls": 0, "skipped": []}
        else:
            receipt["gret"] = {"exempt": exempt}
    gret_pair = []

    def gret_machines():
        if not gret_pair:
            replacement_g = Machine(directory / "candidate.elf", name, gret=True)
            if replacement_g.spmem is not None and replacement.spmem is not None:
                replacement_g.spmem.extents = replacement.spmem.extents  # twin already built, or None
            gret_pair.extend((Machine(retail_elf, name, gret=True), replacement_g))
        return gret_pair

    def hiword_machines():
        if not hiword_pair:
            replacement_hi = Machine(directory / "candidate.elf", name, hiword=True)
            if replacement_hi.spmem is not None and replacement.spmem is not None:
                replacement_hi.spmem.extents = replacement.spmem.extents  # twin already built, or None
            hiword_pair.extend((Machine(retail_elf, name, hiword=True), replacement_hi))
        return hiword_pair
    # spmem: the extents come from the candidate's -g twin, built the first time a retail run
    # passes a stack pointer (most bodies never do).
    twin = {"state": None}

    def spmem_ready(retail_side):
        if twin["state"] is not None or not has_candidate or not spmem_needs_twin(retail_side):
            return None
        error = spmem_twin(directory, name, (replacement, replacement_rom, replacement_alt, *hiword_pair[1:],
                                             *gret_pair[1:]))
        twin["state"] = error or "built"
        receipt["spmem_twin"] = twin["state"]
        return error
    receipt["retail_elf_sha256"] = hashlib.sha256(retail_elf.read_bytes()).hexdigest()
    receipt["cases"] = 0
    caught = None
    # Beyond-domain cases (domain_label.py) run and compare like any other case, but
    # their branch outcomes are rolled back afterwards and they never serve as the
    # negative control.
    domain = domain_label.Accounting()
    domain_rom = domain_label.Accounting()
    for index, (args, memory) in enumerate(cases(name, shared.ARENA, NVS, IC, case)):
        beyond = domain_label.reason_of(memory)
        # a case carrying path-sensitive conditions may become labelled on its run (label_realize.py)
        if beyond or retail.image_loads is not None or domain_label.conditions_of(memory):
            snapshot = domain.before(retail.edges)
            snapshot_rom = domain_rom.before(retail_rom.edges) if retail_rom is not None else None
        if retail.image_loads is not None:
            retail.image_loads.reset(args)
        retail.conditions_begin(memory)
        if CASE_EDGES is not None:
            # --case-edges (opt-in, diagnostic only): record this case's own retail branch outcomes
            # on a fresh map with the same branch sites, then merge them back unchanged.
            accumulated = retail.edges
            fresh = accumulated.copy()  # same mapping type (a defaultdict stays one)
            for pc in fresh:
                fresh[pc] = set()
            retail.edges = fresh
        expected = retail.run(args, memory, index)
        # Labels realized on this run (review 45 R1): screens (i)-(iii)'s conditions, then screen (iv)'s
        # code load. Only these excuse a mismatch; a static label (other families) still labels.
        cond_reasons, cond_unrealized, cond_stats = retail.conditions_end()
        if cond_unrealized:
            receipt.setdefault("unrealized_conditions", []).append({"case": index, "conditions": cond_unrealized})
        if cond_stats is not None:
            # review 47 R-B (coordinator): how often a callee with no live-argument record counts as a0..a7
            tally = receipt.setdefault("realization", {"cases": 0, "unknown_callee_calls": 0, "unknown_callees": [],
                                                       "stack_aggregates": 0, "realized_outside_body": 0})
            tally["cases"] += 1
            for k in ("unknown_callee_calls", "stack_aggregates", "realized_outside_body"):
                tally[k] += cond_stats[k]
            tally["unknown_callees"] = sorted(set(tally["unknown_callees"]) | set(cond_stats["unknown_callee_names"]))
        if getattr(memory, "domain_twin", False) and cond_reasons:
            # review 47 R-E: a twin is in domain by construction; one that realizes a condition is recorded
            receipt.setdefault("twins_realized", []).append({"case": index, "reasons": cond_reasons})
        # Review 47: a stub/global/argument realization labels the case (its outcomes do not count) only
        # when the body uses the value (R-A/R-B), and it excuses nothing: tying an excuse to the divergence
        # (R-C) is a later, separately reviewed batch (coordinator, option 1). Only screen (iv)'s code load,
        # realized by construction, excuses a mismatch (domain_label.mismatch_fails).
        realized = retail.image_loads.reason if retail.image_loads is not None else None
        beyond = domain_label.case_label(beyond, realized, cond_reasons)
        if CASE_EDGES is not None:
            own = retail.edges
            for pc, targets in own.items():
                accumulated.setdefault(pc, set()).update(targets)
            retail.edges = accumulated
            CASE_EDGES.append({"case": index, "beyond_domain": beyond or None,
                               "args": [a if isinstance(a, int) else repr(a) for a in args],
                               "edges": {hex(pc - retail.entry): sorted(hex(t - retail.entry) for t in targets)
                                         for pc, targets in sorted(own.items()) if targets}})
            stored = getattr(memory, "sc_chain_index", None)   # targets.SC_CHAIN_TAG (sc_pipeline.prune)
            if stored is not None:
                CASE_EDGES[-1]["stored"] = stored
        expected_mmio = list(retail.mmio_loads)
        receipt["mmio_loads_compared"] = receipt.get("mmio_loads_compared", 0) + len(expected_mmio)
        expected_callmem = list(retail.callmem)
        receipt["callmem_calls_compared"] = receipt.get("callmem_calls_compared", 0) + len(expected_callmem)
        expected_widemem = list(retail.widemem)
        receipt["widemem_pages_compared"] = receipt.get("widemem_pages_compared", 0) + len(expected_widemem)
        expected_spmem = spmem_of(retail)
        expected_mmiow = mmiow_of(retail)
        expected_args = calleeargs_of(retail)
        expected_refs = imgref_of(retail)
        if retail.calleeargs is not None:
            counts = receipt.setdefault("calleeargs", {})
            counts["calls"] = counts.get("calls", 0) + len(expected_args)
            for k, v in retail.calleeargs.counts.items():
                counts[k] = counts.get(k, 0) + v
        receipt["mmiow_stores_compared"] = receipt.get("mmiow_stores_compared", 0) + len(expected_mmiow)
        if hasattr(memory, "world_ranges"):
            from btdm_world import asserted
            if asserted(expected[2]):
                receipt.update(case=index, diagnostic="world case reached a retail assertion")
                return 1
        if retail_rom is not None:
            expected_rom = retail_rom.run(args, memory, index)
            expected_rom_callmem = list(retail_rom.callmem)
            expected_rom_widemem = list(retail_rom.widemem)
            expected_rom_spmem = spmem_of(retail_rom)
            expected_rom_mmiow = mmiow_of(retail_rom)
            expected_rom_args = calleeargs_of(retail_rom)
            expected_rom_refs = imgref_of(retail_rom)
            if replacement_rom is not None:
                error = spmem_ready(retail_rom)
                if error:
                    receipt.update(case=index, diagnostic=error)
                    return 1
                try:
                    actual_rom = replacement_rom.run(args, memory, index)
                except (ValueError, shared.uc.UcError) as exc:
                    receipt.update(case=index, diagnostic=str(exc), rom_real_failure=True)
                    return 22
                if actual_rom != expected_rom:
                    receipt.update(case=index, diagnostic=shared.difference(expected_rom, actual_rom),
                                   rom_real_failure=True)
                    return 22
                callmem = callmem_difference(expected_rom_callmem, replacement_rom.callmem)
                if callmem is not None:
                    receipt.update(case=index, diagnostic=dict(callmem=callmem), rom_real_failure=True)
                    return 22
                widemem = widemem_difference(expected_rom_widemem, replacement_rom.widemem)
                if widemem is not None:
                    receipt.update(case=index, diagnostic=dict(widemem=widemem), rom_real_failure=True)
                    return 22
                stores = mmiow.difference(expected_rom_mmiow, mmiow_of(replacement_rom))
                if stores is not None:
                    receipt.update(case=index, diagnostic=dict(mmiow=stores), rom_real_failure=True)
                    return 22
                args_diff = calleeargs.difference(expected_rom_args, calleeargs_of(replacement_rom))
                if args_diff is not None:
                    receipt.update(case=index, diagnostic=dict(calleeargs=args_diff), rom_real_failure=True)
                    return 22
                refs_diff = imgref.compare(expected_rom_refs, imgref_of(replacement_rom))
                if refs_diff is not None:
                    receipt.update(case=index, diagnostic=dict(imgref=refs_diff), rom_real_failure=True)
                    return 22
                sp = spmem.compare(expected_rom_spmem, spmem_of(replacement_rom))
                if sp is not None:
                    receipt.update(case=index, diagnostic=dict(spmem=sp), rom_real_failure=True)
                    return 22
            receipt["rom_real"]["cases"] += 1
        if caught is None and not beyond:
            try:
                if mutant.run(args, memory, index) != expected:
                    caught = index
            except log_reentry.LogReentryError as exc:
                # A re-entry the mutant run could not perform (ordinal not reached, no return)
                # is not a behavioural catch of the negative control (review 61 C2).
                receipt.update(case=index, diagnostic=f"negative-control run: {exc}")
                return 1
            except (ValueError, shared.uc.UcError):
                caught = index
        def compare_case():
            if replacement:
                error = spmem_ready(retail)
                if error:
                    receipt.update(case=index, diagnostic=error)
                    return 1
                try:
                    actual = replacement.run(args, memory, index)
                except (ValueError, shared.uc.UcError) as exc:
                    receipt.update(case=index, diagnostic=str(exc))
                    return 22
                if actual != expected:
                    diagnostic = shared.difference(expected, actual)
                    if "candidate_logs" in diagnostic:
                        diagnostic["candidate_log_sites"] = log_sites(directory / "candidate.elf", replacement.log_sites)
                    receipt.update(case=index, diagnostic=diagnostic)
                    return 22
                mmio = mmio_load_difference(expected_mmio, replacement.mmio_loads)
                if mmio is not None:
                    receipt.update(case=index, diagnostic=dict(mmio_loads=mmio))
                    return 22
                callmem = callmem_difference(expected_callmem, replacement.callmem)
                if callmem is not None:
                    receipt.update(case=index, diagnostic=dict(callmem=callmem))
                    return 22
                widemem = widemem_difference(expected_widemem, replacement.widemem)
                if widemem is not None:
                    receipt.update(case=index, diagnostic=dict(widemem=widemem))
                    return 22
                stores = mmiow.difference(expected_mmiow, mmiow_of(replacement))
                if stores is not None:
                    receipt.update(case=index, diagnostic=dict(mmiow=stores))
                    return 22
                args_diff = calleeargs.difference(expected_args, calleeargs_of(replacement))
                if args_diff is not None:
                    receipt.update(case=index, diagnostic=dict(calleeargs=args_diff))
                    return 22
                counts = receipt.setdefault("imgref", {})
                refs_diff = imgref.compare(expected_refs, imgref_of(replacement), counts)
                if refs_diff is not None:
                    receipt.update(case=index, diagnostic=dict(imgref=refs_diff))
                    return 22
                if retail.imgref is not None:
                    for k, v in retail.imgref.counts.items():
                        counts[k] = counts.get(k, 0) + v
                sp = spmem.compare(expected_spmem, spmem_of(replacement), receipt.setdefault("spmem_sites", {}))
                if sp is not None:
                    receipt.update(case=index, diagnostic=dict(spmem=sp))
                    return 22
            if retail_alt is not None:
                code = altfill_case(directory, retail_alt, replacement_alt, args, memory, index, receipt, spmem_ready)
                if code:
                    return code
            if retail_hi is not None:
                code = hiword_case(directory, retail, replacement, hiword_machines, args, memory, index,
                                   receipt, spmem_ready)
                if code:
                    return code
            if retail_g is not None:
                code = gret_case(directory, retail, replacement, gret_machines, args, memory, index,
                                 receipt, spmem_ready)
                if code:
                    return code
            return 0
        code = compare_case()
        # a labelled case's behaviour mismatch is reported, not failing (domain_label.mismatch_fails)
        if domain_label.mismatch_fails(code, beyond, receipt, index, realized):
            return code
        if beyond:
            retail.edges = domain.after(index, beyond, retail.edges, snapshot)
            if retail_rom is not None:
                retail_rom.edges = domain_rom.after(index, beyond, retail_rom.edges, snapshot_rom)
        receipt["cases"] += 1
    # Assert-hang guards (e.g. vap == NULL -> infinite loop in ieee80211_phy_init) have one reachable edge on valid inputs.
    assert_hangs = {
        "mesh_ps_control_set_sleep": {0x24, 0x44, 0x5a, 0x6e},  # libmesh: 4 reached only by out-of-domain cases (mesh_cases/excluded.json)
        "ieee80211_phy_init": {0x1a},  # libnet80211: (a) assert/hang exit 0x1a
        "ieee80211_setup_phy_mode": {0xa, 0x12},  # NULL node/vap assert-hang paths
        "ieee80211_setup_basic_htrates": {0x0},  # libnet80211: 0x0 assert/hang exit, reviewed infeasible (infeasible-review-52, tools/infeasible_sites.json)
        # NULL node/vap assert-hang paths; 0xbc (count == 127) is one-way: one call clears the count and
        # accepts at most 77 indices (0..76), so only a concurrent writer of the node's count could reach it.
        # 0xe reviewed infeasible (infeasible-review-52); 0x16 and 0xbc are heap-field re-reads (analysis debt,
        # evidence/c3-snowball-08/libnet80211/strength-ht/README.md).
        "ieee80211_setup_htrates": {0xe, 0x16, 0xbc},
        "ieee80211_setup_ratetable": {0x52},  # NULL VAP assert-hang: infeasible (review 53, tools/infeasible_sites.json)
        "chm_set_home_channel": {0x12},  # libnet80211: (a) assert/hang exit 0x12
        "ieee80211_recv_action": {0x0},  # libnet80211: (a) assert/hang exit 0x0
        # 0x122, 0x128: infeasible (review 53, tools/infeasible_sites.json): s1 is 3 at .L140 (only modes 2/3 reach
        #   .L134 and mode 2 branches away at 0xd8); 0x128 follows 0x122's infeasible fall-through
        "wifi_mode_set": {0x122, 0x128},  # libnet80211: 1 never executed; 1 one-way, not reached by fixture cases (no case_search.py config)
        "ieee80211_set_gtk": {0x6},  # libnet80211: (a) assert/hang exit 0x6
        "esp_wifi_wpa_ptk_init_done_internal": {0xe},  # libnet80211: (a) assert/hang exit 0xe
        # 0x27a: infeasible: s9 == s8 + 49 (mod 256), so in the 36..64 channel arm s9 > 44 always
        # 0x284, 0x290: infeasible: same s9 == s8 + 49 invariant
        "esp_wifi_op_class_supported_internal": {0x27a, 0x284, 0x290},  # libnet80211: 3 one-way, not reached by fixture cases (no case_search.py config)
        "ieee80211_crypto_encap": {0x6},  # libnet80211: (a) assert/hang exit 0x6
        "ieee80211_crypto_decap": {0x6},  # libnet80211: (a) assert/hang exit 0x6
        # 0x1e, 0x24: assert hang (wifi_log, then j .)
        # 0x188: infeasible: jump-table bound check after 36 < id <= 50, so id - 37 <= 13
        # (0x580, 0x5a0, a tag-221 IE at slot 72, are reached both ways: wave19 poke_cb rewrites the
        #  stored tag-61 element in place from a later vendor-IE callback.)
        "ieee80211_parse_beacon": {0x1e, 0x24, 0x188},  # libnet80211: (a) assert/hang exit 0x1e, 0x24; 1 one-way, not reached by fixture cases (no case_search.py config)
        "ieee80211_parse_rsn": {0x596, 0x618, 0x820},  # libnet80211: 3 one-way, not reached by fixture cases (no case_search.py config)
        # 0x4c: NULL ap vap leads only to the assert hang at 0x98 or a NULL load at 0x9a
        # 0x70, 0x9e: assert hang (wifi_log, then j .)
        "ieee80211_hostap_attach": {0x4c, 0x70, 0x9e},  # libnet80211: (a) assert/hang exit 0x70, 0x9e; 1 one-way, not reached by fixture cases (no case_search.py config)
        "hostap_handle_timer_process": {0x18},  # libnet80211: (a) assert/hang exit 0x18
        "hostap_auth_open": {0x10, 0x16},  # libnet80211: (a) assert/hang exit 0x10, 0x16
        "wifi_softap_stop": {0x120},  # libnet80211: (a) assert/hang exit 0x120
        # 0xc2: assert hang (wifi_log, then j .)
        # 0x428: infeasible: 0x2d6 removes s1 & 4, so s1 == 8 at .L853
        # 0x480: infeasible: mgmt path (s1 == fc0 & 0xc == 0) cannot have fc0 & 0x8c == 0x88
        # 0x4ac: infeasible: s7 == 0 here, so the 0x1e6 length check already required len > 23
        # 0x4d0: infeasible: protected mgmt frames are only deauth/disassoc/action (0x11a), never auth (0xb0)
        # 0x4da, 0x4e8: dead: only after 0x4d0 auth arm
        "hostap_input": {0xc2, 0x428, 0x480, 0x4ac, 0x4d0, 0x4da, 0x4e8},  # libnet80211: (a) assert/hang exit 0xc2; 2 never executed; 4 one-way, not reached by fixture cases (no case_search.py config)
        # 0x2c, 0x34, 0x686, 0x68c: assert hang (wifi_log, then j .)
        # 0xf96: infeasible: HT-cap pointer s0 is set only for IE id 45 (0xc36), never a tag-221 IE
        "hostap_recv_mgmt": {0x2c, 0x34, 0x686, 0x68c, 0xf96},  # libnet80211: (a) assert/hang exit 0x2c, 0x34, 0x686, 0x68c; 1 one-way, not reached by fixture cases (no case_search.py config)
        "scan_op_start": {0x4e},  # libnet80211: (a) assert/hang exit 0x4e
        # scan_beacon family (scan_beacon_callbacks.py):
        # 0xfc, 0x138, 0x17c: taken edge is g_ic.wpa_cb == NULL. Retail logs "wpa_parse_wpa_ie function
        # not found" and continues, but at 0x310 it loads wpa_cb->wpa_sta_rx_mgmt without a check, so
        # every such run faults (UC_ERR_READ_UNMAPPED here, a load access fault on the C3). esp_wifi_init
        # registers the table before any scan; the NULL-slot (+60) edges are reached.
        "scan_add_ssid_do": {0xfc, 0x138, 0x17c},  # libnet80211: 3 one-way, not reached by fixture cases (no case_search.py config)
        # 0x1b2, 0x1b8: taken edge is head/tail NULL after the new node was just linked: unreachable.
        # 0x1c4 (not taken) and 0x21c (taken): the evicted tail has a successor, which needs a malformed
        # queue whose tail pointer is not its last node (the queue is only edited under the Wi-Fi lock).
        "scan_add_ssid": {0x1b2, 0x1b8, 0x1c4, 0x21c},  # libnet80211: 4 one-way, not reached by fixture cases (no case_search.py config)
        # 0xb0: assert hang (chm_get_chan_info() NULL: wifi_log "%s %d", then j .)
        # 0x1c4: taken edge is sta_vif NULL with s8 set, but s8 is only set after the OWE path loaded
        # g_ic.sta_vif->(+152) at 0x3de/0x4f8, so a NULL interface faults first.
        "scan_parse_beacon": {0xb0, 0x1c4},  # libnet80211: (a) assert/hang exit 0xb0; 1 one-way, not reached by fixture cases (no case_search.py config)
        "scan_next_channel": {0x5c},  # libnet80211: (a) assert/hang exit 0x5c
        # 0x618, 0x820: infeasible (review 53, tools/infeasible_sites.json): the stack word is 5 or 13 at .L624; 0x716
        #   guarantees s2 > 1 whenever s5 != 0
        "scan_profile_check": {0x618, 0x820},  # libnet80211: 2 one-way, not reached by fixture cases (no case_search.py config)
        "ieee80211_add_htcap": {0x0},  # libnet80211: 0x0 assert/hang exit, reviewed infeasible (infeasible-review-52, tools/infeasible_sites.json)
        "ieee80211_add_htinfo": {0x0},  # libnet80211: 0x0 assert/hang exit, reviewed infeasible (infeasible-review-52, tools/infeasible_sites.json)
        "ampdu_dispatch": {0x0, 0x6},  # libnet80211: (a) assert/hang exit 0x0, 0x6
        "ampdu_dispatch_as_many_as_possible": {0xa, 0x12},  # libnet80211: (a) assert/hang exit 0xa, 0x12, reviewed infeasible (infeasible-review-56, tools/infeasible_sites.json)
        "ampdu_dispatch_all": {0xa, 0x12},  # libnet80211: (a) assert/hang exit 0xa, 0x12, reviewed infeasible (infeasible-review-56, tools/infeasible_sites.json)
        "ampdu_dispatch_upto": {0x18, 0x1c},  # libnet80211: (a) assert/hang exit 0x18, 0x1c
        "ieee80211_ampdu_reorder": {0x18, 0x1c},  # libnet80211: (a) assert/hang exit 0x18 (reviewed infeasible, infeasible-review-56), 0x1c (open caller)
        "ieee80211_sta_new_state": {0x240, 0x40e},  # libnet80211: 2 one-way, not reached by fixture cases (no case_search.py config)
        "ieee80211_getcapinfo": {0x0, 0x4},  # libnet80211: (a) assert/hang exit 0x0, 0x4
        "ieee80211_add_extcap": {0x1a},  # libnet80211: (a) assert/hang exit 0x1a
        "ieee80211_send_proberesp": {0x8, 0xe},  # libnet80211: (a) assert/hang exit 0x8, 0xe
        "ieee80211_send_mgmt": {0xc, 0x12},  # libnet80211: (a) assert/hang exit 0xc, 0x12
        "ieee80211_send_deauth_no_bss": {0x46, 0x4a},  # libnet80211: (a) assert/hang exit 0x46, 0x4a
        "ieee80211_send_nulldata": {0x10, 0x18},  # libnet80211: (a) assert/hang exit 0x10, 0x18
        "ieee80211_send_setup": {0x18, 0x46},  # libnet80211: (a) assert/hang exit 0x18, 0x46
        # 0x4c: infeasible: jump-table bound check; 0x22/0x28 leave rc in 0x3002..0x3016, so rc - 0x3002 <= 20
        "esp_wifi_mesh_tx": {0x4c},  # libnet80211: 1 one-way, not reached by fixture cases (no case_search.py config)
        # 0x12, 0x1a: assert hang (wifi_log, then j .)
        # 0x246, 0x24e: one-way; their other arms were reached only by the timer-arm store cases, now labelled
        #   beyond-domain (no retail writer in the re-read window shown; hook-audit MGMT-OUTPUT-AUDIT.md). They
        #   are not exempt: the receipt lists them under beyond_domain_sites.
        "ieee80211_mgmt_output": {0x12, 0x1a},  # libnet80211: (a) assert/hang exit 0x12, 0x1a
        # 0xde: infeasible: eb+4 was dereferenced on every path into .L884 (0x9c/0xb0, loop at 0x1bc/0x1cc), so it is
        #   non-NULL here
        "ieee80211_encap_amsdu": {0xde},  # libnet80211: 1 one-way, not reached by fixture cases (no case_search.py config)
        # 0x6a: infeasible: re-read of txdesc+16 bit 19, which every path to .L159 tested set at 0x34; only hostap MAC-
        #   list helpers run in between
        # 0x16e: infeasible: same bit 19 re-read; .L151 is reached only after 0x34 found it set
        "ieee80211_tx_mgt_cb": {0x6a, 0x16e},  # libnet80211: 2 one-way, not reached by fixture cases (no case_search.py config)
        "pm_handle_tbtt_interval": {0x24, 0x28},  # libpp: 0x24 infeasible (review 43, tools/infeasible_sites.json); 1 one-way, not covered here
        "pm_tbtt_process": {0xcc},  # libpp: 1 one-way, not reached by case_search.py search
        "pm_coex_separate_connectionless_window": {0x13a},  # libpp: 1 one-way, not reached by case_search.py search
        # 0x2a6: infeasible (proof in tools/infeasible_sites.json, author coord-d8, review pending): the
        #   tone power from g_phyFuns slot 268 (ROM rom_dc_iq_est via rom_linear_to_db) is at most 87, so the
        #   first loop leaves the attenuation in {80} or [120, 4320] and the second loop's values stay
        #   positive. 0x4a dropped once r3coex cases reached it.
        "rfrx_sat_check": {0x2a6},  # libphy: 1 one-way, argued infeasible (pending review)
        "ram2_rfpll_cap_correct": set(),
        "bias_dreg_i2c_set": {0x52, 0xa8, 0xc2, 0x1e2, 0x3b2, 0x40a, 0x40e},  # libphy: (x) 7 in another function of the same section (all at or beyond body_size; evidence/c3-snowball-08/libphy/stale-exemption-sites.txt)
        "btbb_wifi_bb_cfg2": {0xb6, 0x308, 0x420, 0x450, 0x466, 0x5fe},  # libphy: (x) 6 in another function of the same section
        "phy_close_rf": {0x4a},  # libphy: (x) 1 in another function of the same section
        "phy_i2c_enter_critical": {0xd6, 0x2a6, 0x2fe, 0x302},  # libphy: (x) 4 in another function of the same section
        "phy_i2c_exit_critical": {0xd4, 0x2a4, 0x2fc, 0x300},  # libphy: (x) 4 in another function of the same section
        "ram1_fe_i2c_reg_renew": {0xcc},  # libphy: (x) 1 in another function of the same section
        # 0xa2 (re-read of phy_param+229 after register_chipv7_phy_init_param): one-way, NOT
        #   infeasible. Review 65 (2026-12-21) rejected the single-threaded infeasibility proof:
        #   the public esp_phy_load_cal_and_init() takes no lock, so an application call racing
        #   the stack's esp_phy_enable() can set the flag inside the window
        #   (evidence/c3-snowball-08/libphy/REVIEW-65.md). Excused here only because no case
        #   reaches it yet (as the "not reached" entries above); with no reviewed proof in
        #   tools/infeasible_sites.json the body is evidence_strength "partial".
        "register_chipv7_phy": {0xa2},  # libphy: 1 one-way, not reached (proof rejected, review 65)
        # 0x23e: infeasible: attenuation > 120 never holds. It starts at 24 per gain (0x134) and
        #   only the +20 step raises it, which needs the gain index at 6 first: from index 2 four
        #   increments leave no +20 step, from index 3 the fourth attempt is the only one, so
        #   attenuation <= 44 (phy_hook_cases/set_rx_gain_cal_iq.py, fixtures/phy-power-01; reviewed
        #   proof: evidence/c3-snowball-08/libphy/PROOF-set_rx_gain_cal_iq-0x23e.md, review 65).
        "set_rx_gain_cal_iq": {0x23e},  # libphy: 1 one-way, infeasible (attenuation <= 44)
        "rom1_chip_i2c_readReg": {0xd2, 0x2a2, 0x2fa, 0x2fe},  # libphy: (x) 4 in another function of the same section
        "rom1_chip_i2c_writeReg": {0x22c, 0x284, 0x288},  # libphy: (x) 3 in another function of the same section
        "rom1_disable_wifi_agc": {0x122},  # libphy: (x) 1 in another function of the same section
        "rom1_enable_wifi_agc": {0xf6},  # libphy: (x) 1 in another function of the same section
        "rom1_get_i2c_hostid": {0x62, 0x7c, 0x19c, 0x36c, 0x3c4, 0x3c8},  # libphy: (x) 6 in another function of the same section
        "rom1_phy_i2c_init1": {0x206, 0x20a},  # libphy: (x) 2 in another function of the same section
        "rom1_tx_paon_set": {0x10a, 0x35c, 0x474, 0x4a4, 0x4ba, 0x652},  # libphy: (x) 6 in another function of the same section
        "rom_agc_reg_init": {0x16e, 0x286, 0x2b6, 0x2cc, 0x464},  # libphy: (x) 5 in another function of the same section (all at or beyond body_size; evidence/c3-snowball-08/libphy/stale-exemption-sites.txt)
        "rom_bb_reg_init": {0xce, 0x1e6, 0x216, 0x22c, 0x3c4},  # libphy: (x) 5 in another function of the same section
        "rom_bt_filter_reg": {0x4c, 0x7c, 0x92, 0x22a},  # libphy: (x) 4 in another function of the same section
        "rom_bt_tx_dig_gain": {0xd6, 0x106, 0x11c, 0x2b4},  # libphy: (x) 4 in another function of the same section
        "rom_open_i2c_xpd": {0x1e, 0x136, 0x166, 0x17c, 0x314},  # libphy: (x) 5 in another function of the same section
        "rom_phy_ant_init": {0x166},  # libphy: (x) 1 in another function of the same section
        "rom_phy_bbpll_cal": {0x38, 0x4e, 0x1e6},  # libphy: (x) 3 in another function of the same section
        "rom_phy_freq_mem_backup": {0x1ce},  # libphy: (x) 1 in another function of the same section
        "rom_phy_reg_init": {0x1e4},  # libphy: (x) 1 in another function of the same section
        "rom_set_tx_dig_gain": {0x11e, 0x14e, 0x164, 0x2fc},  # libphy: (x) 4 in another function of the same section
        "rom_set_txcap_reg": {0x164, 0x334, 0x38c, 0x390},  # libphy: (x) 4 in another function of the same section
        "rom_wifi_agc_sat_gain": {0x58, 0x88, 0x9e, 0x236},  # libphy: (x) 4 in another function of the same section
        "rom_write_txrate_power_offset": {0xac, 0x1c4, 0x1f4, 0x20a, 0x3a2},  # libphy: (x) 5 in another function of the same section
        "rx_11b_opt": {0x25c, 0x374, 0x3a4, 0x3ba, 0x552},  # libphy: (x) 5 in another function of the same section
        "rx_agc_reg_opt": {0xa4, 0x2f6, 0x40e, 0x43e, 0x454, 0x5ec},  # libphy: (x) 6 in another function of the same section (all at or beyond body_size; evidence/c3-snowball-08/libphy/stale-exemption-sites.txt)
        "set_rx_sense": {0x1cc, 0x206},  # libphy: 2 one-way, reviewed infeasible (infeasible-review-04, tools/infeasible_sites.json; evidence/c3-snowball-05)
        "ieee80211_beacon_alloc": {0x22, 0x2a, 0x1c4},  # libnet80211: (a) assert/hang exit 0x22, 0x2a, 0x1c4
        "ht_recv_action_ba_delba": {0xa},  # libnet80211: (a) assert/hang exit 0xa
        "ampdu_alloc_rx_ba_index": {0x0},  # libnet80211: (a) assert/hang exit 0x0
        "ieee80211_ht_deattach": {0x4},  # libnet80211: 0x4 assert/hang exit, reviewed infeasible (infeasible-review-52, tools/infeasible_sites.json)
        "ieee80211_ampdu_start_age_timer": {0x18},  # libnet80211: (a) assert/hang exit 0x18
        "ieee80211_recv_bar": {0x0, 0x2},  # libnet80211: (a) assert/hang exit 0x0, 0x2
        "ieee80211_ht_node_init": {0x8},  # libnet80211: 0x8 assert/hang exit, reviewed infeasible (infeasible-review-52, tools/infeasible_sites.json)
        "ieee80211_add_htinfo_vendor": {0x0},  # libnet80211: 0x0 assert/hang exit, reviewed infeasible (infeasible-review-52, tools/infeasible_sites.json)
        "ht_send_action_ba_delba": {0xc},  # libnet80211: 0xc assert/hang exit, reviewed infeasible (infeasible-review-52, tools/infeasible_sites.json)
        "ieee80211_add_htcap_body": {0xa, 0x10},  # libnet80211: (a) assert/hang exit 0xa (reviewed infeasible, infeasible-review-52), 0x10 (heap-field re-read: analysis debt)
        # 0x4c: assert hang (wifi_log, then j .)
        # 0x172: infeasible: vap+324 is set to 0x84080000 or 0x04080000 at 0x8c (bit 19 set) and later only ORed or
        #   masked with 0xf6ffffff
        "ieee80211_ht_attach": {0x4c, 0x172},  # libnet80211: (a) assert/hang exit 0x4c (reviewed infeasible, infeasible-review-52); 0x172 one-way (heap-field re-read: analysis debt)
        "ampdu_rx_start": {0x24},  # libnet80211: 1 one-way, not reached by fixture cases (no case_search.py config)
        "ht_recv_action_ba_addba_request": {0x22},  # libnet80211: (a) assert/hang exit 0x22
        "ieee80211_ampdu_request": {0x16},  # libnet80211: (a) assert/hang exit 0x16, reviewed infeasible (infeasible-review-56, tools/infeasible_sites.json)
        "ieee80211_parse_htcap": {0xc, 0xe},  # libnet80211: (a) assert/hang exit 0xc, 0xe
        "ieee80211_update_channel": {0xf4},  # libnet80211: (a) assert/hang exit 0xf4
        # 0x14c: infeasible: re-read of g_ic+440, checked non-NULL at 0x11c; only the supplicant rx hook (440->[0]) runs
        #   in between
        # 0x1e2: infeasible: .L51 is reached only when byte 509 is not in {4,10,13} (0x108/0x116); 0x1c8 recomputes the
        #   same test on the same byte after a wifi_log
        # 0x1e8: dead: only reached through the impossible 0x1e2 fallthrough
        "sta_rx_eapol": {0x14c, 0x1e2, 0x1e8},  # libnet80211: 1 never executed; 2 one-way, not reached by fixture cases (no case_search.py config)
        # 0x5c: assert hang (wifi_log, then j .)
        # 0x49c: infeasible: .L930 is reached only with fc0 & 4 clear (0x2b0), so s9 (fc0 & 0xc) is 8 at .L936
        "sta_input": {0x5c, 0x49c},  # libnet80211: (a) assert/hang exit 0x5c; 1 one-way, not reached by fixture cases (no case_search.py config)
        "sta_recv_assoc": {0x22, 0x2a},  # libnet80211: (a) assert/hang exit 0x22, 0x2a
        "ieee80211_ht_updateparams": {0x1a, 0x22},  # libnet80211: (a) assert/hang exit 0x1a, 0x22
        "ieee80211_add_htinfo_body": {0xa, 0x12},  # libnet80211: (a) assert/hang exit 0xa (reviewed infeasible, infeasible-review-52), 0x12 (heap-field re-read: analysis debt)
        "ht_send_action_ba_addba": {0xc},  # libnet80211: 0xc assert/hang exit, reviewed infeasible (infeasible-review-52, tools/infeasible_sites.json)
        "ieee80211_assoc_req_construct": {0x24, 0x2c, 0x4fe},  # libnet80211: (a) assert/hang exit 0x24, 0x2c, 0x4fe
        "ieee80211_assoc_resp_construct": {0x12, 0x18, 0x35a},  # libnet80211: (a) assert/hang exit 0x12, 0x18, 0x35a
        # 0x118: infeasible: re-read of vap+312, which 0x40 found zero on the only paths into .L684; only
        #   sta_is_wpa3_enabled runs in between
        "ieee80211_auth_construct": {0x118},  # libnet80211: 1 one-way, not reached by fixture cases (no case_search.py config)
        "ieee80211_alloc_proberesp": {0x24, 0x2c, 0x316},  # libnet80211: (a) assert/hang exit 0x24, 0x2c, 0x316
        "ieee80211_encap_esfbuf": {0x36, 0x3e},  # libnet80211: (a) assert/hang exit 0x36, 0x3e
        "cnx_node_search": {0x1c},  # libnet80211: (a) assert/hang exit 0x1c
        "cnx_node_is_existing": {0xa},  # libnet80211: (a) assert/hang exit 0xa
        # 0x106: infeasible: loop index s4 < count (0x7e), and 0x106 compares s4 with count - 1, so s4 <= count - 1
        #   always
        "cnx_remove_rc": {0x106},  # libnet80211: 1 one-way, not reached by fixture cases (no case_search.py config)
        # 0x86, 0xa6, 0xc6, 0xf4, 0x10a, 0x12c, 0x142, 0x154: infeasible: 0x18 returns unless the vap is g_ic+16, so
        #   this re-test of vap == g_ic+16 always holds
        # 0xd0: dead: only after the impossible 0xc6 fallthrough
        "ieee80211_max_bandwidth_negotiation_process": {0x86, 0xa6, 0xc6, 0xd0, 0xf4, 0x10a, 0x12c, 0x142, 0x154},  # libnet80211: 1 never executed; 8 one-way, not reached by fixture cases (no case_search.py config)
        "cnx_connect_to_bss": {0x13e, 0x142},  # libnet80211: (a) assert/hang exit 0x13e, 0x142
        # 0xe, 0x16: assert hang (wifi_log, then j .)
        # 0x1f8: infeasible: 0x66 already sent vap->bss == node to .L1055; 0x1f0 re-reads vap+236 after callees that do
        #   not write it
        "cnx_node_leave": {0xe, 0x16, 0x1f8},  # libnet80211: (a) assert/hang exit 0xe, 0x16; 1 one-way, not reached by fixture cases (no case_search.py config)
        "cnx_node_join": {0x1c, 0x24},  # libnet80211: (a) assert/hang exit 0x1c, 0x24
        # 0x196: both ways in domain: the wpa_cb_16 hook's vap+320 = 0 is a retail write in that window (WPS
        #   pending: wps_sm_notify_deauth -> wps_handle_failure -> esp_wifi_disconnect, run inline on the Wi-Fi
        #   task -> _do_wifi_disconnect +0x70; hook-audit VALUE-AUDIT.md).
        # 0x320: one-way; its other arm needs vap+320 = 2 from that hook, labelled beyond-domain (no retail writer
        #   of 2 in the window shown). Not exempt: listed under beyond_domain_sites.
        # 0x290: open: NULL g_ic+436 means retail loads 16(NULL) at 0x11e once the candidate loop ends (.L533,
        #   .L548, .L544); a probe case faulted UC_ERR_READ_UNMAPPED. Needs the wpa_funcs table lifetime
        #   (evidence/c3-snowball-08/libnet80211/strength-cnx/census.json).
        # 0x398: open: s2 != 0 needs the first wifi_sta_get_prof_password() string empty, but .L569 needs the
        #   second call on the same profile to be non-empty (needs a writer/context census; census.json)
        "cnx_do_handoff": {0x290, 0x398},  # libnet80211: 2 one-way, not reached by fixture cases (no case_search.py config)
        # 0x82: infeasible (review 53, tools/infeasible_sites.json): sta_get_owe_data() returns &s_wifi_nvs + 1052
        #   (evidence/c3-snowball-08/libnet80211/strength-cnx/PROOF-cnx_auth_done.md)
        "cnx_auth_done": {0x82},  # libnet80211: 1 one-way, not reached by fixture cases (no case_search.py config)
        "cnx_sta_associated": {0x17c},  # libnet80211: 1 one-way, not reached by fixture cases (no case_search.py config)
        # 0x354: infeasible (review 55, tools/infeasible_sites.json): re-read of the request block's channel byte; only chm_check_channel_is_valid runs
        #   in between (evidence/c3-snowball-08/libnet80211/strength-cnx/PROOF-cnx_sta_scan_cmd.md)
        "cnx_sta_scan_cmd": {0x354},  # libnet80211: 1 one-way, not reached by fixture cases (no case_search.py config)
        # 0x54: fault path: NULL sta vap (g_ic+16) reaches .L706, which loads 320(NULL) at 0xa4 unconditionally
        "cnx_update_bss_more": {0x54},  # libnet80211: 1 one-way, not reached by fixture cases (no case_search.py config)
        "wifi_assert": {0x0},  # libnet80211: 1 one-way, not reached by fixture cases (no case_search.py config)
        "esp_wifi_scan_sort_ap_records": {0x164, 0x178},  # libnet80211: 2 one-way, not reached by fixture cases (no case_search.py config)
        "wifi_rf_phy_disable": {0x18},  # libnet80211: (a) assert/hang exit 0x18
        "wifi_rf_phy_enable": {0x1c},  # libnet80211: (a) assert/hang exit 0x1c
        # 0xa0: infeasible: .L1110 needs s0 != 1, and the only such path into .L1109 (0x52-0x5c) requires s0 == 0
        "wifi_set_protocol_process": {0xa0},  # libnet80211: 1 one-way, not reached by fixture cases (no case_search.py config)
        # 0xc: fault path: a NULL request is logged and then dereferenced (lbu 1(NULL)) at 0x28
        "ieee80211_ioctl_process": {0xc},  # libnet80211: 1 one-way, not reached by fixture cases (no case_search.py config)
        "wifi_hw_stop": {0x1a, 0x50},  # libnet80211: (a) assert/hang exit 0x1a, 0x50
        "wifi_hw_start": {0x1e, 0x54},  # libnet80211: (a) assert/hang exit 0x1e, 0x54
        # 0xee: infeasible: the count grows by at most one per aid, and the loop runs only while aid <= max (0x70), so
        #   count <= max at 0xee
        "wifi_get_sta_list_process": {0xee},  # libnet80211: 1 one-way, not reached by fixture cases (no case_search.py config)
        # 0x94: infeasible: .L1253 is reached only when mode - 2 > 1 (0x74), so mode != 3
        "wifi_set_channel_process": {0x94},  # libnet80211: 1 one-way, not reached by fixture cases (no case_search.py config)
        # 0x8a: infeasible: with byte 8 zero, s2 = req + 20 for a request already dereferenced at 0x1e, so s2 != 0
        "wifi_scan_start_process": {0x8a},  # libnet80211: 1 one-way, not reached by fixture cases (no case_search.py config)
        # 0x1c, 0x48: assert hang (wifi_log, then j .)
        # 0x128: infeasible: .L1695 is reached only after 0x106 or 0x2ca found byte 38 zero; only wifi_log runs before
        #   the re-read
        # 0x1a0: infeasible: .L1687 is reached only on the ifx == 1 path (0x96), and ifx is re-read unchanged
        # 0x272: infeasible: s3 != 0 only through 0x250, which needs ifx == 1 (0x228)
        # 0x288: infeasible: s3 != 0 only when the subtype is 176 or 192 (0x236/0x23e)
        # 0x2ca: infeasible: .L1694 is reached only after 0x106 found byte 38 non-zero; only hostap_query_mac_in_list
        #   runs in between
        "wifi_send_mgmt_frame": {0x1c, 0x48, 0x128, 0x1a0, 0x272, 0x288, 0x2ca},  # libnet80211: (a) assert/hang exit 0x1c, 0x48; 5 one-way, not reached by fixture cases (no case_search.py config)
        "wifi_station_set_config_local_2": {0x34},  # libnet80211: 1 one-way, not reached by fixture cases (no case_search.py config)
        # 0x586, 0x598: two-way through the re-entrant app log hook cases (log_reentry.py): equal at entry
        #   on the only path into .L415, but the INFO wifi_log at 0x26a lets a nested esp_wifi_set_config
        #   change nvs+876/+914 first (evidence/c3-snowball-08/libnet80211/log-reentry/README.md)
        # 0x79e: infeasible: 0x278 already rejected authmode > 9, and cfg+100 is rewritten only to 3 (0x24a)
        "wifi_softap_set_config": {0x79e},  # libnet80211: 1 one-way, not reached by fixture cases (no case_search.py config)
        "hal_crypto_set_key_entry": {0x3a},  # libpp: 0x3a unreached under the 0x24 entry (review 60, tools/infeasible_sites.json)
        # 0xf6: infeasible: re-read of .LANCHOR7+97, which 0x3c found non-zero on the only path to .L810
        # 0xfc: infeasible: re-read of g_ic+116, which 0x4c found zero on the same path
        # 0x104: infeasible: re-read of the SSID length nvs+4, which 0xe4 already found to be neither 0 nor -1
        # 0x124: infeasible: s5 (SSID length) lies in 1..32 after 0x104/0x10c and is not changed in the loop
        # 0x26e: two-way through the re-entrant app log hook cases (log_reentry.py, STA set_config):
        #   the hook's nested esp_wifi_set_config stores length 0 before the 0x264 re-read
        # 0x274: open (proof candidate): the 0x264 re-read is > 32; the nested store clamps to 32
        "wifi_connect_process": {0xf6, 0xfc, 0x104, 0x124, 0x274},  # libnet80211: 5 one-way, not reached by fixture cases (no case_search.py config)
        "rcReachRetryLimit": {0xa, 0x44},  # libpp: 2 one-way, not covered here
        "lmacSetTxFrame": {0x130},  # libpp: 1 one-way, not reached by case_search.py search
        "wDev_IndicateAmpdu": {0x6c},  # libpp: 1 one-way, not reached by case_search.py search
        "ppEnqueueTxDone": {0x0},  # libpp: (a) assert/hang exit 0x0
        "ppRecycleRxPkt": {0x32},  # libpp: (a) assert/hang exit 0x32
        "ppAssembleAMPDU": {0x30},  # libpp: (a) assert/hang exit 0x30
        "ppProcessLifeTime": {0x78, 0x8e},  # libpp: (a) assert/hang exit 0x78, 0x8e
        "ppCalTxAMPDULength": {0x210},  # libpp: (a) assert/hang exit 0x210
        "ppTxPkt": {0x8c},  # libpp: (a) assert/hang exit 0x8c
        "ppProcTxSecFrame": {0xac},  # libpp: (a) assert/hang exit 0xac
        "ppResortTxAMPDU": {0x76},  # libpp: (a) assert/hang exit 0x76
        "ppAddTimCount": {0x120, 0x142, 0x164},  # libpp: 3 one-way, not reached by case_search.py search
        "ppRxFragmentProc": {0x404},  # libpp: 1 one-way, not covered here
        # libsmartconfig: 0x484, 0x4a2, 0x4bc, 0xf3a, 0xf56 (and 0x474's non-zero arm, reached only by labelled
        # cases) proven infeasible, review 37 (PROOF-g_change_ap.md). 0xc0e proven infeasible, review 37
        # (PROOF-sc_get_ssid_passwd-crypto-slot.md). 0x1ac, 0x922, 0x92c, 0x966, 0xa52, 0xb3e, 0xc2e, 0xcdc:
        # two-way from the band-1/2 received-header cases (targets.w49_received_header_cases; C3 snowball 07).
        "sc_get_ssid_passwd": {0xf6, 0xfc, 0x224, 0x22a, 0x2b0, 0x2b6, 0x3a4, 0x3aa, 0x3f4, 0x3fa, 0x484, 0x4a2, 0x4bc, 0x530, 0x536, 0x68a, 0x692, 0x7e8, 0x7f0, 0x874, 0x87c, 0x974, 0x97a, 0xa5a, 0xa62, 0xb4a, 0xb50, 0xba6, 0xbac, 0xc0e, 0xc3a, 0xc40, 0xce8, 0xcf0, 0xd2a, 0xd32, 0xe94, 0xe9c, 0xf3a, 0xf56, 0xf64, 0xf6a},  # libsmartconfig: 5 never executed; 37 one-way, not reached by fixture cases (no case_search.py config)
        # libsmartconfig: 0x3da, 0x3f8, 0x404, 0x40c proven infeasible, review 29 (the band-mode word is
        # in {0, 1}, never 3; PROOF-band-mode.md). 0x3ae never falls through, review 30
        # (PROOF-band-mode-2.md). Any other one-way site is not covered here.
        "sc_recv_completed": {0x92, 0xd4, 0xda, 0x158, 0x15e, 0x1b4, 0x1bc, 0x2e8, 0x2ee, 0x350, 0x356, 0x3da, 0x3f8, 0x404, 0x40c, 0x472, 0x488, 0x490, 0x4d4, 0x4da, 0x5a8, 0x5ae, 0x662, 0x668, 0x704, 0x70c, 0x764, 0x76a, 0x810, 0x816, 0x8e8, 0x8ee, 0x956, 0x95c, 0x9b8, 0x9ce, 0x9d6, 0xa76, 0xa7c, 0xb6e, 0xb74, 0xbee, 0xbf4},  # libsmartconfig: 43 one-way, all approved (infeasible_sites.json; 0x92, 0x472, 0x9b8 in review 39)
        # libsmartconfig: 0x69a, review 33 (conditional on the NULL-g_config_data path staying outside
        # the proof basis): the re-entrant log-hook fixture grades that path as FAULT_TARGETS fault
        # outcomes (wave49_callbacks.LOG_HOOK_TARGETS; evidence/c3-snowball-07/smartconfig/log-hook/).
        # 0x2b8 (data index > 8) and 0x464 (position - 1 > 310): no case reaches their taken arms since the
        # frame-kind callees run as the retail bodies (wave49_callbacks.KEEP_REAL, audit A-1222-full): a data
        # frame's index is 1..8 and the position is 1..263. Unproven until
        # evidence/c3-snowball-08/audit-a1222-full/libsmartconfig/PROOF-sc_recv_callback_broadcast-pure-callees.md
        # is reviewed; the strength audit keeps the body partial meanwhile.
        "sc_recv_callback_broadcast": {0xc0, 0xc6, 0x16c, 0x172, 0x2b8, 0x410, 0x416, 0x464, 0x5fa, 0x600, 0x69a},  # libsmartconfig: 9 one-way, not reached by fixture cases (no case_search.py config)
        # TOUCH_Find_sync_ht20_end.constprop.0: the 14 remaining edges are the seven
        # g_osi_funcs_p == NULL tests (0x56, 0xb6, 0x242, 0x288, 0x2fa, 0x340, 0x3a0) and
        # the seven log-slot (+332) == NULL tests after them (0x5c, 0xbc, 0x248, 0x28e,
        # 0x300, 0x346, 0x3a6). esp_wifi_init installs the OSI table with a non-NULL
        # log slot before smartconfig can start, and this body dereferences the table
        # unconditionally for its timer calls (0x16a), so NULL is outside the domain.
        "TOUCH_Find_sync_ht20_end.constprop.0": {0x56, 0x5c, 0xb6, 0xbc, 0x242, 0x248, 0x288, 0x28e, 0x2fa, 0x300, 0x340, 0x346, 0x3a0, 0x3a6},  # libsmartconfig: 14 one-way, not reached by fixture cases (no case_search.py config)
        # sc_try_to_sync_pos: all four sites proven infeasible. 0x10c and 0x14c by review 33
        # (PROOF-sc_try_to_sync_pos-bounds.md); 0x120 and 0x1be by review 35
        # (PROOF-sc_try_to_sync_pos-paths.md). The notes below are from the initial import:
        # 0x10c: taken needs best_count (ra) > 8, but a candidate counts at most its 8 pending records.
        # 0x120: .L87 is reached only through .L81 from .L93, which runs for hint != -1 only via
        #        0x202 with s4 (relaxed) == 0 (relaxed with a hint goes to .L101), so s4 == 0 here.
        # 0x14c: i == pos + 9 needs end = pos + span >= pos + 9, but span (s3) <= 8, so 0x148 exits first.
        # 0x1be: .L86 runs only after best_count != 0 (.L93 caps path), so best_pos (s0) != -1.
        "sc_try_to_sync_pos": {0x10c, 0x120, 0x14c, 0x1be},  # libsmartconfig: 4 one-way, not reached by fixture cases (no case_search.py config)
        "KISS_Deal_with_ht20": {0xf4, 0xfa, 0x15c, 0x162, 0x1d8, 0x1de, 0x37a, 0x380, 0x3c4, 0x3ca, 0x5a8, 0x5ae, 0x68e, 0x694, 0x6d2, 0x6d8, 0x71e, 0x724, 0x758, 0x75e, 0x79a, 0x7c4, 0x7ca},  # libsmartconfig: 23 one-way: 22 log guards and 0x79a (review 38), all in infeasible_sites.json
        "sc_add_bss": {0x2c},  # libsmartconfig: 1 one-way, not reached by fixture cases (no case_search.py config)
        "KISS_Find_channel_direct": {0x152, 0x158, 0x234, 0x23c, 0x318, 0x31e, 0x34a, 0x350, 0x39a, 0x3a0, 0x3f4, 0x3fa, 0x400, 0x406, 0x474, 0x4a4, 0x4ae},  # libsmartconfig: 17 one-way, not reached by fixture cases (no case_search.py config)
        "KISS_Find_channel_trans": {0x156},  # libsmartconfig: proven infeasible, review 28 (guide count is 1 after its increment)
        # sc_cmp_bssid_crc (sc_ieee80211.o): 0x102/0x108 are `beqz` on the g_osi_funcs_p load
        #   (0xfe, R_RISCV_LO12_I g_osi_funcs_p) and on its log slot (`lw s1,332(a5)` at 0x104);
        #   esp_wifi_init installs both before smartconfig starts. The rest are the g_change_ap
        #   band logic, which is dead on C3: retail chm_get_band_from_chan (libnet80211.a wl_chm.o)
        #   is `li a0,1; ret`. So 0x16c (`bne a0,s5`, s5 = 2) is always taken and the band-2
        #   count s3 stays 0, and 0x198 (`bne s3,a0` after band(config) == 1) is always taken.
        #   The band-2 loop (0x1a4, 0x1b4, 0x1d0) is never entered. 0x1ec (`bne a0,a5`, a5 = 2)
        #   is always taken in-domain, so 0x1f2 and the band-1 loop (0x1fe, 0x20e, 0x222) are
        #   never reached in-domain.
        # libsmartconfig: 0x16c, 0x194, 0x198, 0x1ec and 0x1a4..0x222 proven infeasible, review 29
        # (chm_get_band_from_chan is `li a0,1; ret`; PROOF-band-mode.md). 0x102, 0x108: class A/B log
        # guards, review 26 (reviewer/omitted-by-proof.txt).
        "sc_cmp_bssid_crc": {0x102, 0x108, 0x16c, 0x194, 0x198, 0x1a4, 0x1b4, 0x1d0, 0x1ec, 0x1f2, 0x1fe, 0x20e, 0x222},  # libsmartconfig: 11 never executed; 2 one-way, not reached by fixture cases (no case_search.py config)
        # libsmartconfig: 0x244 and 0x2ae proven infeasible, review 36 (PROOF-sc_wifi_scan_done-list.md;
        # in domain: the esp_timer OBSS-scan path needs the private HT2040-coex ioctl).
        "sc_wifi_scan_done": {0x5e, 0x64, 0x1cc, 0x1d2, 0x244, 0x26e, 0x274, 0x2ae, 0x2dc, 0x2e4, 0x462, 0x468},  # libsmartconfig: 12 one-way, not reached by fixture cases (no case_search.py config)
        # KISS_Find_channel_end (sc_airkiss.o): the 14 remaining edges are the seven log guards'
        #   `lw aX,0(g_osi_funcs_p)` / `beqz` (0x54, 0x10c, 0x15e, 0x190, 0x1ea, 0x2e2, 0x318) and
        #   `lw sN,332(aX)` / `beqz` (0x5a, 0x114, 0x164, 0x196, 0x1f0, 0x2e8, 0x31e). esp_wifi_init installs
        #   g_osi_funcs_p (WIFI_INIT_CONFIG_DEFAULT) with the non-NULL esp_log_write_wrapper log slot before
        #   esp_smartconfig_start can run; the same body dereferences the table unconditionally at
        #   0x252/0x25e (`lw a5,0(s0)` R_RISCV_LO12_I g_osi_funcs_p, `lw a5,228(a5)`, `jalr a5`).
        "KISS_Find_channel_end": {0x54, 0x5a, 0x10c, 0x114, 0x15e, 0x164, 0x190, 0x196, 0x1ea, 0x1f0, 0x2e2, 0x2e8, 0x318, 0x31e},  # libsmartconfig: 14 one-way, not reached by fixture cases (no case_search.py config)
        # TOUCH_Find_sync_ht20 (sc_esptouch.o): 22 OSI-table NULL tests: the g_osi_funcs_p == NULL
        #   test (0x1d0, 0x310, 0x396, 0x66a, 0x6a8, 0x742, 0x798, 0x800, 0x85c, 0x8ac, 0x90c; each a
        #   `beqz` on the word loaded via R_RISCV_LO12_I g_osi_funcs_p) and the log-slot test after
        #   each (`lw rN,332(table)` then `beqz rN` at 0x1d6, 0x316, 0x39c, 0x670, 0x6ae, 0x748, 0x79e,
        #   0x806, 0x862, 0x8b2, 0x912). esp_wifi_init installs the table with a non-NULL log slot
        #   before smartconfig starts, and the body calls through it unconditionally (0x228 calloc,
        #   0x590.. timers). The other one-way sites are not covered here.
        "TOUCH_Find_sync_ht20": {0x1a2, 0x1d0, 0x1d6, 0x218, 0x310, 0x316, 0x396, 0x39c, 0x57c, 0x66a, 0x670, 0x6a8, 0x6ae, 0x742, 0x748, 0x798, 0x79e, 0x800, 0x806, 0x85c, 0x862, 0x8ac, 0x8b2, 0x90c, 0x912},  # libsmartconfig: 25 one-way, not reached by fixture cases (no case_search.py config)
        "TOUCH_Find_sync_ht40": {0x20c, 0x224, 0x22a, 0x308, 0x30e, 0x346, 0x34c, 0x388, 0x38e, 0x46e},  # libsmartconfig: 10 one-way, not reached by fixture cases (no case_search.py config)
        "esp_smartconfig_start_local": {0x1e, 0x24, 0x78, 0x7e, 0xb4, 0xba, 0xf6, 0xfc, 0x172, 0x178, 0x1c8, 0x1ce},  # libsmartconfig: 12 one-way, not reached by fixture cases (no case_search.py config)
        "sc_ieee80211_data_extract": {0x138, 0x13e},  # libsmartconfig: 2 one-way, not reached by fixture cases (no case_search.py config)
        "sc_init_sniffer_glob": {0x34, 0x3e, 0x44},  # libsmartconfig: proven infeasible, review 27 (0x34 NULL re-check after a faulting store, FAULT_TARGETS case 12; 0x3e/0x44 only inside it)
        # KISS_Get_sequ_data: the six one-way edges are the g_osi_funcs_p == NULL and log-slot
        #   (+332) == NULL tests guarding its three log calls: `lw a5,0(a5)` (R_RISCV_LO12_I
        #   g_osi_funcs_p) then `beqz a5` at 0x194 / 0x348 / 0x45c, `lw s2|s0,332(a5)` then
        #   `beqz` at 0x19a / 0x350 / 0x462. esp_wifi_init installs g_osi_funcs_p, whose +332
        #   slot is _log_write = esp_log_write_wrapper (C3 esp_adapter.c), before smartconfig
        #   starts; the same adapter contract argued for ht40_scanning_sync_frame above.
        "KISS_Get_sequ_data": {0x194, 0x19a, 0x348, 0x350, 0x45c, 0x462},  # libsmartconfig: 6 one-way, not reached by fixture cases (no case_search.py config)
        # libsmartconfig: 0x10e0 and the region behind its fall-through (0x10f2..0x1126, 0x13b6..0x13ee)
        # proven infeasible, review 29 (band-mode word never 3; PROOF-band-mode.md). 0x135e, review 30
        # (PROOF-band-mode-2.md); 0x3a0, 0x4d6, 0xe10, review 30 (PROOF-TOUCH_Deal_with-bounds.md).
        # Any other one-way site is not covered here.
        "TOUCH_Deal_with": {0x1f2, 0x1f8, 0x2ce, 0x2d4, 0x3a0, 0x470, 0x47c, 0x484, 0x48c, 0x4d6, 0x57c, 0x582, 0x594, 0x5ca, 0x632, 0x6ea, 0x86c, 0x872, 0x8a0, 0x8a6, 0x8da, 0x8e0, 0x936, 0x93c, 0xa56, 0xa5c, 0xb62, 0xb68, 0xbaa, 0xbb0, 0xe10, 0xe38, 0xe3e, 0xf3c, 0xf42, 0x1094, 0x109a, 0x10f2, 0x10f6, 0x1104, 0x1116, 0x1126, 0x11a6, 0x11ac, 0x11e0, 0x11e6, 0x1316, 0x131c, 0x135e, 0x13b6, 0x13bc, 0x13ca, 0x13de, 0x13ee, 0x15a4, 0x15aa, 0x15d6, 0x15dc, 0x160e, 0x1614, 0x1668, 0x166e, 0x177e, 0x1784, 0x188e, 0x1894, 0x18d6, 0x18dc},  # libsmartconfig: 10 never executed; 58 one-way, not reached by fixture cases (no case_search.py config)
        "KISS_Init_Glob_Diret": {0x3a},  # libsmartconfig: 1 one-way, not reached by fixture cases (no case_search.py config)
        "KISS_Init_Glob_Trans": {0x3a},  # libsmartconfig: 1 one-way, not reached by fixture cases (no case_search.py config)
        "TOUCH_Init_guide_glob": {0x64},  # libsmartconfig: proven infeasible, review 27 (NULL re-check after a faulting store, FAULT_TARGETS case 12)
        "TOUCH_v2_init_glob": {0x30},  # libsmartconfig: 1 one-way, not reached by fixture cases (no case_search.py config)
        # libsmartconfig: 0x286 (never falls through) and 0x31a (not reached) proven infeasible,
        # review 32 (SnifGlob+20 is in {0, 1, 3}, never 2; PROOF-snifglob-state.md).
        "esp_smartconfig_stop_local": {0x22, 0x28, 0x70, 0x76, 0x286, 0x31a},  # libsmartconfig: 1 never executed; 5 one-way, not reached by fixture cases (no case_search.py config)
        # ht40_scanning_sync_frame: 0xa2 proven infeasible, review 36 (PROOF-ht40-scanning-single-match.md).
        # ht40_scanning_sync_frame: 0xa2 (`bnez a4`, a4 = matched flag, `li a4,0` at 0x72, set only at 0x1ae
        #   after a match) needs two (index, qos) pairs with the same length in one call. The loop at .L20 (0x1ba)
        #   compares len with sc_fixed_offset[2*i] + sc_sync_frame[0] + 2*qos, i = 3..0, qos = 1 then 0 (0x74, 0x1d6).
        #   Pinned bytes (objdump -s): sc_fixed_offset (sc_esptouch_v2.o) = 24 24 2c 2c 38 38 34 34 38 34, so
        #   [0,2,4,6] = 36,44,56,52; sc_sync_frame[0] (sc_broadcast.o) = 0x0418 = 1048. Candidates: qos 1 ->
        #   36+1048+2 = 1086, 1094, 1106, 1102; qos 0 -> 1084, 1092, 1104, 1100: eight distinct values, six inside the
        #   window 165..1102 (0x44: len <= sc_fixed_offset[6]+1050 = 1102; 0x50: len > sc_fixed_offset[0]+128 = 164).
        #   A length matches at most one pair, so a4 is 0 whenever .L17 is entered.
        #   0xaa/0xb0, 0x11e/0x126, 0x232/0x238: g_osi_funcs_p and its log-write slot are NULL; esp_wifi_init
        #   installs both before smartconfig starts. 0x162: the locked channel byte is 0, but the channel is
        #   the rx channel or SnifGlob[1], which sc_listen_next_channel sets to 1..14 before promiscuous rx.
        "ht40_scanning_sync_frame": {0xa2, 0xaa, 0xb0, 0x11e, 0x126, 0x232, 0x238},  # libsmartconfig: 7 one-way, not reached by fixture cases (no case_search.py config)
        # sc_is_sync_frame: 0x292 (`beqz s1`, s1 = a4) and 0x1b4 (reached with the channel lock clear
        #   only through 0x292) need a4 == 0. a4 is the RX channel: sc_recv_callback+0x1e stores
        #   `lhu 10(packet) & 15` (wifi_pkt_rx_ctrl_t's primary channel, 1..14) at record + 21, which
        #   sc_recv_callback_broadcast+0x3e passes as a4. Channel 0 is outside the domain.
        "sc_is_sync_frame": {0x10e, 0x116, 0x15e, 0x164, 0x1b4, 0x25e, 0x264, 0x292, 0x2f0, 0x2f8},  # libsmartconfig: proven infeasible: 8 class A/B log guards (review 26), 0x1b4/0x292 RX channel 0 (review 27)
        "sc_recv_callback_ht40_ctrl": {0x72, 0x78, 0xfe, 0x104, 0x1d6, 0x1de, 0x22c, 0x234, 0x294, 0x29c, 0x330, 0x338, 0x38e, 0x394, 0x412, 0x418, 0x568, 0x56e},  # libsmartconfig: 18 one-way, not reached by fixture cases (no case_search.py config)
        "mt_deinit": {0x64, 0x6a, 0xf4, 0xfa, 0x142, 0x148, 0x188, 0x18e, 0x1be, 0x1c4},  # libespnow: registered log adapter (reviewed; tools/infeasible_sites.json); the four invariant hangs are HANG_TARGETS cases
        "mt_set_peer_rate_config": {0x86, 0x8c, 0xc8, 0xce, 0x14a, 0x152, 0x1a6, 0x1ae, 0x1ee, 0x1f6, 0x23c, 0x244, 0x282, 0x28a},  # libespnow: 14 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "mt_copy_peer": {0x84, 0x8a},  # libespnow: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "mt_set_lmk": {0xa8, 0xae, 0x12a},  # libespnow: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02); 0x12a one-way, not reached in domain: held (private); see coordinator (espnow-refresh, 2026-12-22)
        "esp_now_switch_channel_tx": {0x8a, 0x90},  # libespnow: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "mt_del_peer": {0x20, 0x26},  # libespnow: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "mt_fetch_peer": {0x1a, 0x20},  # libespnow: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "mt_get_lmk": {0xa, 0x14, 0x1a},  # libespnow: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02); 0xa one-way, not reached: the a0 NULL searched case is labelled beyond domain (domain_overrides.json; evidence/c3-snowball-08/libespnow-refresh, PROOF-mt_get_lmk-a0.md for review)
        "mt_get_peer": {0x22, 0x28},  # libespnow: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "mt_get_peer_info": {0x12, 0x18},  # libespnow: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "mt_is_peer_exist": {0x14, 0x1a},  # libespnow: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "mt_mod_peer": {0x1e, 0x24, 0x156, 0x15c, 0x19c, 0x1a2},  # libespnow: 6 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "mt_send": {0x32, 0x38, 0xbe, 0xc4},  # libespnow: 4 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "esp_now_add_peer": {0x3e, 0x44, 0x90, 0x96},  # libespnow: 4 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "esp_now_deinit": {0x36, 0x3c, 0x86, 0x8c},  # libespnow: 4 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "esp_now_del_peer": {0x3e, 0x44, 0x90, 0x96},  # libespnow: 4 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "esp_now_fetch_peer": {0x42, 0x48, 0x96, 0x9c},  # libespnow: 4 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "esp_now_get_peer": {0x42, 0x48, 0x96, 0x9c},  # libespnow: 4 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "esp_now_get_peer_num": {0x3e, 0x44, 0x90, 0x96},  # libespnow: 4 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "esp_now_get_user_oui": {0x3e, 0x44},  # libespnow: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "esp_now_get_version": {0x3e, 0x44},  # libespnow: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "esp_now_init": {0x38, 0x3e, 0x8c, 0x92, 0xd2, 0xd8, 0x11c, 0x122},  # libespnow: 8 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "esp_now_is_peer_exist": {0x34, 0x3a, 0x86, 0x8c},  # libespnow: 4 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "esp_now_mod_peer": {0x3e, 0x44, 0x90, 0x96},  # libespnow: 4 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "esp_now_register_recv_cb": {0x3e, 0x44, 0x90, 0x96},  # libespnow: 4 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "esp_now_register_send_cb": {0x3e, 0x44, 0x90, 0x96},  # libespnow: 4 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "esp_now_send": {0x48, 0x4e, 0xa4, 0xaa, 0x11c, 0x122},  # libespnow: 6 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "esp_now_set_peer_rate_config": {0x42, 0x48, 0x98, 0x9e, 0xec, 0xf2, 0x13e, 0x144, 0x16a, 0x170, 0x19e, 0x1a4, 0x204, 0x20a},  # libespnow: 14 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "esp_now_set_pmk": {0x3e, 0x44, 0x90, 0x96},  # libespnow: 4 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "esp_now_set_user_oui": {0x3e, 0x44},  # libespnow: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "esp_now_set_wake_window": {0x3e, 0x44, 0x90, 0x96},  # libespnow: 4 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "esp_now_unregister_recv_cb": {0x3a, 0x40, 0x88, 0x8e},  # libespnow: 4 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "esp_now_unregister_send_cb": {0x3a, 0x40, 0x88, 0x8e},  # libespnow: 4 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "mt_add_peer": {0x16, 0x30, 0x74, 0x7a, 0xb0, 0xb6, 0xe6, 0xec, 0x116, 0x11c, 0x152, 0x15a, 0x19a, 0x1a2, 0x1e8, 0x1ee, 0x238, 0x23e, 0x2c4, 0x2ca, 0x30c, 0x312, 0x34c, 0x352, 0x38c, 0x392, 0x3f6, 0x3fc},  # libespnow: registered log adapter (reviewed; tools/infeasible_sites.json); the four invariant hangs are HANG_TARGETS cases
        "mt_get_key_idx.constprop.0": {0x4a, 0x56},  # libespnow: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "mt_get_peer_num": {0x1a, 0x20},  # libespnow: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "mt_get_user_oui": {0x1a, 0x20},  # libespnow: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "mt_get_version": {0x1a, 0x20},  # libespnow: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "mt_init": {0x5e, 0x64, 0xcc, 0xd2},  # libespnow: 4 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "mt_register_recv_cb": {0x1a, 0x20},  # libespnow: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "mt_register_send_cb": {0x1a, 0x20},  # libespnow: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "mt_send_cb": {0x2e, 0x34, 0x6c, 0x72},  # libespnow: 4 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        "mt_set_pmk": {0x1a, 0x20},  # libespnow: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-02, tools/infeasible_sites.json; evidence/c3-snowball-02)
        # 0x12: gWapiSm NULL; retail then loads 4(s1) at 0x2c with s1 = NULL, a load fault on the C3.
        "wapi_sm_set_param": {0xc},  # libwapi: parameter id 0 arm (the only caller passes 3, 1, 2), reviewed infeasible (infeasible-review-03, tools/infeasible_sites.json; evidence/c3-snowball-04)
        "wapi_sm_set_ap_wapi_ie": {0x3a},  # libwapi: IE NULL arm (the only caller passes a checked IE), reviewed infeasible (infeasible-review-03, tools/infeasible_sites.json; evidence/c3-snowball-04)
        "wapi_get_bssid": {0x4, 0x6},  # libwapi: NULL src/dst arms (six ops+8 call sites pass sm and a stack buffer), reviewed infeasible (infeasible-review-03, tools/infeasible_sites.json; evidence/c3-snowball-04)
        "wapi_mk_mic.constprop.0.isra.0": {0x2c},  # libwapi: NULL hmac_sha256_vector arm (default wpa_crypto_funcs), reviewed infeasible (infeasible-review-03, tools/infeasible_sites.json; evidence/c3-snowball-04)
        "wapi_parse_wapi_ie": {0x14},  # libwapi: out NULL arm (both slot-4 callers pass a stack buffer), reviewed infeasible (infeasible-review-03, tools/infeasible_sites.json; evidence/c3-snowball-04)
        "wapi_set_assoc_wapi_ie": {0x14},  # libwapi: ie NULL arm (the frame write pointer), reviewed infeasible (infeasible-review-03, tools/infeasible_sites.json; evidence/c3-snowball-04)
        "wapi_set_bssid": {0xc},  # libwapi: bssid NULL arm (bss+4 or ieee80211_ethbroadcast), reviewed infeasible (infeasible-review-03, tools/infeasible_sites.json; evidence/c3-snowball-04)
        # 0x34: the only caller (wapi_set_assoc_wapi_ie) passes &len with len = 32, never < 24.
        # 0x14a: dead; written is 24 once the suites are appended, never negative.
        "wapi_sm_set_assoc_wapi_ie_default": {0x34, 0x11e, 0x14a, 0x150},  # libwapi: capacity is 32 and the IE written is 24 bytes (assert/hang exits 0x11e, 0x150), reviewed infeasible (infeasible-review-03, tools/infeasible_sites.json; evidence/c3-snowball-04)
        "get_rx_buffer1": {0x1f8},  # librftest: 1 one-way, not reached by case_search.py search
        "get_rx_buffer": {0xc8},  # librftest: 1 one-way, not reached by case_search.py search
        "crystal_test": {0x2f2},  # librftest: 1 one-way, not reached by case_search.py search
        "do_rx_poll": {0x1a4},  # librftest: 1 one-way, not reached by case_search.py search
        "ESP_TEST_GPIO": {0x160},  # librftest: 1 one-way, not reached by case_search.py search
        "bt_pbus_rx_dco_cal": {0x19e, 0x218},  # librftest: 2 one-way, not reached by case_search.py search
        "burnin_test_func": {0x260},  # librftest: 1 one-way, not reached by case_search.py search
        "esp_phy_getstopcmd": {0x5e, 0x74, 0x88},  # librftest: 3 one-way, not reached by case_search.py search
        "rfpll_cal_time": {0x70, 0x7c},  # librftest: 2 one-way, not reached by case_search.py search
        "rtc_sar_read": {0x1e},  # librftest: 1 one-way, not reached by case_search.py search
        "run_para_array_clear": {0xe},  # librftest: 1 one-way, not reached by case_search.py search
        "run_rftest_case": {0xa3c},  # librftest: 1 one-way, not reached by case_search.py search
        "rx_2440m_opt": {0x208, 0x20c},  # librftest: 2 one-way, not reached by case_search.py search
        "rx_pbus_set": {0x8e},  # librftest: 1 one-way, not reached by case_search.py search
        "tx_pbus_set": {0x9c},  # librftest: 1 one-way, not reached by case_search.py search
        "mesh_parent_insert_candidate": {0x34, 0x3a, 0xc6, 0xcc},  # libmesh: (c) 2 NULL _log_write slot (ESP-IDF always sets it); 2 one-way, not reached by mesh_cases.py search
        "esp_mesh_set_parent_candidate_config": {0x54},  # libmesh: 1 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "_mesh_check_window_close_expire": {0x74, 0x7c, 0xc2, 0xe4, 0x10c},  # libmesh: 5 one-way, not reached by mesh_cases.py search
        "_mesh_check_window_open_expire": {0x66, 0x6c, 0x9c},  # libmesh: 1 never executed; 2 one-way, not reached by mesh_cases.py search
        "_mesh_find_root_competitor": {0x5a, 0xec, 0x126, 0x292, 0x318, 0x470},  # libmesh: (c) 5 NULL _log_write slot (ESP-IDF always sets it); 1 one-way, not reached by mesh_cases.py search
        "_mesh_remove_gone": {0x40},  # libmesh: 1 one-way, not reached by mesh_cases.py search
        "_mesh_reset_window_open_time": {0x76, 0x80},  # libmesh: 1 never executed; 1 one-way, not reached by mesh_cases.py search
        "_mesh_roots_process_announce": {0xbc, 0xde, 0xe0, 0xf2, 0xfc, 0x108, 0x21e, 0x242},  # libmesh: 3 never executed; 5 one-way, not reached by mesh_cases.py search
        "_mesh_roots_process_conflict_table": {0x8c, 0xfe},  # libmesh: 2 one-way, not reached by mesh_cases.py search
        "_mesh_roots_process_fixed.part.0": {0x24, 0x54, 0x66},  # libmesh: 2 never executed; 1 one-way, not reached by mesh_cases.py search
        "_mesh_roots_process_gone": {0xe0, 0x106},  # libmesh: 2 one-way, not reached by mesh_cases.py search
        "_mesh_roots_process_stop": {0x62, 0x6c, 0x82, 0x94, 0xec, 0x100, 0x14e},  # libmesh: 3 never executed; 4 one-way, not reached by mesh_cases.py search
        "_mesh_set_flag_roots_found": {0x50, 0x76, 0xc0},  # libmesh: 3 one-way, not reached by mesh_cases.py search
        "_mesh_timer_process_announce": {0xb0, 0xbc, 0xc4, 0x11c},  # libmesh: 2 never executed; 2 one-way, not reached by mesh_cases.py search
        "_mesh_timer_process_conflict_root": {0x6e, 0x76, 0xdc, 0xe4, 0x172},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 4 one-way, not reached by mesh_cases.py search
        "_mesh_timer_process_yield": {0x2e, 0x7a, 0x8c, 0xfa, 0x10c, 0x16e, 0x182, 0x188, 0x1a0},  # libmesh: 8 never executed; 1 one-way, not reached by mesh_cases.py search
        "candidate_monitor_timer_start": {0x3c, 0x40, 0x46, 0x4c, 0xa6, 0xac, 0xf8, 0xfc, 0x160, 0x172, 0x19a},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 4 never executed; 6 one-way, not reached by mesh_cases.py search
        "esp_mesh_add_conflict_root": {0x56, 0x5c, 0x18e},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 2 one-way, not reached by mesh_cases.py search
        "esp_mesh_clear_parent.part.0": {0x30, 0x36},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 1 one-way, not reached by mesh_cases.py search
        "esp_mesh_compute_my_votes": {0x4e, 0x56, 0x6e, 0x74, 0x7c, 0x82, 0x9c},  # libmesh: 1 one-way, not reached by mesh_cases.py search; 6 reached only by out-of-domain cases (mesh_cases/excluded.json)
        "esp_mesh_compute_votes": {0x2a, 0x40, 0x4a, 0x5a, 0x60, 0x80},  # libmesh: 5 never executed; 1 one-way, not reached by mesh_cases.py search
        "esp_mesh_connect": {0x2e, 0x34},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 1 one-way, not reached by mesh_cases.py search
        "esp_mesh_decrypt_vnd_ie": {0x30},  # libmesh: 1 one-way, not reached by mesh_cases.py search
        "esp_mesh_disconnect": {0x2e, 0x34},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 1 one-way, not reached by mesh_cases.py search
        "esp_mesh_encrypt_vnd_ie": {0x30},  # libmesh: 1 one-way, not reached by mesh_cases.py search
        "esp_mesh_get_beacon_interval": {0x2c},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 0x26 reached both ways (class A entry withdrawn 2026-12-22, esp_wifi_init window)
        "esp_mesh_get_conflict_root_state": {0xa6, 0xaa, 0xae, 0x132, 0x136, 0x138, 0x162, 0x17e, 0x186, 0x1c0, 0x1ce, 0x1d4},  # libmesh: 5 never executed; 7 one-way, not reached (c3-snowball-08 callee-return and memcmp cases reach the rest)
        "esp_mesh_get_vnd_ssid_len": {0x44, 0x4e, 0x56},  # libmesh: 2 never executed; 1 one-way, not reached by mesh_cases.py search
        "esp_mesh_ie_monitor": {0x3a, 0x40, 0xb8},  # libmesh: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08); 1 one-way, not reached (c3-snowball-08 callee-return cases reach the rest)
        "esp_mesh_ie_update_rssi": {0x2e, 0x42, 0x56, 0x78},  # libmesh: 4 one-way, not reached by mesh_cases.py search
        "esp_mesh_insert_child": {0x38, 0x3e, 0x10c, 0x112, 0x1fe, 0x20c, 0x218, 0x220, 0x2c0, 0x2c6},  # libmesh: (c) 3 NULL _log_write slot (ESP-IDF always sets it); 3 never executed; 4 one-way, not reached by mesh_cases.py search
        "esp_mesh_is_switch_parent": {0x40, 0xae, 0x1b4},  # libmesh: 3 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "esp_mesh_map_change_beacon_interval": {0x80},  # libmesh: 1 one-way, not reached by mesh_cases.py search
        "esp_mesh_map_probe_response": {0x9e, 0x102, 0x108},  # libmesh: 1 never executed; 2 one-way, not reached by mesh_cases.py search
        "esp_mesh_map_reject_connection": {0x78, 0xa8},  # libmesh: 2 one-way, not reached by mesh_cases.py search
        "esp_mesh_map_stop_beacon": {0x58, 0x5e, 0x66, 0x70, 0x8c, 0x92, 0xa2, 0xae, 0xc4},  # libmesh: 4 never executed; 5 one-way, not reached by mesh_cases.py search
        "esp_mesh_monitor_parent_candidate_ie": {0x32, 0x36, 0x54, 0x5c, 0x92, 0x9a, 0xd2, 0xda, 0x1f2, 0x206, 0x20e},  # libmesh: 3 never executed; 8 one-way, not reached by mesh_cases.py search
        "esp_mesh_monitor_parent_ie": {0xd4, 0x10a, 0x13a, 0x170, 0x1c4, 0x1ca, 0x246, 0x2b2, 0x2da, 0x2ee, 0x3b6, 0x3c8, 0x3ec, 0x42c},  # libmesh: 3 never executed; 11 one-way, not reached by mesh_cases.py search
        "esp_mesh_monitor_vote_candidate_rssi": {0x56, 0x70, 0xa4, 0xc4, 0xe2},  # libmesh: 3 never executed; 2 one-way, not reached by mesh_cases.py search
        "esp_mesh_nwk_task_init": {0x1a8, 0x354, 0x3b2},  # libmesh: 3 one-way, not reached by mesh_cases.py search
        "esp_mesh_parent_select": {0x56, 0x5c, 0x1e8, 0x1ee, 0x264, 0x26a, 0x38c, 0x392, 0x492, 0x49a, 0x6a8, 0x6ae, 0x832, 0x838, 0x8d4, 0x8da},  # libmesh: (c) 8 NULL _log_write slot (ESP-IDF always sets it); 8 one-way, not reached by mesh_cases.py search
        "esp_mesh_parse_beacon": {0x70, 0x9c, 0xac, 0x136},  # libmesh: 2 never executed; 2 one-way, not reached by mesh_cases.py search
        "esp_mesh_parse_conflict_assoc_ie": {0xf6, 0x128, 0x1d6, 0x1dc, 0x318, 0x33c, 0x3c4, 0x3e0},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 2 never executed; 5 one-way, not reached by mesh_cases.py search
        "esp_mesh_parse_ps_ie": {0x30, 0x54, 0x9a, 0xac, 0xda, 0x102, 0x182, 0x186, 0x194, 0x1d8, 0x1e4, 0x1f4, 0x20a, 0x224},  # libmesh: 4 never executed; 10 one-way, not reached by mesh_cases.py search
        "esp_mesh_process_ps_awake": {0xda},  # libmesh: 1 one-way, not reached by mesh_cases.py search
        "esp_mesh_process_ps_type": {0x46, 0x4a, 0x7c},  # libmesh: 3 one-way, not reached by mesh_cases.py search
        "esp_mesh_ps_duty_cycle_get_process": {0x48, 0x4e},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 1 one-way, not reached by mesh_cases.py search
        "esp_mesh_ps_duty_cycle_set_process": {0x92, 0xcc, 0x18c, 0x1b4, 0x24e},  # libmesh: 5 one-way, not reached by mesh_cases.py search
        "esp_mesh_push_to_nwk_queue": {0x2c, 0x32, 0xa2, 0xa8, 0xf6, 0xfc, 0x10c},  # libmesh: (c) 3 NULL _log_write slot (ESP-IDF always sets it); 4 one-way, not reached by mesh_cases.py search
        "esp_mesh_remove_children": {0xb8},  # libmesh: 1 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "esp_mesh_remove_conflict_root": {0x0},  # libmesh: 1 one-way, not reached by mesh_cases.py search
        "esp_mesh_scan_done": {0x56, 0x5c, 0xe8, 0xee, 0x158, 0x15e, 0x242, 0x24c, 0x252, 0x32a, 0x616, 0x61c},  # libmesh: (c) 4 NULL _log_write slot (ESP-IDF always sets it); 2 never executed; 6 one-way, not reached by mesh_cases.py search
        "esp_mesh_scan_done_vote": {0x58, 0x5e, 0xf4, 0x10a, 0x120, 0x138, 0x142, 0x148, 0x17c, 0x194, 0x1bc, 0x1ca, 0x1d6, 0x1de, 0x1e4, 0x200, 0x20c, 0x228, 0x246, 0x25e, 0x2be, 0x2c4, 0x300, 0x392, 0x3be, 0x3cc, 0x3d4, 0x3da, 0x3f2, 0x3f8, 0x442},  # libmesh: (c) 2 NULL _log_write slot (ESP-IDF always sets it); 24 never executed; 5 one-way, not reached by mesh_cases.py search
        "esp_mesh_send_rmv_announcement": {0x2a, 0x30, 0xac, 0xb2, 0xc6, 0xd2, 0xe4, 0xea, 0x118, 0x172, 0x17a, 0x18c, 0x192, 0x1c8, 0x1d0},  # libmesh: (c) 4 NULL _log_write slot (ESP-IDF always sets it); 3 never executed; 8 one-way, not reached by mesh_cases.py search
        "esp_mesh_sta_connect": {0xb6, 0xbc, 0xcc, 0xec, 0x166, 0x16c, 0x1a4, 0x1b6, 0x1be, 0x1c4, 0x1f4, 0x1fa},  # libmesh: (c) 2 NULL _log_write slot (ESP-IDF always sets it); 5 never executed; 5 one-way, not reached by mesh_cases.py search
        "esp_mesh_sta_monitor_rssi": {0x0, 0x42, 0xa6, 0xc8, 0xda, 0x112},  # libmesh: 3 never executed; 3 one-way, not reached by mesh_cases.py search
        "esp_mesh_sync_interface_tsf": {0x3a, 0x8e, 0x92, 0x96},  # libmesh: 4 one-way, not reached by mesh_cases.py search
        "ieee80211_add_mesh_duty_signaling": {0x24, 0x8c, 0xb4},  # libmesh: 2 never executed; 1 one-way, not reached by mesh_cases.py search
        "ieee80211_add_mesh_ext_assoc_ie": {0x1c, 0x64},  # libmesh: 1 never executed; 1 one-way, not reached by mesh_cases.py search
        "ieee80211_add_mesh_ps_ie": {0x1c, 0x64},  # libmesh: 1 never executed; 1 one-way, not reached by mesh_cases.py search
        "ieee80211_add_mesh_roots_ie": {0x5e, 0x6c, 0xd6, 0x108},  # libmesh: 3 never executed; 1 one-way, not reached by mesh_cases.py search
        "ieee80211_add_mesh_ssid_ie": {0x3e, 0xb0},  # libmesh: 1 never executed; 1 one-way, not reached by mesh_cases.py search
        "ieee80211_init_mesh_assoc_ie": {0x30, 0x54},  # libmesh: 2 one-way, not reached by mesh_cases.py search
        "ieee80211_is_mesh_roots_announce": {0x40, 0x6c, 0x6e, 0x88, 0x8c, 0x92, 0xae},  # libmesh: 6 never executed; 1 one-way, not reached by mesh_cases.py search
        "ieee80211_is_mesh_roots_fixed": {0x2c, 0x50},  # libmesh: 1 never executed; 1 one-way, not reached by mesh_cases.py search
        "ieee80211_is_mesh_roots_gone": {0x2c, 0x50},  # libmesh: 1 never executed; 1 one-way, not reached by mesh_cases.py search
        "ieee80211_is_mesh_roots_valid": {0x88},  # libmesh: 1 one-way, not reached by mesh_cases.py search
        "ieee80211_is_mesh_roots_yield": {0x1a},  # libmesh: 1 one-way, not reached by mesh_cases.py search
        "ieee80211_mesh_quick_set": {0x12e, 0x136, 0x13a, 0x144},  # libmesh: 4 never executed
        "ieee80211_vnd_mesh_quick_set": {0xb2, 0x116, 0x11a},  # libmesh: 3 one-way, not reached by mesh_cases.py search
        "ieee80211_vnd_mesh_roots_set": {0x18c, 0x1c6, 0x216, 0x232, 0x24c, 0x2b6, 0x2fe, 0x312, 0x368, 0x3b8, 0x3d4, 0x3e6},  # libmesh: (c) 3 NULL _log_write slot (ESP-IDF always sets it); 4 never executed; 5 one-way, not reached by mesh_cases.py search
        "is_esp_mesh_ext_assoc": {0x32, 0x38, 0x50},  # libmesh: 2 never executed; 1 one-way, not reached by mesh_cases.py search
        "is_mesh_child": {0x48},  # libmesh: 1 one-way, not reached by mesh_cases.py search
        "mesh_add_invalid_rc": {0x28, 0x2e, 0xa0, 0xca, 0xd0},  # libmesh: (c) 2 NULL _log_write slot (ESP-IDF always sets it); 3 one-way, not reached by mesh_cases.py search
        "mesh_adjust_passive_scan_time": {0x68, 0x6e},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 1 one-way, not reached by mesh_cases.py search
        "mesh_candidate_monitor_timeout_process": {0x86},  # libmesh: 1 one-way, not reached by mesh_cases.py search
        "mesh_check_conflict_beacon": {0x22, 0x54, 0x62, 0x90, 0x94, 0xaa, 0xc8, 0xca},  # libmesh: 7 never executed; 1 one-way, not reached by mesh_cases.py search
        "mesh_check_last_rcandidate": {0xee, 0xf4, 0x15e, 0x168, 0x196, 0x19c, 0x20e, 0x214, 0x284, 0x28c, 0x294},  # libmesh: (c) 4 NULL _log_write slot (ESP-IDF always sets it); 7 one-way, not reached by mesh_cases.py search
        "mesh_check_rc_expire": {0x2c, 0x32, 0x92, 0x98, 0x112, 0x126, 0x12e, 0x148, 0x14e, 0x15a, 0x248, 0x254, 0x25a, 0x266, 0x2e6, 0x318, 0x32c, 0x33a, 0x346, 0x34e, 0x35a},  # libmesh: 6 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08); 7 never executed; 8 one-way, not reached (c3-snowball-08 callee-return and memcmp cases reach the rest)
        "mesh_connect_to_candidate": {0x38, 0x3e, 0xc4, 0xca, 0x1f8, 0x1fe, 0x298, 0x352, 0x366},  # libmesh: (c) 4 NULL _log_write slot (ESP-IDF always sets it); 5 one-way, not reached by mesh_cases.py search
        "mesh_connect_to_router": {0x36, 0x3c, 0x21e, 0x224, 0x2de, 0x2e4},  # libmesh: (c) 3 NULL _log_write slot (ESP-IDF always sets it); 3 one-way, not reached by mesh_cases.py search
        "mesh_find_root_competitor": {0x1a, 0x26, 0x38, 0x3e, 0x10a, 0x130, 0x138, 0x17a, 0x1b2, 0x1ba, 0x1dc},  # libmesh: 5 never executed; 6 one-way, not reached by mesh_cases.py search
        "mesh_get_vnd_roots_len": {0x58},  # libmesh: 1 one-way, not reached by mesh_cases.py search
        "mesh_init_rcandidate": {0x56, 0x5c},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 1 one-way, not reached by mesh_cases.py search
        "mesh_is_ie_ignored": {0x4c, 0x58},  # libmesh: 1 never executed; 1 one-way, not reached by mesh_cases.py search
        "mesh_is_last_rc_existing": {0x32, 0x46, 0x50, 0x74, 0x78, 0x7e, 0xb8, 0xde, 0xe0, 0xf2, 0xfc, 0x10e},  # libmesh: 11 never executed; 1 one-way, not reached by mesh_cases.py search
        "mesh_is_new_found_conflict_root": {0x2c},  # libmesh: 1 one-way, not reached by mesh_cases.py search
        "mesh_is_new_root_found": {0x80},  # libmesh: 1 one-way, not reached (c3-snowball-08 callee-return and memcmp cases reach the rest)
        "mesh_is_new_root_invalid": {0x14, 0x18, 0x1c, 0x24, 0x64, 0x72, 0x92, 0x96},  # libmesh: 5 never executed; 3 one-way, not reached by mesh_cases.py search
        "mesh_node_process_cycle": {0xba, 0xc0},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 1 one-way, not reached by mesh_cases.py search
        "mesh_node_process_healing": {0x26, 0x2c, 0x9e},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 2 one-way, not reached by mesh_cases.py search
        "mesh_nwk_add_conflict_roots": {0x32, 0x38, 0xa0, 0xa6, 0xd8, 0xde, 0x20e},  # libmesh: (c) 3 NULL _log_write slot (ESP-IDF always sets it); 4 one-way, not reached by mesh_cases.py search
        "mesh_nwk_change_layer": {0x2e, 0x34, 0x7c},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 2 one-way, not reached by mesh_cases.py search
        "mesh_nwk_check_conflict_roots": {0x30, 0x36, 0x7e, 0x8a, 0x9c, 0xa2, 0x10a, 0x114, 0x12a, 0x132, 0x142, 0x14c, 0x166, 0x16e},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 9 never executed; 4 one-way, not reached by mesh_cases.py search
        "mesh_nwk_check_layer": {0x52, 0xcc},  # libmesh: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "mesh_nwk_check_no_parent_found": {0x42},  # libmesh: 1 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "mesh_nwk_duty_check_allowed": {0x62, 0x6e, 0x74, 0x148, 0x156, 0x1d6, 0x1e2},  # libmesh: 3 never executed; 4 one-way, not reached by mesh_cases.py search
        "mesh_nwk_duty_post_event": {0x92},  # libmesh: 1 one-way, not reached by mesh_cases.py search
        "mesh_nwk_duty_process_remaining": {0x88, 0x8e, 0xaa, 0x102, 0x106, 0x110, 0x1b4, 0x1e2, 0x224, 0x24a, 0x2a6},  # libmesh: 8 never executed; 3 one-way, not reached by mesh_cases.py search
        "mesh_nwk_manual_networking": {0x174, 0x17a, 0x204, 0x20a},  # libmesh: (c) 2 NULL _log_write slot (ESP-IDF always sets it); 2 one-way, not reached by mesh_cases.py search
        "mesh_nwk_process_child_event": {0x4a, 0xcc},  # libmesh: 1 never executed; 1 one-way, not reached by mesh_cases.py search
        "mesh_nwk_process_ie_change": {0x348, 0x34e},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 1 one-way, not reached by mesh_cases.py search
        "mesh_nwk_process_leaf": {0x44},  # libmesh: 1 one-way, not reached by mesh_cases.py search
        "mesh_nwk_process_no_parent": {0x3a, 0x40},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 1 one-way, not reached by mesh_cases.py search
        "mesh_nwk_process_nvs_settings": {0x1a, 0xd2, 0xd8, 0x176, 0x17c},  # libmesh: (c) 2 NULL _log_write slot (ESP-IDF always sets it); 3 one-way, not reached by mesh_cases.py search
        "mesh_nwk_process_scan_done": {0x48, 0x4e, 0x84, 0x8a, 0xfc, 0x102, 0x1ac, 0x1b2},  # libmesh: (c) 4 NULL _log_write slot (ESP-IDF always sets it); 4 one-way, not reached by mesh_cases.py search
        "mesh_nwk_process_scan_request": {0x3a, 0x40, 0xe2, 0xe8},  # libmesh: (c) 2 NULL _log_write slot (ESP-IDF always sets it); 2 one-way, not reached by mesh_cases.py search
        "mesh_nwk_process_yield_roots_announce": {0x3a, 0x40, 0xb0, 0xb6, 0xea, 0xf0, 0x1b6, 0x1d6},  # libmesh: (c) 3 NULL _log_write slot (ESP-IDF always sets it); 1 never executed; 4 one-way, not reached by mesh_cases.py search
        "mesh_nwk_process_yield_roots_monitor": {0x34, 0x3a, 0xa4, 0xaa, 0x10c, 0x134, 0x15c, 0x162, 0x194},  # libmesh: (c) 3 NULL _log_write slot (ESP-IDF always sets it); 1 never executed; 5 one-way, not reached by mesh_cases.py search
        "mesh_nwk_remove_conflict_roots": {0x38, 0xe8},  # libmesh: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "mesh_nwk_task_deinit": {0x1a, 0x2a},  # libmesh: 1 never executed; 1 one-way, not reached by mesh_cases.py search
        "mesh_nwk_task_main": {0x300, 0x306, 0x41e, 0x424, 0x622, 0x628, 0x682, 0x688, 0x7e0, 0x7e8, 0x844, 0x84a, 0x8ee, 0x8f6, 0x940, 0x946, 0xa0e, 0xa16, 0xa9c, 0xaa4, 0xae8, 0xb9a, 0xba2, 0xbe6, 0xcfa, 0xd46, 0xd4c, 0xd90, 0xd9a, 0xe90, 0xe98, 0xeda, 0xee2, 0x12d4, 0x12da, 0x1472, 0x147c, 0x14ce, 0x14d8, 0x1538, 0x1542, 0x15da, 0x15e0, 0x17c0, 0x17c6, 0x17f4, 0x1a7e, 0x1a84, 0x1b0c, 0x1b16, 0x1c72, 0x1c78, 0x1e0e, 0x1e14, 0x1eca, 0x1ed0, 0x1fea, 0x1ff0, 0x208e, 0x2094, 0x2148, 0x214e, 0x21f0, 0x21f6, 0x2374, 0x237a, 0x246e, 0x2474, 0x255c, 0x2562, 0x26a0, 0x26a6, 0x2866, 0x2870, 0x294c, 0x2952, 0x2a0e, 0x2a14, 0x2b48, 0x2b4e, 0x2dfe, 0x2e04, 0x2f0e, 0x2f14, 0x2fe4, 0x2fea, 0x3226, 0x322c, 0x33e8, 0x33ee, 0x3470, 0x3476},  # libmesh: (c) 44 NULL _log_write slot (ESP-IDF always sets it); 48 one-way, not reached by mesh_cases.py search
        "mesh_parent_check_root_conflict": {0x42, 0x52, 0x5c, 0x74, 0x7a, 0x80, 0x8c, 0x98, 0x9e, 0xbe},  # libmesh: 9 never executed; 1 one-way, not reached by mesh_cases.py search
        "mesh_parent_select_done": {0x58, 0x5e, 0x250, 0x256, 0x330, 0x338, 0x558, 0x55e, 0x65c, 0x662, 0x698, 0x69e, 0x754, 0x75a},  # libmesh: (c) 7 NULL _log_write slot (ESP-IDF always sets it); 7 one-way, not reached by mesh_cases.py search
        "mesh_parse_conflict_roots_ie": {0x6a, 0x92, 0x11a, 0x120, 0x206, 0x20e, 0x2bc, 0x2c4, 0x3ac, 0x3b4},  # libmesh: (c) 5 NULL _log_write slot (ESP-IDF always sets it); 5 one-way, not reached by mesh_cases.py search
        "mesh_parse_ps_entire_rule": {0x146, 0x152, 0x15e, 0x194, 0x19a, 0x2a4, 0x320, 0x32c},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 2 never executed; 5 one-way, not reached by mesh_cases.py search
        "mesh_parse_ps_uplink_rule": {0x128, 0x12e, 0x1ba},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 2 one-way, not reached by mesh_cases.py search
        "mesh_post_parent_assoc_ie": {0x50},  # libmesh: 1 one-way, not reached by mesh_cases.py search
        "mesh_post_parent_switch_candidate": {0xf4},  # libmesh: 1 one-way, not reached by mesh_cases.py search
        "mesh_post_parent_weak_rssi": {0x150},  # libmesh: 1 one-way, not reached by mesh_cases.py search
        "mesh_process_child_macconnected": {0x60, 0x66, 0x138, 0x13e, 0x1b4, 0x1ca, 0x1de, 0x234, 0x23a},  # libmesh: (c) 3 NULL _log_write slot (ESP-IDF always sets it); 2 never executed; 4 one-way, not reached by mesh_cases.py search
        "mesh_process_root_candidate": {0x30, 0x36},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 1 one-way, not reached by mesh_cases.py search
        "mesh_process_roots_ie": {0xa8, 0xc2, 0xdc, 0x198, 0x1a0, 0x230, 0x266, 0x276},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 2 never executed; 5 one-way, not reached by mesh_cases.py search
        "mesh_ps_control_get_min_duty": {0x11e, 0x124},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 1 one-way, not reached by mesh_cases.py search
        "mesh_ps_control_timeout_process": {0xdc, 0x128, 0x12e, 0x168, 0x1c0, 0x1c8, 0x1ce},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 3 never executed; 3 one-way, not reached by mesh_cases.py search
        "mesh_ps_get_duties": {0x36, 0x3c, 0x90, 0x96},  # libmesh: (c) 2 NULL _log_write slot (ESP-IDF always sets it); 2 one-way, not reached by mesh_cases.py search
        "mesh_ps_set_new_duty": {0x2, 0x36, 0x7e},  # libmesh: 3 one-way, not reached by mesh_cases.py search
        "mesh_root_process_disconnect": {0x3e, 0x44, 0xa8},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 2 one-way, not reached by mesh_cases.py search
        "mesh_root_process_roots_ie": {0x88, 0xbc, 0xd6, 0x130, 0x134, 0x13c, 0x170, 0x178, 0x200, 0x23e, 0x25c},  # libmesh: 1 never executed; 10 one-way, not reached (c3-snowball-08 callee-return and memcmp cases reach the rest)
        "mesh_scan_done_process_weak": {0x7c},  # libmesh: 1 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "mesh_select_is_better_parent": {0x6, 0x8, 0x18, 0x36, 0x3e, 0x44, 0x4c, 0x52, 0x78, 0x80, 0x84, 0x88, 0xa2, 0xbc, 0xc2},  # libmesh: 1 never executed; 8 one-way, not reached by mesh_cases.py search; 6 reached only by out-of-domain cases (mesh_cases/excluded.json)
        "mesh_select_parent": {0x86, 0xa8, 0xae, 0xb8, 0xc0, 0xc2, 0xd0, 0xea, 0xf0, 0x164, 0x16c},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 5 never executed; 5 one-way, not reached by mesh_cases.py search
        "mesh_select_parent_compute_rank": {0x0, 0x24},  # libmesh: 2 one-way, not reached by mesh_cases.py search
        "mesh_select_parent_limit_layer2_cap": {0x92, 0x98, 0x10c, 0x112, 0x18c, 0x194, 0x204, 0x20c, 0x268, 0x27a},  # libmesh: (c) 4 NULL _log_write slot (ESP-IDF always sets it); 1 never executed; 5 one-way, not reached by mesh_cases.py search
        "mesh_select_parent_try_layer": {0x50, 0x56, 0xd2, 0xd8, 0x12c, 0x13c},  # libmesh: (c) 2 NULL _log_write slot (ESP-IDF always sets it); 1 never executed; 3 one-way, not reached by mesh_cases.py search
        "mesh_select_parent_try_rssi": {0x40, 0x42, 0x58, 0x74, 0x80, 0x86, 0x96, 0xfa, 0xfe, 0x10c, 0x10e, 0x112, 0x11c, 0x128, 0x130, 0x182, 0x198, 0x1a0, 0x1ac, 0x1b2, 0x1ba, 0x1cc, 0x1d0, 0x1e2, 0x1f0},  # libmesh: 23 never executed; 2 one-way, not reached by mesh_cases.py search
        "mesh_select_router": {0x16, 0x1c, 0x1e},  # libmesh: 3 one-way, not reached by mesh_cases.py search
        "mesh_select_set_ignore": {0x2e, 0x4a, 0x56, 0x58, 0x5e, 0x60, 0x6e, 0x7a, 0x80, 0xbe, 0xc4, 0xcc},  # libmesh: 11 never executed; 1 one-way, not reached by mesh_cases.py search
        "mesh_send_roots_fixed": {0x2c},  # libmesh: 1 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "mesh_send_roots_gone": {0x2c},  # libmesh: 1 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "mesh_send_roots_stop": {0x2c},  # libmesh: 1 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "mesh_set_parent_candidate": {0x2a, 0x54, 0xb8},  # libmesh: 3 one-way, not reached by mesh_cases.py search
        "mesh_update_current_parent": {0x30},  # libmesh: 1 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "mesh_update_ie_rssi": {0x46},  # libmesh: 1 one-way, not reached by mesh_cases.py search
        "mesh_update_rcandidate_rssi": {0x74},  # libmesh: 1 one-way, not reached by mesh_cases.py search
        "mesh_vote_root_candidate": {0xdc, 0xec, 0x11c, 0x12c, 0x15e, 0x1a2, 0x1aa, 0x1bc, 0x272, 0x396, 0x39c, 0x3cc, 0x3dc, 0x3e8, 0x3f2, 0x3fa, 0x434, 0x47a, 0x4bc, 0x4f4, 0x512, 0x52e, 0x53a, 0x55a, 0x566, 0x56c, 0x5ba, 0x5c8},  # libmesh: (c) 2 NULL _log_write slot (ESP-IDF always sets it); 16 never executed; 10 one-way, not reached by mesh_cases.py search
        "mesh_wifi_event_cb": {0x5a, 0x2aa, 0x2b0},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 2 one-way, not reached by mesh_cases.py search
        "print_roots_ie": {0xa4, 0x242},  # libmesh: 1 never executed; 1 one-way, not reached by mesh_cases.py search
        "print_txupQ_pending": {0x2a, 0x30, 0xf0, 0xf8, 0x1cc, 0x1d2, 0x264, 0x26a},  # libmesh: (c) 4 NULL _log_write slot (ESP-IDF always sets it); 4 one-way, not reached by mesh_cases.py search
        "route_announce_timeout_process": {0x32, 0x40, 0x56, 0x5c, 0x84, 0x8a},  # libmesh: (c) 2 NULL _log_write slot (ESP-IDF always sets it); 1 never executed; 3 one-way, not reached by mesh_cases.py search
        "scan_result_print": {0x2c, 0x32, 0x9c, 0xa2, 0x1da},  # libmesh: (c) 2 NULL _log_write slot (ESP-IDF always sets it); 3 one-way, not reached by mesh_cases.py search
        "esp_mesh_process_redundant_subchildren": {0x5c, 0xba, 0xc0, 0x180, 0x188, 0x1dc, 0x1e4, 0x23e, 0x24e, 0x260, 0x28e, 0x294, 0x2a6, 0x2b2, 0x2d4, 0x2e0, 0x2e6, 0x382, 0x38c, 0x392, 0x3cc},  # libmesh: (c) 3 NULL _log_write slot (ESP-IDF always sets it); 12 never executed; 6 one-way, not reached by mesh_cases.py search
        "dutytype2str": {0xe},  # libmesh: 1 one-way, not reached by mesh_cases.py search
        "esp_mesh_ap_enqueue": {0x2e, 0x34, 0x78, 0x84, 0x96, 0x9c, 0xd8, 0xec, 0x104, 0x11e, 0x136, 0x166, 0x182, 0x188, 0x190},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 11 never executed; 3 one-way, not reached by mesh_cases.py search
        "esp_mesh_ap_list_clear": {0x2e},  # libmesh: 1 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "esp_mesh_ap_list_clear_expire": {0x2c, 0x8c},  # libmesh: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "esp_mesh_ap_list_clear_invalid": {0x26, 0x2c, 0x68, 0x74, 0x86, 0x8c, 0xa8, 0xb8},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 4 never executed; 3 one-way, not reached by mesh_cases.py search
        "esp_mesh_ap_list_find": {0x14, 0x24, 0x26, 0x42, 0x4c, 0x52, 0x58, 0x68, 0x6e},  # libmesh: 8 never executed; 1 one-way, not reached by mesh_cases.py search
        "esp_mesh_ap_list_find_expire": {0x38},  # libmesh: 1 one-way, not reached by mesh_cases.py search
        "esp_mesh_ap_list_find_invalid": {0x82},  # libmesh: 1 one-way, not reached by mesh_cases.py search
        "esp_mesh_ap_list_update_invalid": {0x0, 0x12, 0x18, 0x1c, 0x20},  # libmesh: 3 never executed; 2 one-way, not reached by mesh_cases.py search
        "esp_mesh_available_txupQ_num": {0xc6, 0xcc, 0x17a, 0x180},  # libmesh: (c) 2 NULL _log_write slot (ESP-IDF always sets it); 2 one-way, not reached by mesh_cases.py search
        "esp_mesh_best_effort_tx": {0x48, 0xb2, 0x10e, 0x146, 0x23c, 0x242, 0x270, 0x27e, 0x282, 0x286, 0x2b0, 0x2b4, 0x2b6, 0x2d0, 0x2d8},  # libmesh: (c) 4 NULL _log_write slot (ESP-IDF always sets it); 1 never executed; 10 one-way, not reached by mesh_cases.py search
        "esp_mesh_channel_enable_jp": {0x40, 0x46},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 1 one-way, not reached by mesh_cases.py search
        "esp_mesh_check_multi_redundant_ack": {0x64, 0x6a, 0x12c, 0x15c, 0x168, 0x1d2, 0x1ee, 0x1f4, 0x214, 0x218, 0x21e},  # libmesh: (c) 2 NULL _log_write slot (ESP-IDF always sets it); 2 never executed; 7 one-way, not reached by mesh_cases.py search
        "esp_mesh_combine_multi_redundant_ack": {0xb6, 0xbc, 0x102, 0x11c, 0x124, 0x12a, 0x23e, 0x246, 0x24c},  # libmesh: (c) 2 NULL _log_write slot (ESP-IDF always sets it); 3 never executed; 4 one-way, not reached by mesh_cases.py search
        "esp_mesh_copy_mgmt_announce": {0x36, 0x3c, 0x88, 0x94, 0xa6, 0xac, 0xbe, 0xca, 0xdc, 0xe2, 0x100, 0x122, 0x12a, 0x13a, 0x15e, 0x16a, 0x17a, 0x182, 0x230, 0x23a, 0x240, 0x2de},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 17 never executed; 4 one-way, not reached by mesh_cases.py search
        "esp_mesh_create_mbox": {0x2e},  # libmesh: 1 one-way, reviewed infeasible (tools/infeasible_sites.json)
        "esp_mesh_delete_group_addr": {0x36, 0x3c, 0x8c, 0x98, 0xaa, 0xbc, 0xc2, 0xf0, 0x108, 0x12e, 0x13a, 0x140, 0x18e, 0x1ac, 0x1c8},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 11 never executed; 3 one-way, not reached by mesh_cases.py search
        "esp_mesh_delivery_toDS": {0x32, 0x38, 0x88, 0x8e, 0xe0, 0xe6, 0x134, 0x142, 0x174, 0x17c, 0x182, 0x1d0, 0x1da, 0x1e2},  # libmesh: (c) 3 NULL _log_write slot (ESP-IDF always sets it); 5 never executed; 6 one-way, not reached by mesh_cases.py search
        "esp_mesh_delivery_toSelf": {0x5e, 0x64, 0xf0, 0xf6, 0x14a, 0x150, 0x1b8, 0x1fa, 0x23c, 0x250, 0x274, 0x28a, 0x292, 0x302, 0x314, 0x33c, 0x348, 0x3b6, 0x3be},  # libmesh: (c) 4 NULL _log_write slot (ESP-IDF always sets it); 3 never executed; 12 one-way, not reached by mesh_cases.py search
        "esp_mesh_discard_context": {0x2c, 0x32, 0x94, 0x9a, 0x114},  # libmesh: (c) 2 NULL _log_write slot (ESP-IDF always sets it); 3 one-way, not reached by mesh_cases.py search
        "esp_mesh_flush_tcpip_queue": {0x66},  # libmesh: 1 one-way, not reached by mesh_cases.py search
        "esp_mesh_flush_upstream_packets": {0x42, 0xaa, 0xb0, 0xd8, 0xde, 0x15e, 0x164},  # libmesh: (c) 4 NULL _log_write slot (ESP-IDF always sets it); 3 one-way, not reached by mesh_cases.py search; 0x3c reached both ways (class A entry withdrawn 2026-12-22, esp_wifi_init window)
        "esp_mesh_force_txupQ_pending": {0x2c, 0x32, 0x98, 0x9e, 0xd4, 0xda, 0xf0},  # libmesh: (c) 3 NULL _log_write slot (ESP-IDF always sets it); 4 one-way, not reached by mesh_cases.py search
        "esp_mesh_forward_packet": {0x42, 0x48, 0xac, 0xb2, 0x104, 0x10a, 0x158, 0x17c, 0x184, 0x21a, 0x292, 0x312, 0x324, 0x32c, 0x336, 0x344, 0x350, 0x356, 0x372},  # libmesh: (c) 3 NULL _log_write slot (ESP-IDF always sets it); 8 never executed; 8 one-way, not reached by mesh_cases.py search
        "esp_mesh_free_context": {0x26, 0x2c, 0x6e},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 2 one-way, not reached by mesh_cases.py search
        "esp_mesh_free_mbox": {0x2c},  # libmesh: 1 one-way, reviewed infeasible (tools/infeasible_sites.json)
        "esp_mesh_get_attempts": {0x2c},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 0x26 reached both ways (class A entry withdrawn 2026-12-22, esp_wifi_init window)
        "esp_mesh_get_config": {0x2c},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 0x26 reached both ways (class A entry withdrawn 2026-12-22, esp_wifi_init window)
        "esp_mesh_get_group_list": {0x2c},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 0x26 reached both ways (class A entry withdrawn 2026-12-22, esp_wifi_init window)
        "esp_mesh_get_id": {0x2c},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 0x26 reached both ways (class A entry withdrawn 2026-12-22, esp_wifi_init window)
        "esp_mesh_get_ie_crypto_key": {0x30, 0x36, 0x68, 0x74, 0x86, 0x8c, 0xc8, 0xe2},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 4 never executed; 3 one-way, not reached by mesh_cases.py search
        "esp_mesh_get_optlen": {0x2c},  # libmesh: 1 one-way, reviewed infeasible (tools/infeasible_sites.json)
        "esp_mesh_get_parent_bssid": {0x2c},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 0x26 reached both ways (class A entry withdrawn 2026-12-22, esp_wifi_init window)
        "esp_mesh_get_root_addr": {0x28, 0x2e, 0x9c},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 2 one-way, not reached by mesh_cases.py search
        "esp_mesh_get_router": {0x2c},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 0x26 reached both ways (class A entry withdrawn 2026-12-22, esp_wifi_init window)
        "esp_mesh_get_routing_table": {0x48, 0xb0},  # libmesh: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "esp_mesh_get_rx_pending": {0x30, 0x36, 0x86, 0x8c, 0xe2, 0xe8, 0x120, 0x126, 0x148},  # libmesh: (c) 4 NULL _log_write slot (ESP-IDF always sets it); 5 one-way, not reached by mesh_cases.py search
        "esp_mesh_get_subnet_nodes_list": {0x34, 0x88, 0xde},  # libmesh: 3 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "esp_mesh_get_subnet_nodes_num": {0x34, 0x88},  # libmesh: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "esp_mesh_get_switch_parent_paras": {0x2c},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 0x26 reached both ways (class A entry withdrawn 2026-12-22, esp_wifi_init window)
        "esp_mesh_get_tx_pending": {0x2e, 0x34},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 1 one-way, not reached by mesh_cases.py search
        "esp_mesh_ie_update_capacity": {0x13c, 0x14c},  # libmesh: 1 never executed; 1 one-way, not reached by mesh_cases.py search
        "esp_mesh_init": {0x3a, 0x76, 0xa2, 0xac, 0xea},  # libmesh: 5 one-way, not reached by mesh_cases.py search
        "esp_mesh_insert_group_addr": {0x2e, 0x34, 0x110, 0x116},  # libmesh: (c) 2 NULL _log_write slot (ESP-IDF always sets it); 2 one-way, not reached by mesh_cases.py search
        "esp_mesh_lookup_route": {0x32, 0x38},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 1 one-way, not reached by mesh_cases.py search
        "esp_mesh_mcast_cover_node": {0x3e, 0x44, 0xa2, 0xa8, 0xfa, 0x100, 0x154, 0x15e, 0x17a, 0x1b2, 0x1ba, 0x1c6, 0x1e4, 0x1f6, 0x208, 0x20e, 0x254, 0x25c, 0x264, 0x26c, 0x274, 0x298, 0x2ac, 0x2f0, 0x2f8, 0x300, 0x308, 0x310, 0x34c, 0x352},  # libmesh: (c) 3 NULL _log_write slot (ESP-IDF always sets it); 21 never executed; 5 one-way, not reached by mesh_cases.py search; 1 reached only by out-of-domain cases (mesh_cases/excluded.json)
        "esp_mesh_monitor_nonassociated_children": {0x2c, 0x32, 0x92, 0x98, 0xb4, 0xd0, 0xd8, 0x128, 0x138, 0x142, 0x148, 0x18a, 0x19c, 0x1a8, 0x1ba, 0x1c2, 0x1d0, 0x1dc, 0x1e4, 0x226, 0x232, 0x23e, 0x244},  # libmesh: (c) 2 NULL _log_write slot (ESP-IDF always sets it); 18 never executed; 3 one-way, not reached by mesh_cases.py search
        "esp_mesh_nvs_init": {0x5e},  # libmesh: 1 one-way, not reached by mesh_cases.py search
        "esp_mesh_nvs_operate": {0x3e, 0x44, 0x10c, 0x112, 0x190, 0x198, 0x1dc, 0x1e4, 0x27c, 0x284, 0x2ec, 0x2f4, 0x320, 0x328},  # libmesh: (c) 7 NULL _log_write slot (ESP-IDF always sets it); 7 one-way, not reached by mesh_cases.py search
        "esp_mesh_nwk_redundant_route": {0x2a, 0x30, 0xec, 0xf2, 0x16c, 0x174},  # libmesh: (c) 3 NULL _log_write slot (ESP-IDF always sets it); 3 one-way, not reached by mesh_cases.py search
        "esp_mesh_operation_rxseqno": {0x50, 0x56, 0xd2, 0xd8, 0xea, 0x108, 0x10e, 0x14c, 0x15c, 0x16c, 0x18a, 0x18e, 0x194, 0x1c2, 0x1c6, 0x1ce, 0x1d2, 0x1fc, 0x220, 0x278, 0x27c, 0x28e, 0x29c, 0x29e, 0x2ac, 0x2c2, 0x2c8, 0x33a, 0x348, 0x354, 0x35a, 0x3d0, 0x3dc, 0x3e4},  # libmesh: (c) 3 NULL _log_write slot (ESP-IDF always sets it); 27 never executed; 4 one-way, not reached by mesh_cases.py search
        "esp_mesh_pack_multi_routing_table": {0x48, 0x4e, 0x9e, 0xaa, 0xbc, 0xc2, 0x1e4, 0x1ea, 0x2e2, 0x2ea},  # libmesh: (c) 3 NULL _log_write slot (ESP-IDF always sets it); 3 never executed; 4 one-way, not reached by mesh_cases.py search
        "esp_mesh_pm_rx_beacon_process": {0x132},  # libmesh: 1 one-way, not reached by mesh_cases.py search
        "esp_mesh_pm_tbtt_timeout_process": {0x1ac},  # libmesh: 1 one-way, not reached by mesh_cases.py search
        "esp_mesh_print_rxQ_waiting": {0x40, 0x46, 0xaa, 0xb0, 0x100, 0x106, 0x130, 0x136, 0x162, 0x182, 0x1ca, 0x1d2, 0x1f6},  # libmesh: (c) 5 NULL _log_write slot (ESP-IDF always sets it); 8 one-way, not reached by mesh_cases.py search
        "esp_mesh_print_txQ_waiting": {0x2e, 0x34},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 1 one-way, not reached by mesh_cases.py search
        "esp_mesh_process_bcast": {0x34, 0x3a, 0x8c, 0x92, 0xe2, 0xe8, 0xfe},  # libmesh: (c) 3 NULL _log_write slot (ESP-IDF always sets it); 4 one-way, not reached by mesh_cases.py search
        "esp_mesh_process_mcast": {0x2e, 0x34, 0x84, 0x8a, 0xda, 0xe0, 0xf6, 0x134, 0x13a},  # libmesh: (c) 3 NULL _log_write slot (ESP-IDF always sets it); 1 never executed; 5 one-way, not reached by mesh_cases.py search
        "esp_mesh_process_options": {0x38, 0x3e, 0x96, 0x9c, 0xec, 0xf2, 0x12e, 0x144, 0x180, 0x1ee, 0x1f6},  # libmesh: (c) 4 NULL _log_write slot (ESP-IDF always sets it); 7 one-way, not reached by mesh_cases.py search
        "esp_mesh_process_txupQ_pending": {0x32, 0x38, 0x8a, 0x90, 0xe0, 0xe6, 0x11e, 0x124, 0x1d8, 0x1e0, 0x258},  # libmesh: (c) 5 NULL _log_write slot (ESP-IDF always sets it); 6 one-way, not reached by mesh_cases.py search
        "esp_mesh_process_ucast": {0x44, 0x4a, 0xac, 0xb2, 0x104, 0x10a, 0x196, 0x1e4, 0x20e, 0x21a, 0x254, 0x25e, 0x316, 0x340, 0x34c, 0x386, 0x390, 0x3e8, 0x3f4, 0x3fc, 0x50c, 0x512, 0x54e, 0x566, 0x572, 0x57a, 0x5d6, 0x5e4, 0x5ec, 0x5f6, 0x602, 0x60a, 0x668, 0x6fa, 0x716, 0x720, 0x73c, 0x746, 0x760, 0x766, 0x864, 0x870, 0x878},  # libmesh: (c) 7 NULL _log_write slot (ESP-IDF always sets it); 9 never executed; 27 one-way, not reached by mesh_cases.py search
        "esp_mesh_ps_get_duties": {0x34, 0x88},  # libmesh: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "esp_mesh_push_to_ack_state_queue": {0x2c, 0x94},  # libmesh: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "esp_mesh_push_to_myself_queue": {0x34, 0x3a, 0x90, 0x96, 0xf4, 0xfa, 0x132, 0x138, 0x1c8, 0x214},  # libmesh: (c) 4 NULL _log_write slot (ESP-IDF always sets it); 6 one-way, not reached by mesh_cases.py search
        "esp_mesh_push_to_rx_queue": {0x2e, 0x9a},  # libmesh: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "esp_mesh_push_to_tcpip_queue": {0x3a, 0x40, 0xbc, 0xc2, 0xf8, 0xfe, 0x156, 0x15c, 0x244, 0x24a, 0x2c4, 0x2ca, 0x3b6},  # libmesh: (c) 6 NULL _log_write slot (ESP-IDF always sets it); 7 one-way, not reached by mesh_cases.py search
        "esp_mesh_push_to_tx_queue": {0x42, 0x48, 0xb8, 0xbe, 0x10e, 0x114, 0x15c, 0x1aa, 0x1be, 0x210, 0x218, 0x260, 0x266, 0x2b4, 0x2f2, 0x32c, 0x334, 0x38e, 0x396, 0x482, 0x498, 0x4a2, 0x4ac, 0x4ba, 0x4c4, 0x4ce, 0x55e},  # libmesh: (c) 7 NULL _log_write slot (ESP-IDF always sets it); 19 one-way, not reached by mesh_cases.py search; 1 reached only by out-of-domain cases (mesh_cases/excluded.json)
        "esp_mesh_push_to_wnd_queue": {0x28, 0x2e, 0x96, 0x9c, 0xda, 0xe0, 0xf0},  # libmesh: (c) 3 NULL _log_write slot (ESP-IDF always sets it); 4 one-way, not reached by mesh_cases.py search
        "esp_mesh_push_to_xmit_state_queue": {0x2c, 0x96},  # libmesh: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "esp_mesh_recv": {0x36, 0x90, 0xd8, 0x12c, 0x160},  # libmesh: 5 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "esp_mesh_recv_toDS": {0x30, 0x36, 0x8c, 0x92, 0xd6, 0xdc, 0x10c, 0x118, 0x12a, 0x130, 0x140, 0x14c, 0x15e, 0x166, 0x178, 0x184, 0x196, 0x19e},  # libmesh: (c) 3 NULL _log_write slot (ESP-IDF always sets it); 9 never executed; 6 one-way, not reached by mesh_cases.py search
        "esp_mesh_recv_xon": {0x30, 0x36, 0x86, 0x8c, 0xde, 0xe4, 0x10a, 0x13a, 0x148},  # libmesh: (c) 3 NULL _log_write slot (ESP-IDF always sets it); 5 one-way, not reached by mesh_cases.py search; 1 reached only by out-of-domain cases (mesh_cases/excluded.json)
        "esp_mesh_refresh_routing_table": {0x54, 0x5a, 0x1fc, 0x25a, 0x260, 0x448, 0x44e, 0x552, 0x558, 0x58e, 0x594},  # libmesh: (c) 5 NULL _log_write slot (ESP-IDF always sets it); 6 one-way, not reached by mesh_cases.py search
        "esp_mesh_remove_nonassociated_children": {0x34, 0x3a, 0xa0, 0xa6, 0xde, 0xf6, 0xfc, 0x176, 0x184, 0x1a2},  # libmesh: (c) 3 NULL _log_write slot (ESP-IDF always sets it); 7 one-way, not reached by mesh_cases.py search
        "esp_mesh_rx_task_init": {0x7a},  # libmesh: 1 one-way, not reached by mesh_cases.py search
        "esp_mesh_scan_done_get_channel": {0x5a, 0x60, 0xe8, 0xee, 0x16c, 0x172, 0x270, 0x27a, 0x282, 0x324, 0x32c, 0x44e, 0x456, 0x4f2, 0x4fa, 0x58a, 0x594, 0x676, 0x67c, 0x694, 0x746, 0x778},  # libmesh: (c) 9 NULL _log_write slot (ESP-IDF always sets it); 2 never executed; 11 one-way, not reached by mesh_cases.py search
        "esp_mesh_send": {0x42, 0x48, 0xb6, 0xb8, 0xc2, 0xe6, 0x114, 0x11e, 0x152, 0x178, 0x182, 0x21a, 0x256, 0x27e, 0x2c6, 0x2e4, 0x372, 0x3a6, 0x3e2, 0x3fc, 0x406, 0x42e, 0x482, 0x4a2, 0x4a8, 0x4ae, 0x4b4, 0x4c2, 0x4d0, 0x4d8, 0x518, 0x538, 0x540, 0x548, 0x57a, 0x582, 0x58a, 0x5b4, 0x5bc, 0x5c4, 0x5ee, 0x5f6, 0x5fe, 0x626, 0x62e, 0x634},  # libmesh: (c) 2 NULL _log_write slot (ESP-IDF always sets it); 17 never executed; 27 one-way, not reached by mesh_cases.py search
        "esp_mesh_send_block_event": {0x32, 0x38, 0x8c, 0x92, 0xee, 0xf4, 0x12e, 0x134, 0x144, 0x15c, 0x16e, 0x176, 0x1a6, 0x1b2, 0x1ba},  # libmesh: (c) 5 NULL _log_write slot (ESP-IDF always sets it); 7 one-way, not reached by mesh_cases.py search; 3 reached only by out-of-domain cases (mesh_cases/excluded.json)
        "esp_mesh_send_block_init": {0x6c},  # libmesh: 1 one-way, not reached by mesh_cases.py search
        "esp_mesh_send_block_start": {0x2e, 0x34, 0x80, 0x86, 0xd0, 0xd6, 0xee, 0xf6, 0x104, 0x10c, 0x130, 0x150, 0x15c, 0x168, 0x16e, 0x1b4, 0x1c0, 0x1cc, 0x1d4},  # libmesh: (c) 3 NULL _log_write slot (ESP-IDF always sets it); 11 never executed; 5 one-way, not reached by mesh_cases.py search
        "esp_mesh_send_mgmt": {0x42, 0x48, 0x120, 0x12e, 0x148, 0x166, 0x1ae, 0x1f4, 0x22e, 0x28a},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 7 never executed; 2 one-way, not reached by mesh_cases.py search
        "esp_mesh_send_rtable_ack": {0x32, 0x38, 0xc0, 0xc6, 0x168, 0x1e4, 0x1ec},  # libmesh: (c) 3 NULL _log_write slot (ESP-IDF always sets it); 4 one-way, not reached by mesh_cases.py search
        "esp_mesh_send_rtable_request": {0x2c},  # libmesh: 1 one-way, reviewed infeasible (tools/infeasible_sites.json)
        "esp_mesh_send_xon": {0x44, 0x4a, 0xae, 0xb4, 0x18c, 0x298, 0x2a6, 0x2b2, 0x2b8, 0x33c, 0x342, 0x368, 0x374, 0x48e, 0x4b0, 0x4b6, 0x556, 0x55c, 0x60e, 0x618, 0x61e},  # libmesh: (c) 6 NULL _log_write slot (ESP-IDF always sets it); 3 never executed; 12 one-way, not reached by mesh_cases.py search
        "esp_mesh_set_ap_connections": {0x40, 0x46},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 1 one-way, not reached by mesh_cases.py search
        "esp_mesh_set_ap_password": {0x2c, 0xca},  # libmesh: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "esp_mesh_set_attempts": {0x2c},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 0x26 reached both ways (class A entry withdrawn 2026-12-22, esp_wifi_init window)
        "esp_mesh_set_capacity_num": {0x34},  # libmesh: 1 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "esp_mesh_set_config": {0x3c, 0x42, 0x9a, 0xac, 0xb2, 0x130, 0x13c, 0x142, 0x178, 0x184, 0x18a, 0x1da, 0x1e6, 0x1ee, 0x228, 0x234, 0x23c, 0x2bc, 0x398, 0x4be},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 38 never executed; 2 one-way, not reached by mesh_cases.py search
        "esp_mesh_set_id": {0x34, 0x88},  # libmesh: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "esp_mesh_set_ie_crypto_funcs": {0x36, 0xb8, 0xbe},  # libmesh: 3 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "esp_mesh_set_ie_crypto_key": {0x38, 0x92, 0x160, 0x168},  # libmesh: 4 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "esp_mesh_set_non_mesh_connections": {0x46},  # libmesh: 1 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "esp_mesh_set_parent": {0x38, 0x96, 0xd8},  # libmesh: 3 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "esp_mesh_set_router": {0x26, 0x2c},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 1 one-way, not reached by mesh_cases.py search
        "esp_mesh_set_switch_parent_paras": {0x2c, 0xa6, 0xc4},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 2 one-way, not reached by mesh_cases.py search; 0x26 reached both ways (class A entry withdrawn 2026-12-22, esp_wifi_init window)
        "esp_mesh_set_type": {0x34},  # libmesh: 1 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "esp_mesh_start": {0x30, 0x36, 0x8e, 0x94, 0x138, 0x188, 0x1a0, 0x1e0},  # libmesh: (c) 2 NULL _log_write slot (ESP-IDF always sets it); 6 one-way, not reached by mesh_cases.py search
        "esp_mesh_stop": {0x3e, 0x44, 0xae, 0xb4, 0x138, 0x140, 0x158, 0x15e, 0x19a, 0x1a0, 0x1dc, 0x1e2, 0x21e, 0x224, 0x260, 0x266, 0x2aa, 0x2b0, 0x320, 0x326, 0x396, 0x39c, 0x3f2, 0x3f8, 0x466, 0x46c, 0x4b8, 0x4be, 0x548, 0x54e, 0x66a, 0x6bc, 0x6c2, 0x6fe, 0x726, 0x730},  # libmesh: (c) 17 NULL _log_write slot (ESP-IDF always sets it); 19 one-way, not reached by mesh_cases.py search
        "esp_mesh_switch_channel": {0x44, 0x9e},  # libmesh: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "esp_mesh_tx_task_init": {0x124, 0x1ea, 0x204},  # libmesh: 3 one-way, not reached (c3-snowball-08 callee-return cases reach the rest)
        "esp_mesh_tx_tid_flush": {0x36, 0x50, 0x5c, 0x62, 0xd6, 0xde, 0xe4, 0x142, 0x14a, 0x150, 0x1d2, 0x1da},  # libmesh: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08); 7 never executed; 3 one-way, not reached (c3-snowball-08 callee-return cases reach the rest)
        "esp_mesh_txupQ_pending": {0x48, 0x4e, 0xc2, 0xc8, 0x120, 0x12a, 0x136, 0x13c, 0x1d0, 0x22a, 0x230, 0x272, 0x27a, 0x286, 0x28c, 0x2da, 0x310, 0x3e0, 0x408, 0x442, 0x44a, 0x4d6, 0x4dc, 0x5cc, 0x5d6, 0x5e2, 0x5ea, 0x6ca, 0x6d0, 0x748, 0x754, 0x75e, 0x792, 0x866, 0x884, 0x8d8, 0x8e0, 0x91e, 0x9c2, 0x9ca, 0x9d2, 0xa38, 0xa3e, 0xb74, 0xb88, 0xb8e},  # libmesh: (c) 16 NULL _log_write slot (ESP-IDF always sets it); 2 never executed; 28 one-way, not reached by mesh_cases.py search
        "esp_mesh_txupQ_pending_insert_child": {0x26, 0x2c, 0x84},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 2 one-way, not reached by mesh_cases.py search
        "esp_mesh_wifi_recv_cb": {0xa0, 0xa6, 0x13c, 0x186, 0x18c, 0x1b6, 0x1ce, 0x1fa, 0x204, 0x280, 0x28c, 0x29a, 0x2b4, 0x2c4, 0x348, 0x3ee, 0x400, 0x406, 0x492, 0x4ac, 0x4b8, 0x4c0, 0x4f2, 0x4fc, 0x502, 0x56c, 0x574, 0x62e, 0x636, 0x644, 0x64c, 0x652},  # libmesh: (c) 7 NULL _log_write slot (ESP-IDF always sets it); 4 never executed; 21 one-way, not reached by mesh_cases.py search
        "mesh_add_option": {0x30, 0x36, 0x7c, 0x88, 0x9a, 0xa0, 0xb6, 0xbe, 0xd0},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 3 never executed; 5 one-way, not reached by mesh_cases.py search
        "mesh_check_tid_mbox_full": {0xbe, 0xd2, 0xe0, 0xee, 0xf8, 0x102, 0x110, 0x11a, 0x126, 0x134, 0x13c, 0x142, 0x152, 0x1d2},  # libmesh: 13 never executed; 1 reached only by out-of-domain cases (mesh_cases/excluded.json)
        "mesh_encrypt_ie_plain_key": {0x28, 0x2e, 0x88, 0x8e, 0xea},  # libmesh: (c) 2 NULL _log_write slot (ESP-IDF always sets it); 3 one-way, not reached by mesh_cases.py search
        "mesh_fill_rmv_sub_child": {0x5c, 0x62, 0xec, 0xf2, 0x1c0, 0x1c8, 0x26a, 0x272},  # libmesh: (c) 4 NULL _log_write slot (ESP-IDF always sets it); 4 one-way, not reached by mesh_cases.py search
        "mesh_flush_txQ": {0x58, 0x80, 0x8e},  # libmesh: 2 never executed; 1 one-way, not reached by mesh_cases.py search
        "mesh_flush_upstream_packets": {0x34, 0x3a},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 1 one-way, not reached by mesh_cases.py search
        "mesh_get_subnet_nodes_list": {0x2e, 0x34, 0x7e, 0x84},  # libmesh: (c) 2 NULL _log_write slot (ESP-IDF always sets it); 2 one-way, not reached by mesh_cases.py search
        "mesh_get_subnet_nodes_num": {0x2a, 0x30, 0x7a, 0x80},  # libmesh: (c) 2 NULL _log_write slot (ESP-IDF always sets it); 2 one-way, not reached by mesh_cases.py search
        "mesh_get_tx_pending": {0x28, 0x2e, 0x94, 0x9a, 0xca, 0xd0, 0x100, 0x106, 0x136, 0x13c, 0x16c, 0x174},  # libmesh: (c) 6 NULL _log_write slot (ESP-IDF always sets it); 6 one-way, not reached by mesh_cases.py search
        "mesh_malloc_rmv_announcement": {0x58},  # libmesh: 1 one-way, reviewed infeasible (tools/infeasible_sites.json)
        "mesh_nwk_io_process": {0x2c, 0xba},  # libmesh: 2 one-way, reviewed infeasible (tools/infeasible_sites.json)
        "mesh_nwk_process_allow_switch": {0x5e, 0x64, 0xe0, 0xe6},  # libmesh: (c) 2 NULL _log_write slot (ESP-IDF always sets it); 2 one-way, not reached by mesh_cases.py search
        "mesh_nwk_process_look_for_network": {0x72, 0x78, 0x120, 0x126, 0x1b0, 0x1b6, 0x21e, 0x224, 0x33a, 0x340},  # libmesh: (c) 5 NULL _log_write slot (ESP-IDF always sets it); 5 one-way, not reached by mesh_cases.py search
        "mesh_nwk_process_reselect": {0x3c, 0x42, 0xce, 0xd4, 0x122, 0x128, 0x1b0, 0x1b6, 0x22c, 0x232},  # libmesh: (c) 5 NULL _log_write slot (ESP-IDF always sets it); 5 one-way, not reached by mesh_cases.py search
        "mesh_parse_option": {0x26, 0x2c, 0x66, 0x72, 0x84, 0x8a, 0x9e, 0xbc, 0xfc, 0x114, 0x118},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 3 never executed; 7 one-way, not reached by mesh_cases.py search
        "mesh_print_txQ_waiting": {0x30, 0x36},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 1 one-way, not reached by mesh_cases.py search
        "mesh_process_mcast_cover_node": {0x42, 0x48, 0xa8, 0xae, 0x102, 0x108, 0x2b6, 0x2d0, 0x328, 0x39a, 0x3b0, 0x3ce, 0x428},  # libmesh: (c) 3 NULL _log_write slot (ESP-IDF always sets it); 2 never executed; 8 one-way, not reached by mesh_cases.py search
        "mesh_process_mgmt_announce": {0x4c, 0x52, 0xc0, 0xc6, 0x110, 0x116, 0x18a, 0x190, 0x20e, 0x21a, 0x220, 0x2b8, 0x312, 0x322, 0x32e, 0x336, 0x33a, 0x35e, 0x38a, 0x392},  # libmesh: (c) 5 NULL _log_write slot (ESP-IDF always sets it); 9 never executed; 6 one-way, not reached by mesh_cases.py search
        "mesh_process_mgmt_root_switch": {0x2e, 0x34, 0x80, 0x86, 0xd6, 0xdc},  # libmesh: (c) 3 NULL _log_write slot (ESP-IDF always sets it); 3 one-way, not reached by mesh_cases.py search
        "mesh_process_mgmt_root_waive": {0x2e, 0x34, 0x80, 0x86, 0xd6, 0xdc, 0x14e, 0x154, 0x1b2, 0x1b8},  # libmesh: (c) 5 NULL _log_write slot (ESP-IDF always sets it); 5 one-way, not reached by mesh_cases.py search
        "mesh_process_mgmt_routing_table": {0x40, 0x46, 0x9e, 0xa4, 0x106, 0x10c, 0x1b6, 0x1be, 0x1fc, 0x202, 0x280, 0x286, 0x374, 0x37a, 0x3b2, 0x3b8},  # libmesh: (c) 8 NULL _log_write slot (ESP-IDF always sets it); 8 one-way, not reached by mesh_cases.py search
        "mesh_ps_tx": {0xb0, 0xb6, 0xea, 0xec, 0xfa, 0x110, 0x118, 0x11e},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 5 never executed; 2 one-way, not reached by mesh_cases.py search
        "mesh_recv": {0x5e, 0x64, 0x180, 0x18e, 0x194, 0x1a4, 0x1ac, 0x1b4, 0x224, 0x24a, 0x290, 0x2ba, 0x2ce, 0x2da, 0x2e6, 0x306, 0x31c, 0x32c, 0x34a, 0x35c, 0x388, 0x396},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 18 never executed; 3 one-way, not reached by mesh_cases.py search
        "mesh_recv_add_option": {0x34, 0x3a, 0x88, 0xac, 0xfa, 0x10c, 0x112, 0x12a, 0x13a, 0x158, 0x176},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 6 never executed; 4 one-way, not reached by mesh_cases.py search
        "mesh_recv_process_flag": {0x26, 0x2c, 0x86, 0x8c, 0x9c, 0xa8, 0xba, 0xc0, 0xd8, 0xe6},  # libmesh: (c) 2 NULL _log_write slot (ESP-IDF always sets it); 3 never executed; 5 one-way, not reached by mesh_cases.py search
        "mesh_remove_myself_from_forwarding": {0x36, 0x3c, 0x92, 0x98, 0xe8, 0xee, 0x126},  # libmesh: (c) 3 NULL _log_write slot (ESP-IDF always sets it); 4 one-way, not reached by mesh_cases.py search
        "mesh_rx_task_deinit": {0x76},  # libmesh: 1 one-way, not reached by mesh_cases.py search
        "mesh_rx_task_main": {0x62, 0x68, 0x6e, 0x74, 0xd6, 0xde, 0xe4, 0xfa, 0x126, 0x12c, 0x132, 0x15e, 0x164, 0x16a, 0x1fe, 0x204, 0x23c, 0x242, 0x248},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 14 never executed; 4 one-way, not reached by mesh_cases.py search
        "mesh_send_block_deinit": {0x74},  # libmesh: 1 one-way, not reached by mesh_cases.py search
        "mesh_send_block_main": {0x68, 0x6c, 0x72, 0x78, 0xee, 0xf2, 0x106, 0x10c, 0x168, 0x170, 0x18a, 0x198, 0x1a0, 0x1a6, 0x202, 0x220, 0x232, 0x23e, 0x246, 0x24c, 0x27a, 0x280, 0x2ba, 0x2d2, 0x2d6, 0x2ec, 0x2f8, 0x300, 0x306, 0x334, 0x33a, 0x35c, 0x368, 0x36e, 0x374, 0x3b4, 0x3b8, 0x3dc, 0x3e4, 0x3ea, 0x44a, 0x452, 0x458, 0x4b6, 0x4be, 0x4c6},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 42 never executed; 3 one-way, not reached by mesh_cases.py search
        "mesh_send_process_flag": {0x26, 0x2c, 0x88, 0x8e},  # libmesh: (c) 2 NULL _log_write slot (ESP-IDF always sets it); 2 one-way, not reached by mesh_cases.py search
        "mesh_send_process_topo": {0x4a},  # libmesh: 1 one-way, not reached by mesh_cases.py search
        "mesh_set_id": {0x2c},  # libmesh: 1 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "mesh_set_io_process": {0x2e},  # libmesh: 1 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "mesh_set_parent": {0x74, 0x7a, 0xea, 0xf0, 0x13e, 0x146, 0x180, 0x1ac, 0x1b4, 0x1fc, 0x20a, 0x216, 0x21e, 0x24e, 0x274, 0x280, 0x288, 0x2cc, 0x2d4, 0x304, 0x308, 0x330, 0x33c, 0x344, 0x3b0, 0x3d0, 0x3dc, 0x3e4, 0x41c, 0x42c, 0x432, 0x436, 0x43c, 0x466, 0x50c, 0x56c, 0x600, 0x602},  # libmesh: (c) 9 NULL _log_write slot (ESP-IDF always sets it); 5 never executed; 24 one-way, not reached by mesh_cases.py search
        "mesh_set_router": {0x38, 0xc6, 0x14e},  # libmesh: 3 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "mesh_set_self_organized": {0x8c, 0x92},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 1 one-way, not reached by mesh_cases.py search
        "mesh_set_type": {0x34, 0x62, 0xb6, 0x1d4, 0x248, 0x254},  # libmesh: (c) 3 NULL _log_write slot (ESP-IDF always sets it); 3 one-way, not reached by mesh_cases.py search
        "mesh_stop_recv": {0x3e, 0x44, 0xe8, 0xee, 0x17a, 0x182, 0x188, 0x1c6, 0x1cc},  # libmesh: (c) 4 NULL _log_write slot (ESP-IDF always sets it); 5 one-way, not reached by mesh_cases.py search
        "mesh_timer_do_process": {0x26, 0x2c, 0xc6, 0xd6, 0xe2, 0xe8},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 3 never executed; 2 one-way, not reached by mesh_cases.py search
        "mesh_topo_get_ttl": {0x54, 0x9a},  # libmesh: 2 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08)
        "mesh_tx_cb": {0xb6},  # libmesh: 1 one-way, not reached by mesh_cases.py search
        "mesh_tx_task_deinit": {0x86, 0x96},  # libmesh: 1 never executed; 1 one-way, not reached by mesh_cases.py search
        "mesh_tx_task_main": {0x80, 0x8c, 0xaa, 0xb8, 0xce, 0xd6, 0xdc, 0x114, 0x120, 0x134, 0x13c, 0x142, 0x180, 0x1a4, 0x1aa, 0x1de, 0x1e4, 0x25a, 0x262, 0x268, 0x270, 0x278, 0x2aa, 0x2ba, 0x2d4, 0x2ee, 0x2f8, 0x302, 0x30e, 0x31c, 0x326, 0x332, 0x342, 0x34c, 0x356, 0x35e, 0x362, 0x370, 0x37a, 0x386, 0x394, 0x39e, 0x3a8, 0x3b6, 0x3fc, 0x42c, 0x440, 0x446, 0x478, 0x47e, 0x4b2, 0x4c2, 0x4f4, 0x508, 0x544, 0x54a, 0x552, 0x55a, 0x598, 0x5a0, 0x5a8, 0x5cc, 0x5f0, 0x62c, 0x63a, 0x648, 0x652, 0x65c, 0x66c, 0x676, 0x688, 0x694, 0x69e, 0x6a2, 0x6b0, 0x6ba, 0x6c6, 0x6d4, 0x6e0, 0x6e8, 0x71a, 0x720, 0x726, 0x762, 0x76c, 0x770, 0x77c, 0x788, 0x790, 0x7a0, 0x7aa, 0x7d0, 0x7d8, 0x7fc, 0x802, 0x80e, 0x81c, 0x826, 0x830, 0x83e, 0x848, 0x852, 0x864, 0x876, 0x880, 0x88a, 0x892, 0x89c, 0x8a4, 0x8ac, 0x8c8, 0x8d6, 0x944, 0x94a, 0x95a, 0x964, 0x96e, 0x97e, 0x988, 0x992, 0x9da, 0x9e2, 0x9ec, 0xa1e, 0xa24},  # libmesh: (c) 2 NULL _log_write slot (ESP-IDF always sets it); 120 never executed; 3 one-way, not reached by mesh_cases.py search
        "mesh_tx_tid_stop": {0x7e, 0x84, 0xcc, 0x12a, 0x138, 0x19e, 0x1a4, 0x1d4, 0x1f2},  # libmesh: (c) 2 NULL _log_write slot (ESP-IDF always sets it); 7 one-way, not reached by mesh_cases.py search
        "mesh_update_route_table": {0x46, 0x4c, 0xa2, 0xa8, 0xac, 0xda, 0xea, 0x11c, 0x128, 0x134, 0x13a, 0x15e, 0x19c, 0x1a6, 0x1de, 0x1ea, 0x218, 0x238, 0x282, 0x2a8, 0x2b4, 0x2c0, 0x2c6, 0x2ce, 0x2e8, 0x326, 0x36a},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 22 never executed; 4 one-way, not reached by mesh_cases.py search
        "mesh_wifi_event_init": {0x48, 0xb0, 0xb6},  # libmesh: 1 one-way ESP_LOG guards (OS adapter / _log_write NULL), reviewed infeasible (infeasible-review-05, tools/infeasible_sites.json; evidence/c3-snowball-08); 2 one-way, not reached (c3-snowball-08 callee-return cases reach the rest)
        "mesh_xon_deliver_packet": {0x26, 0x2c, 0x8c, 0x92, 0x11c, 0x122, 0x18c, 0x192},  # libmesh: (c) 4 NULL _log_write slot (ESP-IDF always sets it); 4 one-way, not reached by mesh_cases.py search
        "mesh_xon_flush_packets": {0x6c, 0x70, 0x78, 0x7e, 0x94, 0xc6, 0xcc, 0xd4, 0xda, 0xe0, 0x19e, 0x1d2, 0x1dc, 0x22e, 0x236, 0x270, 0x278, 0x280},  # libmesh: (c) 1 NULL _log_write slot (ESP-IDF always sets it); 13 never executed; 4 one-way, not reached by mesh_cases.py search
        "mesh_xon_process_disconnected": {0x36, 0x3c, 0xaa, 0xb0, 0xe8, 0xee, 0x122, 0x128, 0x276, 0x27c, 0x2d4, 0x2da},  # libmesh: (c) 6 NULL _log_write slot (ESP-IDF always sets it); 6 one-way, not reached by mesh_cases.py search
        "mesh_xon_process_expired": {0x2e, 0x92},  # libmesh: (c) 2 NULL _log_write slot (ESP-IDF always sets it)
        # mesh_xon_task_main one-way sites: 0x232/0x236 (ctx or ctx->buf NULL) and the log
        # branches under them log, discard, then load through the NULL buffer at 0x264 (a
        # fault); 0x12a, 0x190, 0x1ca, 0x2d0, 0x30c, 0x3f6, 0x580, 0x620, 0x628, 0x7c4, 0x8e4
        # and 0xc4 test g_osi_funcs_p, the registered adapter, for NULL; 0x760 re-reads
        # g_log_level after the log call that required it > 2; 0x71c re-reads the frame's
        # bit 24 after the 10 ms delay, and nothing else writes the task-owned frame; 0xa5e:
        # on the raw-TX path reason is still 9 (set at 0x7a; only esp_mesh_best_effort_tx
        # writes it), so reason == 1 cannot follow.
        "mesh_xon_task_main": {0xc4, 0xca, 0x12a, 0x130, 0x190, 0x196, 0x1ca, 0x1d0, 0x232, 0x236, 0x23e, 0x246, 0x2d0, 0x2d6, 0x30c, 0x312, 0x34a, 0x35a, 0x390, 0x3a4, 0x3f6, 0x3fe, 0x580, 0x588, 0x620, 0x628, 0x71c, 0x724, 0x760, 0x76a, 0x7c4, 0x7ca, 0x8e4, 0x8ea, 0xa5e},  # libmesh: (c) 10 NULL _log_write slot (ESP-IDF always sets it); 10 never executed; 15 one-way, not reached by mesh_cases.py search
        "tx_task_main": {0xa6, 0xb6, 0xc4, 0xd2, 0xe0, 0xee, 0xfa, 0x146, 0x170, 0x178, 0x186, 0x18c, 0x21a, 0x238},  # libmesh: 10 never executed; 4 one-way, not reached by mesh_cases.py search
        "xon_task_main": {0x82, 0xa2, 0xd0, 0xe6, 0xee, 0xfa, 0x100, 0x152, 0x15c, 0x164, 0x16c, 0x180, 0x1a8},  # libmesh: 10 never executed; 3 one-way, not reached by mesh_cases.py search
        "r_ke_free": {0x18, 0xa2, 0xa6, 0xb0, 0xec, 0xee, 0x18c},  # libbtdm_app: (a) assert/hang exit 0x18, 0xb0, 0xee, 0x18c; 1 never executed; 2 one-way, not reached by case_search.py search
        "hci_acl_data_handler": {0xf8},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "lld_acl_rx_ind_handler_hack": {0x138},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_ke_flush": {0x1c, 0x2e, 0x40},  # libbtdm_app: 3 one-way, not reached by case_search.py search
        "r_vhci_send_to_host": {0x4, 0xe, 0x30, 0x3a},  # libbtdm_app: 2 never executed; 2 one-way, not reached by case_search.py search
        "r_ke_task_saved_update": {0x36},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_lld_per_adv_ext_pkt_prepare": {0xba},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_lld_sync_process_pkt_rx": {0x34, 0x50},  # libbtdm_app: 1 never executed; 1 one-way, not reached by case_search.py search
        "r_lld_test_rx_isr": {0x20},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_aes_cmac_continue": {0x10a},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_aes_k2_continue": {0x86, 0x160},  # libbtdm_app: 1 never executed; 1 one-way, not reached by case_search.py search
        "r_co_util_read_array_size": {0x8},  # libbtdm_app: (a) assert/hang exit 0x8
        "r_co_list_extract": {0x14, 0x5c, 0x7a},  # libbtdm_app: (a) assert/hang exit 0x14, 0x5c, 0x7a
        "r_co_list_extract_after": {0x10, 0x2a, 0x46, 0x4c},  # libbtdm_app: (a) assert/hang exit 0x10, 0x2a; 1 never executed; 1 one-way, not reached by case_search.py search
        "r_co_list_merge": {0x30},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_co_list_push_back": {0xc, 0x2a},  # libbtdm_app: (a) assert/hang exit 0xc; 1 one-way, not reached by case_search.py search
        "r_co_list_push_back_sublist": {0x2c, 0x4a},  # libbtdm_app: (a) assert/hang exit 0x2c; 1 one-way, not reached by case_search.py search
        "r_ke_queue_insert": {0x20, 0x2e},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "hci_le_rd_rem_feats_cmd_handler": {0x6a, 0x72},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "hci_le_set_data_len_cmd_handler": {0x70, 0x76, 0xb0, 0xb8},  # libbtdm_app: 1 never executed; 3 one-way, not reached by case_search.py search
        "r_bt_rma_apply_rule_cs_fmt": {0x16, 0x3a, 0x4a, 0x4e, 0x5e},  # libbtdm_app: 4 never executed; 1 one-way, not reached by case_search.py search
        "r_co_list_insert_after": {0x10},  # libbtdm_app: (a) assert/hang exit 0x10
        "r_ke_check_malloc": {0xc4},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_ke_event_schedule": {0x2a, 0x52, 0x70},  # libbtdm_app: 2 never executed; 1 one-way, not reached by case_search.py search
        "r_ke_malloc": {0xb0, 0xd2, 0xec},  # libbtdm_app: (a) assert/hang exit 0xb0; 2 one-way, not reached by case_search.py search
        "r_ke_queue_extract": {0x24},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_ke_task_handler_get_overwrite": {0x3e},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_ke_timer_schedule": {0x3c, 0x56},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "r_lld_per_adv_chain_construct": {0x1c8},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_rw_crypto_aes_init": {0x28},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_rw_crypto_aes_result_handler": {0x78},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_sch_alarm_set": {0x38},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_sch_alarm_timer_isr": {0x48, 0x58},  # libbtdm_app: 1 never executed; 1 one-way, not reached by case_search.py search
        "r_sch_plan_offset_max_calc": {0xa2},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_co_util_pack": {0x30, 0xd2, 0xf0, 0x140, 0x162, 0x1ec, 0x24c},  # libbtdm_app: (a) assert/hang exit 0x30; 1 never executed; 5 one-way, not reached by case_search.py search
        "r_h4tl_out_of_sync_check": {0x26, 0x56},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "r_llc_llcp_trans_timer_set": {0x4e},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_llc_rem_dl_upd_proc": {0xd2, 0x1f6},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "r_sch_slice_init": {0x8, 0x60},  # libbtdm_app: 1 never executed; 1 one-way, not reached by case_search.py search
        "API_vhci_host_check_send_available": {0xe},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "API_vhci_host_send_packet": {0x16, 0x5e},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "btdm_osi_funcs_register": {0x72},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "f_hci_le_create_con_cancel_cmd_handler": {0x88, 0xd6, 0xda},  # libbtdm_app: 3 one-way, not reached by case_search.py search
        "f_hci_le_create_con_cmd_handler": {0x402},  # libbtdm_app: (a) assert/hang exit 0x402
        "f_hci_le_ext_create_con_cmd_handler": {0x1d4, 0x33c, 0x424},  # libbtdm_app: (a) assert/hang exit 0x1d4, 0x424; 1 one-way, not reached by case_search.py search
        "ll_length_rsp_handler": {0x50, 0x6a, 0x7c, 0x8e, 0xa0},  # libbtdm_app: 4 never executed; 1 one-way, not reached by case_search.py search
        "llc_op_ch_map_upd_ind_handler": {0x66},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "llc_op_disconnect_ind_handler": {0x6e, 0x92},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "llc_op_ver_exch_ind_handler": {0x98},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "llc_stopped_ind_handler": {0x22},  # libbtdm_app: (a) assert/hang exit 0x22
        "lld_disc_ind_handler": {0x26},  # libbtdm_app: (a) assert/hang exit 0x26
        "lld_init_end_ind_handler": {0x2e6},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "lld_init_end_ind_pre_handler": {0x62, 0x66},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "r_ble_util_buf_acl_tx_alloc": {0x9e},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_ble_util_buf_rx_alloc": {0x4c},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_ble_util_buf_rx_alloc_in_isr": {0x4c},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_ble_util_buf_rx_free": {0x52},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_bt_rma_get_ant_by_act": {0x3a, 0x50},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "r_btdm_task_post_from_isr_impl": {0x4e, 0x88},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "r_cali_phase_match_p": {0x86, 0xe0, 0xf8, 0x102, 0x110},  # libbtdm_app: 5 one-way, not reached by case_search.py search
        "r_co_list_extract_sublist": {0x10, 0x2a},  # libbtdm_app: (a) assert/hang exit 0x10, 0x2a
        "r_co_list_push_front": {0xc},  # libbtdm_app: (a) assert/hang exit 0xc
        "r_co_util_unpack": {0xf2},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_emi_em_base_init": {0x476, 0x488, 0x49e, 0x4ca},  # libbtdm_app: 3 never executed; 1 one-way, not reached by case_search.py search
        "r_h4tl_acl_hdr_rx_evt_handler": {0x7c},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_h4tl_cmd_hdr_rx_evt_handler": {0x9a},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_h4tl_eif_register": {0x6e},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_h4tl_rx_done": {0xda, 0x12a, 0x160},  # libbtdm_app: 2 never executed; 1 one-way, not reached by case_search.py search
        "r_h4tl_tx_evt_handler": {0x3c, 0x40, 0x4e, 0x64},  # libbtdm_app: 3 never executed; 1 one-way, not reached by case_search.py search
        "r_h4tl_write": {0x56},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_ke_msg_alloc": {0x2c},  # libbtdm_app: (a) assert/hang exit 0x2c
        "r_ke_state_get": {0x14, 0x76, 0x8e, 0x96},  # libbtdm_app: (a) assert/hang exit 0x14, 0x8e, 0x96; 1 never executed
        "r_ke_state_set": {0x18, 0x76, 0x9c, 0xa8, 0xb2, 0xd2},  # libbtdm_app: (a) assert/hang exit 0x18, 0x9c, 0xa8, 0xb2; 1 never executed; 1 one-way, not reached by case_search.py search
        "r_ke_task_handler_get": {0x16, 0x46, 0x4c, 0x52, 0x84},  # libbtdm_app: (a) assert/hang exit 0x16, 0x4c; 1 never executed; 2 one-way, not reached by case_search.py search
        "r_ke_task_schedule_hack": {0x4a, 0xae, 0x126, 0x12a, 0x12e, 0x132},  # libbtdm_app: 5 never executed; 1 one-way, not reached by case_search.py search
        "r_ke_timer_clear": {0x46, 0x4c},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "r_ke_timer_set": {0x86},  # libbtdm_app: (a) assert/hang exit 0x86
        "r_llc_disconnect_proc_continue": {0x44, 0x48},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "r_llc_hci_command_handler_hack": {0x42},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_llc_le_ping_set": {0x6c},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_llc_loc_ch_map_proc_continue_hack": {0x136},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_llc_loc_dl_upd_proc_continue": {0x14a},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_llc_loc_feats_exch_proc_continue": {0x7e},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_llc_rem_ch_map_proc_continue": {0x52, 0x58, 0xb6},  # libbtdm_app: 1 never executed; 2 one-way, not reached by case_search.py search
        "r_llc_start": {0xf2, 0x28e},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "r_llc_ver_exch_loc_proc_continue": {0x7c},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_lld_per_adv_dynamic_pti_process": {0x88, 0xe4, 0x138, 0x186, 0x1be, 0x228, 0x2a8, 0x306},  # libbtdm_app: (a) assert/hang exit 0x88, 0xe4, 0x138, 0x186, 0x1be, 0x228, 0x2a8, 0x306
        "r_lld_per_adv_evt_start_cbk": {0xbc, 0x11a},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "r_lld_per_adv_frm_isr": {0x6a, 0x164, 0x180, 0x1ec, 0x2a6, 0x2b2},  # libbtdm_app: 4 never executed; 2 one-way, not reached by case_search.py search
        "r_lld_per_adv_start": {0x1bc},  # libbtdm_app: (a) assert/hang exit 0x1bc
        "r_lld_sync_evt_start_cbk": {0x86, 0xe4},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "r_lld_sync_scan_dynamic_pti_process": {0x204},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_lld_sync_sched": {0x9c, 0xf0},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "r_lld_sync_start": {0x27a, 0x2d2, 0x336, 0x36e, 0x3bc, 0x3f4, 0x44c, 0x49e, 0x4f8, 0x552, 0x69c},  # libbtdm_app: (a) assert/hang exit 0x27a, 0x2d2, 0x336, 0x36e, 0x3bc, 0x3f4, 0x44c, 0x49e, 0x4f8, 0x552, 0x69c
        "r_lld_test_frm_isr_hack": {0x16},  # libbtdm_app: (a) assert/hang exit 0x16
        "r_lld_test_start": {0x158, 0x1b8, 0x54c, 0x5ca},  # libbtdm_app: (a) assert/hang exit 0x158, 0x1b8, 0x54c; 1 one-way, not reached by case_search.py search
        "r_sch_alarm_prog": {0x32},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_sch_arb_conflict_check": {0x2c},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_sch_arb_insert": {0x2e8},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_sch_arb_prog_timer": {0x22},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_sch_arb_sw_isr": {0x5a, 0x6e},  # libbtdm_app: (a) assert/hang exit 0x5a; 1 one-way, not reached by case_search.py search
        "r_sch_plan_conflict_check": {0x64, 0x68, 0x72, 0x7c},  # libbtdm_app: 2 never executed; 2 one-way, not reached by case_search.py search
        "r_sch_plan_interval_req": {0x54, 0x68, 0x72, 0x76},  # libbtdm_app: 3 never executed; 1 one-way, not reached by case_search.py search
        "r_sch_plan_offset_req": {0x170, 0x1d0, 0x1d4, 0x1f4, 0x1f8, 0x22c, 0x254},  # libbtdm_app: 1 never executed; 6 one-way, not reached by case_search.py search
        "r_sch_plan_position_range_compute": {0x52, 0x72, 0xe8},  # libbtdm_app: 3 one-way, not reached by case_search.py search
        "r_sch_slice_compute": {0x7e, 0x8e},  # libbtdm_app: 1 never executed; 1 one-way, not reached by case_search.py search
        "r_vhci_flow_on": {0x3a},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_vhci_init": {0x18, 0x22},  # libbtdm_app: 1 never executed; 1 one-way, not reached by case_search.py search
        "r_vhci_notify_host_send_available": {0x12, 0x1a, 0x1e},  # libbtdm_app: 2 never executed; 1 one-way, not reached by case_search.py search
        "r_lld_adv_ext_chain_scannable_construct_hack": {0x290},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_lld_adv_ext_chain_none_construct_hack": {0x78, 0xb8, 0xbe, 0x2d6},  # libbtdm_app: 4 one-way, not reached by case_search.py search
        "r_lld_adv_ext_pkt_prepare": {0xe0, 0xf8},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "r_bigHexInversion256": {0xcc, 0x10a, 0x190, 0x1ce, 0x22c, 0x236, 0x274, 0x278},  # libbtdm_app: 8 one-way, not reached by the real-inversion cases (2026-12-07; was 24 never executed, 3 one-way)
        "r_lld_adv_ext_pkt_prepare_set_hack": {0xc8, 0x188},  # libbtdm_app: (a) assert/hang exit 0x188; 1 one-way, not reached by case_search.py search
        "r_lld_adv_start_hook": {0x58},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "f_hci_le_set_ext_adv_param_cmd_handler": {0x68, 0xa4, 0x114, 0x176, 0x2a0, 0x2a4, 0x2ee},  # libbtdm_app: 1 never executed; 6 one-way, not reached by case_search.py search
        "f_hci_le_set_per_adv_en_cmd_handler": {0xc0},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "hci_le_set_adv_param_cmd_handler": {0x290},  # libbtdm_app: (a) assert/hang exit 0x290
        "r_lld_cca_con_evt_end_handle": {0xa},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "f_hci_le_set_adv_set_rand_addr_cmd_handler": {0x98, 0xa2, 0xb8},  # libbtdm_app: 1 never executed; 2 one-way, not reached by case_search.py search
        "hci_le_set_adv_data_cmd_handler": {0x56, 0x6a},  # libbtdm_app: 1 never executed; 1 one-way, not reached by case_search.py search
        "hci_le_set_scan_rsp_data_cmd_handler": {0x56, 0x6a},  # libbtdm_app: 1 never executed; 1 one-way, not reached by case_search.py search
        "ll_connection_param_req_handler": {0x7c, 0x162, 0x16a, 0x18e},  # libbtdm_app: 1 never executed; 3 one-way, not reached by case_search.py search
        "r_GF_Jacobian_Point_Addition256": {0x1da, 0x1f2, 0x206, 0x21a, 0x232, 0x336, 0x34c, 0x364, 0x3ce, 0x3de, 0x438, 0x440, 0x496, 0x4a2},  # libbtdm_app: 6 never executed; 8 one-way, not reached by case_search.py search
        "r_hci_cmd_received": {0x5e, 0xb6, 0x148, 0x23a, 0x240, 0x250},  # libbtdm_app: 2 never executed; 4 one-way, not reached by case_search.py search
        "r_hci_tx_start": {0x4e, 0x80, 0x88, 0x9c, 0xe8, 0x12a},  # libbtdm_app: 4 never executed; 2 one-way, not reached by case_search.py search
        "r_llc_pref_param_compute": {0x164},  # libbtdm_app: (a) assert/hang exit 0x164
        "r_llc_rem_phy_upd_proc_continue": {0x1e0, 0x274},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "r_lld_adv_evt_canceled_cbk": {0x66},  # libbtdm_app: (a) assert/hang exit 0x66
        "r_lld_adv_pkt_rx_connect_post": {0x7e, 0x126},  # libbtdm_app: (a) assert/hang exit 0x7e; 1 one-way, not reached by case_search.py search
        "lld_adv_end_ind_handler_hack": {0x24a},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "lld_con_estab_ind_handler_hack": {0x50},  # libbtdm_app: (a) assert/hang exit 0x50
        "r_Add2SelfBigHex256": {0x3e},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_AddBigHex256": {0x42},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_MultiplyBigHexModP256": {0xbe, 0xd4, 0xe8},  # libbtdm_app: 3 one-way, not reached by case_search.py search
        "r_SubtractBigHexMod256": {0x5c, 0x60},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "r_aes_ccm_process_e": {0xae, 0xb6, 0xc0, 0xca, 0x11c, 0x13c},  # libbtdm_app: 5 never executed; 1 one-way, not reached by case_search.py search
        "r_isValidSecretKey_256": {0x1c, 0x44},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "r_llc_loc_con_upd_proc_err_cb": {0x70},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_llc_rem_encrypt_proc_continue_eco": {0x134},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "f_hci_le_ltk_req_neg_reply_cmd_handler": {0x7a, 0x9a, 0xa6},  # libbtdm_app: 2 never executed; 1 one-way, not reached by case_search.py search
        "f_hci_le_ltk_req_reply_cmd_handler": {0x9a},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "f_hci_le_set_phy_cmd_handler": {0xac},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "f_hci_le_start_enc_cmd_handler": {0x4c, 0x56, 0x60, 0x70, 0x76, 0x7e, 0x86},  # libbtdm_app: 4 never executed; 3 one-way, not reached by case_search.py search
        "f_ll_enc_req_handler": {0xd0},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "f_ll_phy_req_handler": {0x3e, 0x46, 0x96, 0xce},  # libbtdm_app: 3 never executed; 1 one-way, not reached by case_search.py search
        "f_llc_encrypt_ind_handler": {0x76, 0x96, 0x9c, 0xd2, 0xf0, 0xf6, 0x174},  # libbtdm_app: 4 never executed; 3 one-way, not reached by case_search.py search
        "f_llc_op_encrypt_ind_handler": {0x3c},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "f_llc_op_phy_upd_ind_handler": {0x9a, 0xae, 0xbc, 0xee, 0x100},  # libbtdm_app: 4 never executed; 1 one-way, not reached by case_search.py search
        "hci_le_con_upd_cmd_handler": {0xd0, 0xd6, 0x1a8, 0x1b2},  # libbtdm_app: 4 one-way, not reached by case_search.py search
        "hci_le_rd_phy_cmd_handler": {0x58},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "hci_le_rem_con_param_req_neg_reply_cmd_handler": {0x76, 0x84},  # libbtdm_app: 1 never executed; 1 one-way, not reached by case_search.py search
        "llc_op_con_upd_ind_handler": {0x42, 0xa6, 0xba, 0xc8, 0xfa, 0x10c},  # libbtdm_app: 4 never executed; 2 one-way, not reached by case_search.py search
        "lld_con_offset_upd_ind_handler": {0x50},  # libbtdm_app: (a) assert/hang exit 0x50
        "lld_con_param_upd_cfm_handler": {0xd0},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_ecc_gen_new_secret_key": {0x144},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_hci_acl_tx_data_alloc": {0x4a},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_hci_build_cc_evt": {0x40},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_hci_build_evt": {0x64, 0xb8},  # libbtdm_app: (a) assert/hang exit 0xb8; 1 one-way, not reached by case_search.py search
        "r_hci_build_le_evt": {0x48, 0x5e, 0x84, 0xa2},  # libbtdm_app: (a) assert/hang exit 0x84; 3 one-way, not reached by case_search.py search
        "r_hci_cmd_reject": {0x26, 0x42, 0x70, 0xca},  # libbtdm_app: 2 never executed; 2 one-way, not reached by case_search.py search
        "r_llc_con_move_cbk": {0xbe, 0xd6, 0x124, 0x1b2},  # libbtdm_app: (a) assert/hang exit 0xbe, 0xd6, 0x124; 1 one-way, not reached by case_search.py search
        "r_llc_con_plan_set_update": {0x70, 0x19a},  # libbtdm_app: (a) assert/hang exit 0x70; 1 one-way, not reached by case_search.py search
        "r_llc_hci_con_upd_info_send": {0xe6, 0xea},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "r_llc_loc_con_upd_proc_continue_hack": {0x106, 0x126},  # libbtdm_app: (a) assert/hang exit 0x126; 1 one-way, not reached by case_search.py search
        "r_llc_loc_encrypt_proc_continue": {0xd0},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_llc_loc_phy_upd_proc_continue_hack": {0x124, 0x13a, 0x45e, 0x486},  # libbtdm_app: (a) assert/hang exit 0x486; 3 one-way, not reached by case_search.py search
        "r_llc_rem_encrypt_proc_continue": {0x8e},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_lld_adv_aux_evt_start_cbk": {0x1d0, 0x234},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "r_lld_adv_coex_check_ext_adv_synced": {0x66},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_lld_adv_evt_start_cbk": {0x7e, 0x8e, 0x25c, 0x2c0},  # libbtdm_app: 1 never executed; 3 one-way, not reached by case_search.py search
        "r_lld_adv_pkt_rx_connect_ind": {0x1ec, 0x256},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "r_lld_adv_pkt_rx_connect_ind_hack": {0x204, 0x214, 0x27e, 0x2c0, 0x2f2, 0x366, 0x36e, 0x3a8},  # libbtdm_app: (a) assert/hang exit 0x3a8; 1 never executed; 6 one-way, not reached by case_search.py search
        "r_lld_adv_pkt_rx_send_scan_req_evt_hack": {0x140, 0x14a},  # libbtdm_app: 1 never executed; 1 one-way, not reached by case_search.py search
        "r_lld_adv_start_set_cs": {0xae, 0xcc},  # libbtdm_app: (a) assert/hang exit 0xae, 0xcc
        "r_lld_adv_sync_info_set": {0x38},  # libbtdm_app: (a) assert/hang exit 0x38
        "r_lld_cca_config_init": {0x6a, 0x9c, 0xc4},  # libbtdm_app: 3 one-way, not reached by case_search.py search
        "r_lld_cca_sw_alloc": {0x4e},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_lld_ext_adv_dynamic_pti_process": {0x88, 0xe4, 0x138, 0x186, 0x1be, 0x22e, 0x29a, 0x306},  # libbtdm_app: (a) assert/hang exit 0x88, 0xe4, 0x138, 0x186, 0x1be, 0x22e, 0x29a, 0x306
        "r_lld_init_evt_start_cbk": {0x8e, 0xf2},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "r_lld_init_frm_eof_isr": {0x8a, 0x152, 0x158},  # libbtdm_app: 3 one-way, not reached by case_search.py search
        "r_lld_init_process_pkt_tx": {0x80, 0x8e, 0xf2, 0x136, 0x150, 0x192},  # libbtdm_app: 5 never executed; 1 one-way, not reached by case_search.py search
        "r_lld_init_sched": {0xe0, 0x37a},  # libbtdm_app: (a) assert/hang exit 0x37a; 1 one-way, not reached by case_search.py search
        "r_lld_init_start": {0x1fc, 0x392, 0x91e, 0x942, 0xb50, 0xc12, 0xc2e},  # libbtdm_app: (a) assert/hang exit 0x1fc, 0x392, 0x91e, 0x942, 0xb50, 0xc12, 0xc2e
        "r_lld_legacy_adv_dynamic_pti_process": {0x4c, 0xb8, 0x162, 0x1d4, 0x256, 0x2b2, 0x306, 0x354},  # libbtdm_app: (a) assert/hang exit 0x4c, 0xb8, 0x162, 0x1d4, 0x256, 0x2b2, 0x306, 0x354
        "r_llm_adv_hdl_to_id": {0x52, 0x56, 0x94, 0x9c, 0xb0},  # libbtdm_app: 3 never executed; 2 one-way, not reached by case_search.py search
        "r_llm_adv_set_dft_params": {0xea, 0xee},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "f_hci_le_set_ext_adv_en_cmd_handler": {0x2c4, 0x314, 0x346, 0x5f8},  # libbtdm_app: 2 one-way, not reached by case_search.py search; 0x346, 0x5f8: one-way since the retail r_llm_activity_free_get model (bt-audit): the body finds a free activity itself before the call, so a failed allocation after it is not shown in domain (proof candidate)
        "f_ll_enc_rsp_handler": {0x6c},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "f_ll_pause_enc_rsp_handler": {0x78},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_hci_tl_hci_pkt_handler": {0x72, 0xa2},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "r_lld_adv_ext_chain_construct": {0x96},  # libbtdm_app: (a) assert/hang exit 0x96
        "r_lld_adv_start": {0xcc, 0x224, 0x244, 0x260, 0x2ac},  # libbtdm_app: (a) assert/hang exit 0x224, 0x244, 0x260, 0x2ac; 1 one-way, not reached by case_search.py search
        "f_hci_le_rmv_adv_set_cmd_handler": {0x48, 0x8e},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "f_hci_le_set_ext_adv_data_cmd_handler": {0x260},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "f_hci_le_set_ext_scan_rsp_data_cmd_handler": {0xc6, 0x31a},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "f_hci_le_set_per_adv_data_cmd_handler": {0x7e, 0xc4, 0x1ec, 0x220, 0x224},  # libbtdm_app: 5 one-way, not reached by case_search.py search
        "f_hci_le_set_per_adv_param_cmd_handler": {0x8c},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "f_lld_phy_upd_cfm_handler": {0x4e},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_AddBigHexModP256": {0x3a, 0x68, 0x6c},  # libbtdm_app: 2 never executed; 1 one-way, not reached by case_search.py search
        "r_AddPdiv2_256": {0x72, 0x98, 0xda, 0xde},  # libbtdm_app: 2 never executed; 2 one-way, not reached by case_search.py search
        "r_SubtractFromSelfBigHexSign256": {0x52, 0x56, 0xe6, 0xea},  # libbtdm_app: 4 one-way, not reached by case_search.py search
        "r_ecc_abort_key256_generation": {0x62},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_ecc_point_multiplication_win_256": {0x2d4, 0x340, 0x3ac},  # libbtdm_app: 3 one-way, not reached by case_search.py search
        "r_lld_adv_frm_isr": {0xca, 0x158, 0x1d4, 0x206, 0x24c, 0x250, 0x266, 0x2e8, 0x30a, 0x326, 0x33a, 0x356, 0x388, 0x3ca, 0x3d8, 0x3de, 0x3f0},  # libbtdm_app: 6 never executed; 11 one-way, not reached by case_search.py search
        "r_lld_adv_frm_skip_isr": {0xcc, 0x144},  # libbtdm_app: (a) assert/hang exit 0xcc; 1 one-way, not reached by case_search.py search
        "r_lld_adv_utils_verify_aa": {0x42, 0x8c},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "r_lld_cca_data_handle_lbt": {0x68},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_specialModP256": {0x40, 0x94, 0x9e, 0xca, 0xce, 0x114, 0x118, 0x122},  # libbtdm_app: 4 never executed; 4 one-way, not reached by case_search.py search
        "__start_toggle": {0x8, 0x28, 0x4e, 0x5a, 0x68, 0x76, 0x84},  # libbttestmode: 7 one-way, not reached by fixture cases (no case_search.py config)
        "__toggle_service": {0x4, 0x18},  # libbttestmode: 2 one-way, not reached by fixture cases (no case_search.py config)
        "ble_get_payload": {0x40, 0x54},  # libbttestmode: 2 one-way, not reached by fixture cases (no case_search.py config)
        "cmd_polling_attach": {0x62},  # libbttestmode: 1 one-way, not reached by fixture cases (no case_search.py config)
        "rw_le_pq_adv_evt_refresh": {0xa0, 0x11c, 0x12a},  # libbttestmode: 1 never executed; 2 one-way, not reached by fixture cases (no case_search.py config)
        "rw_le_pq_dtm_rxevt_refresh": {0x7e},  # libbttestmode: 1 one-way, not reached by fixture cases (no case_search.py config)
        "rw_le_pq_dtm_txevt_refresh": {0x76},  # libbttestmode: 1 one-way, not reached by fixture cases (no case_search.py config)
        "rw_le_pq_get_payload": {0x3e, 0x58},  # libbttestmode: 2 one-way, not reached by fixture cases (no case_search.py config)
        "rw_le_pq_scan_evt_refresh": {0x7e},  # libbttestmode: 1 one-way, not reached by fixture cases (no case_search.py config)
        "ble_pll_track_refesh": {0x2c, 0x50},  # libbttestmode: 1 never executed; 1 one-way, not reached by fixture cases (no case_search.py config)
        "bt_dut_test": {0xba, 0xdc},  # libbttestmode: 2 one-way, not reached by fixture cases (no case_search.py config)
        "cali_phase_match_p": {0x7c, 0x84, 0x88, 0xde, 0xe2, 0xe4, 0xe8, 0xec, 0xf6, 0xfa, 0xfc, 0x100, 0x104, 0x10e, 0x112, 0x114, 0x118, 0x11c},  # libbttestmode: 16 never executed; 2 one-way, not reached by fixture cases (no case_search.py config)
        "cmd_polling_handler": {0x2c},  # libbttestmode: 1 one-way, not reached by fixture cases (no case_search.py config)
        "esp_ble_rx_func": {0x2de, 0x368, 0x388, 0x436, 0x4f6, 0x51e},  # libbttestmode: 6 one-way, not reached by fixture cases (no case_search.py config)
        "fcc_le_v9_tx_hoope": {0xf6},  # libbttestmode: 1 one-way, not reached by fixture cases (no case_search.py config)
        "rw_evtv9_cntl_fsm_print": {0x38, 0x4e},  # libbttestmode: 1 never executed; 1 one-way, not reached by fixture cases (no case_search.py config)
        "rw_le_pq_conmst_evt": {0x2ba},  # libbttestmode: 1 one-way, not reached by fixture cases (no case_search.py config)
        "rw_le_v9_testmode_tx": {0x2c2, 0x2f6, 0x358, 0x360},  # libbttestmode: 1 never executed; 3 one-way, not reached by fixture cases (no case_search.py config)
        "ate_txframe_dut": {0x1e0, 0x53e, 0x7c6, 0x7d2},  # librftest: 4 one-way, not reached by case_search.py search
        "lld_llcp_tx_cfm_handler": {0x76},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "btdm_controller_deinit_internal": {0x5e, 0xba, 0xe2, 0x188},  # libbtdm_app: 4 one-way, not reached by case_search.py search
        "r_llm_hci_command_handler": {0x20, 0x26},  # libbtdm_app: 1 never executed; 1 one-way, not reached by case_search.py search
        "ble_debug_controller_snap": {0x5d8, 0x5e8, 0x706, 0x760, 0x7bc, 0x7cc, 0x874},  # libbtdm_app: 3 never executed; 4 one-way, not reached by case_search.py search
        "r_bt_bb_isr_hack": {0xd0, 0x194},  # libbtdm_app: (a) assert/hang exit 0x194; 1 one-way, not reached by case_search.py search
        "btdm_ble_power_down_dma_copy": {0x7e},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_platform_reset": {0x18, 0x44},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "btdm_controller_task": {0x98},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_esp_vendor_hci_command_handler": {0x2a},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "btdm_deep_sleep_mem_init": {0x4a, 0x62},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "llm_util_check_adv_report_list_by_hash": {0x38, 0x4c, 0x7a},  # libbtdm_app: (a) assert/hang exit 0x7a; 1 never executed; 1 one-way, not reached by case_search.py search
        "r_llc_llcp_tx_check_hack": {0x98, 0xc0},  # libbtdm_app: (a) assert/hang exit 0xc0; 1 one-way, not reached by case_search.py search
        "rw_pre_main": {0x7c, 0x90, 0xec},  # libbtdm_app: (a) assert/hang exit 0x90; 1 never executed; 1 one-way, not reached by case_search.py search
        "rw_stop": {0x16, 0x42},  # libbtdm_app: 1 never executed; 1 one-way, not reached by case_search.py search
        "f_hci_le_per_adv_create_sync_cmd_handler": {0x188, 0x18e},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "f_hci_le_per_adv_term_sync_cmd_handler": {0x84, 0x88},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "f_hci_le_set_ext_scan_en_cmd_handler": {0x1b8},  # libbtdm_app: (a) assert/hang exit 0x1b8
        "f_hci_le_set_scan_en_cmd_handler": {0x2fa},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "f_nvds_put": {0x66, 0x70, 0x78, 0x7e, 0x94, 0xa6, 0xf6},  # libbtdm_app: 5 never executed; 2 one-way, not reached by case_search.py search
        "hci_le_rmv_dev_from_rslv_list_cmd_handler": {0x50},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_llm_adv_flow_control_event_check_hack": {0xa},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_nvds_init": {0x60, 0x86, 0x92},  # libbtdm_app: 2 never executed; 1 one-way, not reached by case_search.py search
        "r_nvds_purge": {0x4c, 0x54, 0x60},  # libbtdm_app: 2 never executed; 1 one-way, not reached by case_search.py search
        "btdm_rw_run": {0x3a},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "f_lld_per_adv_rep_ind_handler": {0x35c},  # libbtdm_app: (a) assert/hang exit 0x35c
        "f_lld_per_adv_rx_end_ind_handler_hack": {0x90, 0x146},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "f_lld_scan_end_ind_handler_hack": {0x102, 0x106},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "hci_le_dir_adv_report_evt_pkupk": {0x68, 0xc4, 0xe0, 0xfc, 0x118, 0x134, 0x14e},  # libbtdm_app: 7 one-way, not reached by case_search.py search
        "hci_le_ext_create_con_cmd_upk": {0x19c},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "hci_le_set_ext_adv_en_cmd_upk": {0x64, 0xe4, 0x104, 0x122},  # libbtdm_app: 4 one-way, not reached by case_search.py search
        "hci_le_set_ext_scan_param_cmd_upk": {0x12a},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "hci_vs_ble_qa_set_scan_aa_cmd_handler": {0x52},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "hci_vs_ble_qa_set_txpwr_lvl_enhanced_cmd_handler": {0x66},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "llm_scan_check_mesh_adv_data": {0x68, 0x6c},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "r_hci_pack_bytes": {0x20},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_lld_llcp_rx_ind_handler_hack": {0xf4, 0x100, 0x14a, 0x14c, 0x182, 0x186, 0x18e, 0x1b6, 0x1be, 0x1f6},  # libbtdm_app: 6 never executed; 4 one-way, not reached by case_search.py search
        "r_nvds_browse_tag": {0x32, 0x38, 0x42},  # libbtdm_app: 2 never executed; 1 one-way, not reached by case_search.py search
        "btdm_controller_init": {0x28e, 0x6da, 0x6f2},  # libbtdm_app: 3 one-way, not reached by case_search.py search
        "btdm_controller_on_reset": {0x2a, 0x2e},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "f_hci_le_rd_local_p256_public_key_cmd_handler": {0x8a},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_hci_look_for_cmd_desc": {0x4e},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_llm_adv_rep_flow_control_check_eco": {0x3c, 0x42, 0x4a, 0x5c},  # libbtdm_app: 2 never executed; 2 one-way, not reached by case_search.py search
        "btdm_funcs_table_destroy": {0xe, 0x28, 0x42},  # libbtdm_app: 3 one-way, not reached by case_search.py search
        "btdm_rom_ref_init": {0x1a},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "btdm_wakeup_request": {0x36, 0x4a},  # libbtdm_app: 1 never executed; 1 one-way, not reached by case_search.py search
        "f_hci_le_per_adv_create_sync_cancel_cmd_handler": {0x5e, 0x9a, 0x9e, 0xb6, 0x13c, 0x176, 0x17e},  # libbtdm_app: 4 never executed; 3 one-way, not reached by case_search.py search
        "f_hci_le_set_ext_scan_param_cmd_handler": {0xaa},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "f_llm_scan_period_to_handler_hack": {0x86, 0x8a},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "hci_vs_ble_qa_get_ctrl_compile_version_cmd_handler": {0x60},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "llm_is_non_con_legacy_act_ongoing_check": {0x60, 0x6c},  # libbtdm_app: 1 never executed; 1 one-way, not reached by case_search.py search
        "r_bt_bb_recorrect_is_dead": {0x14, 0x1e},  # libbtdm_app: 1 never executed; 1 one-way, not reached by case_search.py search
        "r_intc_init": {0x24, 0x5c, 0xa4},  # libbtdm_app: (a) assert/hang exit 0x24; 2 one-way, not reached by case_search.py search
        "r_llm_adv_rep_flow_control_check": {0x42},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_llm_adv_reports_list_check": {0x104},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "rw_em_show": {0x34, 0x54, 0x74, 0x90, 0xac, 0xcc, 0xe8, 0x104, 0x124, 0x146, 0x168, 0x188, 0x1a8, 0x1c6, 0x1e8, 0x208, 0x226, 0x248, 0x268, 0x28e},  # libbtdm_app: 20 one-way, not reached by case_search.py search
        "rw_schedule": {0x60, 0x6e, 0x78, 0x8a},  # libbtdm_app: 3 never executed; 1 one-way, not reached by case_search.py search
        "r_lld_con_cleanup": {0x124, 0x136},  # libbtdm_app: 1 never executed; 1 one-way, not reached by case_search.py search
        "r_lld_con_free_all_tx_buf": {0x60},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_lld_scan_process_pkt_rx_adv_rep_hack": {0xce, 0x260},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "r_lld_scan_process_pkt_rx_aux_adv_ind": {0x20a, 0x2c6, 0x346, 0x524},  # libbtdm_app: 1 never executed; 3 one-way, not reached by case_search.py search
        "r_lld_core_init": {0xa8, 0xc6, 0xe6, 0x106, 0x28e, 0x32a, 0x43c},  # libbtdm_app: (a) assert/hang exit 0xa8, 0xc6, 0xe6, 0x106, 0x28e; 2 one-way, not reached by case_search.py search
        "lld_update_rxbuf_handler": {0x66, 0x9a, 0x22e, 0x23e, 0x258},  # libbtdm_app: (a) assert/hang exit 0x9a; 2 never executed; 2 one-way, not reached by case_search.py search
        "bt_controller_txpwr_level_2_index": {0x38},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "llm_adv_is_in_duplicate_scan_duplicate_exceptional_list": {0x90, 0xa8, 0xc0, 0x120},  # libbtdm_app: 4 one-way, not reached by case_search.py search
        "r_lld_ext_scan_dynamic_pti_process": {0x82, 0xe8, 0x152, 0x1ba, 0x246, 0x2b0},  # libbtdm_app: (a) assert/hang exit 0x82, 0xe8, 0x152, 0x1ba, 0x246, 0x2b0
        "r_lld_init": {0x26, 0xfe, 0x108, 0x112, 0x11c, 0x126},  # libbtdm_app: 6 one-way, not reached by case_search.py search
        "r_llm_ch_map_update": {0xd4, 0x172, 0x17e, 0x18a, 0x192},  # libbtdm_app: 4 never executed; 1 one-way, not reached by case_search.py search
        "r_rwble_isr_hack": {0x174, 0x1f8, 0x220},  # libbtdm_app: (a) assert/hang exit 0x220; 2 one-way, not reached by case_search.py search
        "r_rwip_driver_init": {0x2aa},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "ble_con_evt_status_update": {0x8},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_lld_scan_try_sched_hack": {0x150, 0x162, 0x188, 0x290},  # libbtdm_app: 2 never executed; 2 one-way, not reached by case_search.py search
        "btdm_hli_funcs_register": {0x72},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "lld_priv_rpa_res": {0xa0, 0xbe, 0x1be, 0x214},  # libbtdm_app: 1 never executed; 3 one-way, not reached by case_search.py search
        "r_bt_rtp_apply_rule_cs_fmt": {0x14, 0x34, 0x44},  # libbtdm_app: 2 never executed; 1 one-way, not reached by case_search.py search
        "r_lld_con_evt_time_update": {0x106},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_lld_con_sched_hack": {0x8a, 0x100, 0x124, 0x1ec, 0x346, 0x358, 0x376, 0x396, 0x3d6, 0x3da, 0x3e6, 0x416},  # libbtdm_app: 5 never executed; 7 one-way, not reached by case_search.py search
        "r_lld_res_list_add": {0xb0},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_lld_scan_process_pkt_rx_hack": {0x1ac, 0x1d8, 0x1e6},  # libbtdm_app: (a) assert/hang exit 0x1d8, 0x1e6; 1 one-way, not reached by case_search.py search
        "r_lld_scan_process_pkt_rx_legacy_adv": {0x8e, 0x100, 0x10a},  # libbtdm_app: 1 never executed; 2 one-way, not reached by case_search.py search
        "r_llm_link_disc": {0x6a, 0xd8, 0xdc},  # libbtdm_app: 3 one-way, not reached by case_search.py search
        "r_sch_prog_rx_isr": {0x8e},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_sch_prog_skip_isr": {0xac, 0xb4, 0xc6},  # libbtdm_app: 2 never executed; 1 one-way, not reached by case_search.py search
        "r_sch_prog_tx_isr": {0x8e},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "ble_txpwr_set": {0x42, 0x4a, 0xa0, 0xa8},  # libbtdm_app: 1 never executed; 3 one-way, not reached by case_search.py search
        "ble_txpwr_set_inter": {0x28},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "llm_util_flush_list": {0x1a},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_flash_identify": {0x8},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_flash_read": {0x8},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_flash_write": {0x8},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_lld_con_rx_hack": {0x14e, 0x226, 0x2f4},  # libbtdm_app: (a) assert/hang exit 0x14e; 2 one-way, not reached by case_search.py search
        "ble_ll_scan_channel_setting": {0x26},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "ble_txpwr_get": {0x1a, 0x9e, 0xf6},  # libbtdm_app: 3 one-way, not reached by case_search.py search
        "llm_duplicate_list_init": {0x3c, 0x52},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "r_flash_env_init": {0x8},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_flash_erase": {0x8},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_flash_init": {0x2a},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_lld_con_evt_start_cbk_eco": {0x1a, 0x290, 0x2d0},  # libbtdm_app: (a) assert/hang exit 0x290; 2 one-way, not reached by case_search.py search
        "r_lld_con_frm_isr_eco": {0x38, 0x4e},  # libbtdm_app: 1 never executed; 1 one-way, not reached by case_search.py search
        "r_lld_con_start_eco": {0xcc, 0xd2, 0x108},  # libbtdm_app: 2 never executed; 1 one-way, not reached by case_search.py search
        "r_lld_con_tx": {0x18c, 0x1a6, 0x2a2},  # libbtdm_app: (a) assert/hang exit 0x18c, 0x1a6, 0x2a2
        "r_lld_con_tx_prog_new_packet_hack": {0x28a},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_lld_continue_scan_rx_isr_end_process": {0x38, 0x4e},  # libbtdm_app: 1 never executed; 1 one-way, not reached by case_search.py search
        "r_lld_ext_scan_dynamic_pti_get": {0xac},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_lld_res_list_rem_hack": {0x96, 0xb8},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "r_lld_rpa_renew": {0x80},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_lld_rxdesc_check": {0x90, 0xbc, 0xfa},  # libbtdm_app: 2 never executed; 1 one-way, not reached by case_search.py search
        "r_lld_rxdesc_free": {0x13a, 0x152, 0x196, 0x1d4},  # libbtdm_app: 3 never executed; 1 one-way, not reached by case_search.py search
        "r_lld_scan_frm_eof_isr": {0x46, 0x5a, 0xf0, 0x102, 0x158, 0x16a},  # libbtdm_app: 3 never executed; 3 one-way, not reached by case_search.py search
        "r_lld_scan_frm_skip_isr_eco": {0x8a, 0x92},  # libbtdm_app: 2 one-way, not reached by case_search.py search
        "r_lld_scan_sched": {0x34c, 0x362},  # libbtdm_app: 1 never executed; 1 one-way, not reached by case_search.py search
        "r_lld_scan_start": {0x98, 0x140, 0x264, 0x31e, 0x342, 0x3ee, 0x4b6, 0x4ec, 0x564, 0x582, 0x59e, 0x5ee, 0x60a, 0x652, 0x686, 0x68a, 0x690, 0x696, 0x71a, 0x740, 0x76a, 0x788, 0x792, 0x7b6, 0x7f6, 0x82e, 0x84e, 0x87c, 0x8b4, 0x8da, 0x90c, 0x92e, 0x95e, 0x984, 0x9b8, 0x9de, 0xa12, 0xa4a, 0xbf2, 0xcf4, 0xd0a},  # libbtdm_app: (a) assert/hang exit 0x98, 0x140, 0xbf2; 36 never executed; 2 one-way, not reached by case_search.py search
        "r_lld_scan_start_eco": {0x98, 0xcc, 0x190},  # libbtdm_app: (a) assert/hang exit 0x98, 0x190; 1 one-way, not reached by case_search.py search
        "r_lld_scan_sync_accept": {0x96, 0xce, 0x140, 0x1fc, 0x204, 0x23c},  # libbtdm_app: 1 never executed; 5 one-way, not reached by case_search.py search
        "r_llm_env_init": {0x78, 0x90},  # libbtdm_app: 1 never executed; 1 one-way, not reached by case_search.py search
        "r_llm_is_dev_synced": {0x6a},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_rwble_hw_disable": {0x1e},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_rwble_isr_hw_fixed": {0x1e},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_rwip_hus_2_lpcycles": {0xc},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_rwip_lpcycles_2_hus": {0xc, 0x24, 0x44, 0x5e},  # libbtdm_app: 3 never executed; 1 one-way, not reached by case_search.py search
        "r_rwip_sleep": {0x7c, 0xb6, 0x17a, 0x20e, 0x224, 0x234},  # libbtdm_app: 6 one-way, not reached by case_search.py search
        "r_rwip_wakeup": {0x1e, 0x94},  # libbtdm_app: (a) assert/hang exit 0x94; 1 one-way, not reached by case_search.py search
        "r_rwip_wakeup_end_hack": {0x18},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_sch_prog_end_isr_handler": {0x94},  # libbtdm_app: 1 one-way, not reached by case_search.py search
        "r_sch_prog_et_state_reset": {0x58, 0x9e, 0xca, 0xd0, 0xd4, 0x114},  # libbtdm_app: 5 never executed; 1 one-way, not reached by case_search.py search
        # NAT64 sends: the inlined IP_IS_V6(&dst) test reads the type byte of a local
        # ip_addr_t that the body has just set to IPADDR_TYPE_V4 (sb zero,44(sp)); only
        # esp_openthread_get_backbone_netif() and to_underlying_lwip_netif(netif) run in
        # between and neither receives its address, so the "== 6" edge and the
        # ip6_select_source_address() branch behind it cannot execute through the ABI.
        "_ZN3idf10UdpSession4SendEPht": {0x4a, 0x50},  # libopenthread_br: 1 never executed; 1 one-way, not reached by fixture cases (no case_search.py config)
        "_ZN3idf10TcpSession9ForwardV6EPht": {0xdc, 0xe0},  # libopenthread_br: 1 never executed; 1 one-way, not reached by fixture cases (no case_search.py config)
        "_ZN3idf11IcmpSession10Forward2V4EPht": {0x92, 0x98},  # libopenthread_br: 1 never executed; 1 one-way, not reached by fixture cases (no case_search.py config)
        # Exhaustive wrap-around exit requires every ephemeral port (3,840 entries, 0xc000..0xceff)
        # or every 16-bit ICMP ID (65,536 entries) to be live in the linked list simultaneously,
        # exceeding the 16 KiB test arena and 200k-instruction budget.
        "_ZN3idf10TcpSession17FindNextLocalPortEv": {0x4e},  # libopenthread_br: 1 one-way, not reached by fixture cases (no case_search.py config)
        "_ZN3idf11IcmpSession16get_next_icmp_IDEv": {0x32},  # libopenthread_br: 1 one-way, not reached by fixture cases (no case_search.py config)
        # Weak TLS init guard (`if (_ZTH5errno) _ZTH5errno();`) around __errno() in the error-log
        # path: _ZTH5errno is a link-time constant address (always non-NULL or always NULL).
        "_ZN8Resolver25FindOrAllocateTransactionEP22otPlatDnsUpstreamQueryh": {0x1fc},  # libopenthread_br: 1 one-way, not reached by fixture cases (no case_search.py config)
        "_ZN8Resolver5QueryEP22otPlatDnsUpstreamQueryPK9otMessage": {0x244, 0x3ac},  # libopenthread_br: 2 one-way, not reached by fixture cases (no case_search.py config)
        # The key == NULL test at 0x17c follows a 1..64 key length. With a non-NULL entry
        # key (0x15e) it cannot be NULL; on the keyless path key = value and a non-zero
        # length means value[0] was already read at 0x1da, so the taken edge needs a NULL
        # dereference first (a load fault on the C3).
        "alloc_txt_list_with_explicit_value_len": {0x17c},  # libopenthread_br: 1 one-way, not reached by fixture cases (no case_search.py config)
        # TXT cleanup: items[i].key is never NULL for i < item_count. Keyed entries jump
        # to discard when malloc() fails; keyless entries store key[separator] = 0 before
        # the item is kept, so a NULL key faults first (cases doing that are dropped).
        "handle_host_update": {0x44e},  # libopenthread_br: 1 one-way, not reached by fixture cases (no case_search.py config)
    }
    if retail_rom is not None:
        # The ROM-real retail run is a real execution of the same body: its edges count.
        stubbed = {pc: set(edges) for pc, edges in retail.edges.items()}
        for pc, edges in retail_rom.edges.items():
            retail.edges.setdefault(pc, set()).update(edges)
        receipt["rom_real"]["new_edges"] = {
            hex(pc - retail.entry): sorted(hex(e - retail.entry) for e in edges - stubbed.get(pc, set()))
            for pc, edges in retail.edges.items() if edges - stubbed.get(pc, set())}
        receipt["rom_real"]["entries"] = dict(retail_rom._rom.entries)
        idle = [c for c, n in retail_rom._rom.entries.items() if not n]
        if idle:
            raise ValueError(f"rom_real callees never entered by the retail cases: {idle}")
    if retail_rom is not None:
        for pc, targets in domain_rom.extra.items():
            for t, why in targets.items():
                domain.extra.setdefault(pc, {}).setdefault(t, why)
    # A site whose missing outcome only beyond-domain cases reached stays one-way in the
    # coverage count; the receipt records it with the reason, and it needs no exemption.
    unreached = [pc - retail.entry for pc, edges in retail.edges.items()
                 if (pc - retail.entry) >= 0 and len(edges) != 2 and (pc - retail.entry) not in assert_hangs.get(name, ())
                 and not domain.completes(pc, retail.edges)]
    if not receipt["cases"] or caught is None or unreached:
        raise ValueError(f"fixture lacks cases, mutant detection, or both outcomes of retail branch(es) {[hex(x) for x in unreached]}")
    receipt["negative_control_case"] = caught
    receipt.update(domain.receipt(retail.entry, retail.edges))
    receipt["conditional_branch_edges"] = {hex(pc-retail.entry): sorted(hex(edge-retail.entry) for edge in edges)
                                            for pc, edges in retail.edges.items()}
    # The retail body's extent: edges outside [0, body_size) belong to other functions of the
    # same executable section, and regress.py does not count them toward this body's strength.
    receipt["body_size"] = retail.size
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", choices=TARGETS)
    parser.add_argument("candidate", type=Path, nargs="?")
    parser.add_argument("--candidate-object", type=Path,
                        help="prebuilt 32-bit little-endian RISC-V ET_REL object")
    parser.add_argument("--candidate-manifest", type=Path,
                        help="hash-binding manifest for a Rust object candidate")
    parser.add_argument("--receipt", type=Path)
    parser.add_argument("--case-edges", type=Path,
                        help="diagnostic: write each retail case's own branch outcomes and arguments here "
                             "(never into the receipt)")
    args = parser.parse_args()
    global CASE_EDGES
    CASE_EDGES = [] if args.case_edges else None
    if args.candidate is not None and args.candidate_object is not None:
        parser.error("candidate source and --candidate-object are mutually exclusive")
    if (args.candidate_object is None) != (args.candidate_manifest is None):
        parser.error("--candidate-object and --candidate-manifest must be supplied together")
    repo = HERE.parent.parent
    tools = [HERE / path for path in ("verify.py", "candidate_input.py", "targets.py", "catalog.py", "scan_storage.py", "scan_lock.py", "domain_label.py", "member_callbacks.py", "chm_callbacks.py", "wave5_callbacks.py", "wave6_callbacks.py", "support.S")]
    # Per-case beyond-domain labels (targets.cases()) change which cases count: verifier input
    # (coordinator ruling 2026-12-20, "domain overrides are verifier input").
    tools.append(HERE / "domain_overrides.json")
    tools.append(HERE / "caller_domain.py")  # per-body caller-domain screen, applied in targets.cases()
    if TARGETS[args.name][3] == "rate_tail":
        tools.append(HERE / "rate_tail_callbacks.py")
    tools.append(REMOVE)
    tools.append(HERE / "altfill.py")
    tools.append(HERE / "hiword.py")
    tools.append(HERE / "gret.py")
    # Run for every body: log_reentry.arm/finish in Machine.run, and wave30_callbacks is imported
    # unconditionally (review 61 C1).
    tools.append(HERE / "log_reentry.py")
    tools.append(HERE / "wave30_callbacks.py")
    family_file = HERE / "case_families" / f"{TARGETS[args.name][3]}.py"
    if family_file.is_file():
        tools.append(family_file)  # this target's fixture cases (moved out of targets.py)
    if TARGETS[args.name][3] in ("wave50", "wave51"):
        # libmesh: the searched cases this body replays, the callback argument table, the
        # topology/root state cases (libmesh-layout-01) and the NULL-argument cases of the
        # retail prototypes (libmesh-arity-01).
        tools += [path for path in (HERE / "mesh_cases" / f"{args.name}.json", HERE / "mesh_live_args.json",
                                    HERE / "mesh_live_args_conservative.json",
                                    HERE / "mesh_ret_unused.json", HERE / "mesh_wide_results.json",
                                    HERE / "wave50_callbacks.py", HERE / "wave51_callbacks.py",
                                    HERE / "mesh_state_cases.py", HERE / "mesh_null_args.py") if path.is_file()]
        # the libmesh domain screens (targets._w5x_stub_domain) decide which cases count: their tables and the
        # path-sensitive realizer are verifier input (audit A-1222-full)
        tools += sorted(HERE.glob("w5x_*.json")) + [HERE / "label_realize.py"]
    if TARGETS[args.name][3] == "wave49":
        # the libsmartconfig domain screens (targets._w49_stub_domain): census, facts, stub tables and the
        # family's callback models (STUB_RETURNS, KEEP_REAL), and the searched cases this body replays
        tools += sorted(HERE.glob("w49_*.json")) + [path for path in (
            HERE / "wave49_callbacks.py", HERE / "sc_cases" / f"{args.name}.json",
            HERE / "sc_chains" / f"{args.name}.json") if path.is_file()]
    if TARGETS[args.name][3] == "scan_beacon":
        tools += [path for path in (HERE / "scan_beacon_callbacks.py", HERE / "scan_beacon_cases.py",
                                    HERE / "scan_beacon_parse_cases.py",
                                    HERE / "scan_beacon_cases" / f"{args.name}.json") if path.is_file()]
    if TARGETS[args.name][3] in BTDM_SEARCH_FAMILIES:
        from btdm_world import STREAMS
        if args.name in STREAMS:
            tools.append(HERE / "btdm_world.py")
        # libbtdm_app: the searched cases this body replays (case_search.py).
        tools += [path for path in (HERE / "btdm_cases" / f"{args.name}.json", HERE / "btdm_live_args.json") if path.is_file()]
        # BT screen (i) (bt-audit): the conditions targets.cases() attaches, and their realizer
        tools += [HERE / "btdm_stub_returns.json", HERE / "btdm_stub_callers.json", HERE / "btdm_stub_coupling.json",
                  HERE / "label_realize.py"]
        # BT screens (ii) and (iii) (bt-screen2): caller-argument sites and global writer sets
        tools += [HERE / "btdm_caller_args.json", HERE / "btdm_global_writers.json"]
        # BT pointer-field screen (bt-ptrscreen): its table
        tools += [HERE / "btdm_ptr_fields.json"]
        if btdm_app_fixtures.path(args.name):
            # the body's module and every sibling module it imports, transitively (ruling 2026-12-22)
            tools += [btdm_app_fixtures.HERE / "__init__.py", *btdm_app_fixtures.paths(args.name)]
    if TARGETS[args.name][3] in ("wave43", "wave44"):
        # libphy domain screens (targets._phy_stub_domain): stub result sets and ranges, the callers table,
        # and screen (ii)'s argument table (tools/phy_caller_args.py)
        tools += [HERE / "phy_stub_returns.py", HERE / "phy_stub_callers.json", HERE / "phy_caller_args.json"]
        # the pointer-field screen (phy-ptrscreen): its table and the realization it runs under
        tools += [HERE / "phy_ptr_fields.json", HERE / "label_realize.py"]
    if TARGETS[args.name][3] == "wave48":
        # libespnow (evidence/c3-snowball-02): the family's callback models and the searched
        # cases this body replays (espnow_cases/<name>.json, case_search.py).
        tools += [path for path in (HERE / "wave48_callbacks.py", HERE / "espnow_cases" / f"{args.name}.json")
                  if path.is_file()]
    tools += [HERE.parents[1] / "tools" / "leaf-campaign" / path for path in ("verify.py", "packet.py", "cases.py", "support.S")]
    _, _, arch_sha = archive_for(TARGETS[args.name][0], TARGETS[args.name][3])
    receipt = dict(function=args.name, archive_sha256=arch_sha, member=TARGETS[args.name][0],
                   section=".text." + args.name, emulator="unicorn " + shared.uc.__version__,
                   oracle_files={str(path.relative_to(repo)): hashlib.sha256(path.read_bytes()).hexdigest()
                                 for path in tools})
    if rom_real.callees(args.name, TARGETS[args.name][3]):
        # Opted-in targets also depend on the ROM-real pass and its classification.
        for path in (HERE / "rom_real.py", HERE / "rom_image.py", HERE.parents[1] / "tools" / "rom-survey" / "rom_exec.json"):
            receipt["oracle_files"][str(path.relative_to(repo))] = hashlib.sha256(path.read_bytes()).hexdigest()
    if args.candidate:
        receipt["source_sha256"] = hashlib.sha256(args.candidate.read_bytes()).hexdigest()
    try:
        if args.candidate_object:
            receipt["candidate_build"] = candidate_input.validate_rust_manifest(
                args.candidate_manifest, args.candidate_object, repo, args.name)
            receipt["candidate_build_manifest_sha256"] = hashlib.sha256(
                args.candidate_manifest.read_bytes()).hexdigest()
            receipt["candidate_object_sha256"] = hashlib.sha256(
                args.candidate_object.read_bytes()).hexdigest()
        with tempfile.TemporaryDirectory() as work:
            code = evaluate(Path(work), args.name, args.candidate, receipt, args.candidate_object)
    except (ValueError, OSError, json.JSONDecodeError, subprocess.SubprocessError, shared.uc.UcError) as exc:
        receipt["diagnostic"] = str(exc)
        code = 1
    no_candidate = args.candidate is None and args.candidate_object is None
    receipt["outcome"] = "preflight_pass" if code == 0 and no_candidate else OUTCOMES[code]
    content = json.dumps(receipt, indent=2, default=_receipt_json) + "\n"
    if args.case_edges:
        args.case_edges.write_text(json.dumps({"function": args.name, "cases": CASE_EDGES}, indent=1) + "\n")
    if args.receipt:
        args.receipt.write_text(content)
    else:
        print(content, end="")
    raise SystemExit(code)


def _receipt_json(value):
    """Receipt diagnostics can carry raw log arguments (bytes); write them as hex
    instead of failing, which would leave the grade without a receipt."""
    if isinstance(value, (bytes, bytearray, memoryview)):
        return bytes(value).hex()
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


if __name__ == "__main__":
    main()
