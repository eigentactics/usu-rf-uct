#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.32", "unicorn==2.1.4"]
# ///
"""Case search for libbtdm_app_flash.a bodies without a hand-written fixture (wave59).

Same method as case_search.py, on verify_btdm_flash.py's own machine (FlashMachine):
start from the verifier's generic cases, mutate what a retail run actually reads, and keep
a mutated case only when retail returns cleanly, stays inside the domain below and reaches
a conditional-branch outcome no earlier case reached. Comparison operands seen at each
branch feed the mutation values (CmpLog-style). Retail alone chooses cases; the ledger C is
run on each kept case only to report divergences.

Supported input domain (README: evidence/search-btflash/README.md):
  * arguments, classified from the ledger C's prototype (type, then NAME_CLASSES): pointers
    keep a fixture buffer (never NULL, never a made-up address); callbacks keep the base
    value; activity/link/sync indexes and handles take 0..BLE_ACTIVITY_MAX-1
    (CONFIG_BT_CTRL_BLE_MAX_ACT, default 6); lengths, sizes and offsets 0..255; task/message
    ids and opcodes 16 bits, chosen from the values the body compares them with; status,
    reason, mode, type, state, role, PHY and flag codes 8 bits; bool/8/16-bit parameters stay
    inside their type; other scalars any 32-bit value. A body whose prototype does not parse
    keeps its arguments.
  * any value of a byte/half/word the body reads in the fixture's RAM, member storage or
    MMIO (an absolute patch, as fixtures' "abs"), except words holding a pointer (code,
    callback stubs, function tables, RAM) outside the argument buffers: pointers keep the
    fixture's well-formed graph, or a RAM pointer becomes NULL (an idle environment, an empty link).
  * any callee result 0..0xffff (ret_by_cb), per call (a pointer result is then NULL or
    faults; a result dereferenced near 0x10000 reads .text and is rejected);
    allocators and table getters keep the fixture's buffer (FIXED_CB).
  * the MMIO fill seed.
  * with --seeds, a body's structure seeds (SEEDS): an environment pointer at a well-formed
    structure in the arena's free top, or NULL for an idle activity, and allocator/getter
    results at seed blocks. Seed pointers are the only pointer values a case may add.
Rejected: retail faults, runs past the instruction budget, loads data from .text (a made-up
pointer landing in code, where the two images differ), or calls r_assert_err / r_assert_param (the controller's own invariant checks: such an input is one no real caller
passes).

  uv run --script oracle/rv32/btdm_flash_search.py FN [--seconds S] [--write] [--seeds --resume]
  uv run --script oracle/rv32/btdm_flash_search.py --all -j N [--seconds S] --write --out DIR
"""
import argparse
import importlib.util
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
_spec = importlib.util.spec_from_file_location("verify_btdm_flash", HERE / "verify_btdm_flash.py")
VB = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(VB)
uc, rv, w59, fx = VB.uc, VB.rv, VB.w59, VB.fx
ARENA = VB.ARENA
# A kept case returns within this many instructions (the verifier allows 200000): a mutated
# case that spins on a stub until the verifier's budget only costs time.
VB.INSN_BUDGET = 30000

# Lane A is hand-crafting fixtures for these (channel #226); never searched here.
LANE_A_HELD = {"r_llc_loc_phy_upd_proc_continue_hack", "f_hci_le_set_ext_adv_data_cmd_handler",
               "f_hci_le_set_ext_adv_en_cmd_handler", "f_lld_adv_rep_ind_handler_hack", "btdm_controller_init"}
BLE_ACTIVITY_MAX = 6
ASSERTS = ("r_assert_err", "r_assert_param")
FIXED_CB = set(ASSERTS) | {"__popcountsi2", "__clzsi2", "esp_log_write", "esp_log_writev", "ets_printf",
                           "printf", "puts", "putchar", "snprintf", "vsnprintf",
                           # Allocators and table getters: never NULL in firmware (ke_malloc asserts).
                           "r_ke_msg_alloc", "r_ke_malloc", "r_emi_get_mem_addr_by_offset", "r_ble_ll_qa_config_get",
                           "r_rf_pwr_tbl_get", "r_btdm_vnd_ol_task_env_get"}
READ_REGIONS = ((ARENA, ARENA + 0x60000), (0x3fca0000, 0x3fd00000), (0x3f600000, 0x3f604000),
                (0x60000000, 0x60044000), (0x600c0000, 0x600c4000)) + tuple((p, p + 0x1000) for p in fx.MMIO_PAGES)
POINTER = ((0x10000, 0x40000), (0x100000, 0x101000), (ARENA, ARENA + 0x60000), (0x3fca0000, 0x3fd00000),
           (0x3f600000, 0x3f604000), (VB.STACK, VB.STACK + 0x4000), (0x60000000, 0x60044000))
INTERESTING = (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 15, 16, 31, 32, 63, 64, 100, 127, 128, 200, 251, 255, 256,
               1000, 0x7fff, 0x8000, 0xffff, 0x40000, 0x7fffffff, 0x80000000, 0xfffffffe, 0xffffffff)
# Argument classes by C parameter name (targets/esp32c3/baseline/main/btdm_flash_helpers prototypes).
NAME_CLASSES = (
    (re.compile(r"^(src_id|dest_id|opcode|msgid|msg_id|task\w*)$"), ("id16",)),
    (re.compile(r"^(callback|cb|func\w*|handler)$"), ("keep",)),
    (re.compile(r"(link_id|activity|actv|act_?id|act_?idx|sync_id|^id$|^idx$|^index$|^link$|conidx|con_?idx|conhdl|con_?hdl|handle)"), ("idx",)),
    (re.compile(r"(length|^len$|_len$|size|offset)"), ("len",)),
    (re.compile(r"(status|reason|error|mode|enable|type|state|proc_id|role|phy|flag)"), ("bits", 8, False)),
    (re.compile(r"(ptr|addr|buf|param|data|packet|indication|^ind$|cmd|desc|hdr|pkt|env|list|elt|event_p)"), ("ptr",)),
)


# Per-body structure seeds (opt-in, pass 2). Most bodies the first pass could not open read a
# pointer that the fixture leaves at the shared fill (ENV_BUF, whose words are themselves
# pointers, so the search may not rewrite them) where firmware has a structure of the right
# type. A seed lays out such a structure in the free top of the compared arena (SEED_AREA,
# above the generic buffers) and points the body's pointer at it; the search then starts from
# the seed as from a generic case, and every case it keeps carries the seed's words in "abs".
# The seed's own pointer words are guarded (never mutated); its scalar words are search
# inputs like any other read. A seed is
#   base     generic case it extends (memory, flags)
#   args     {index: value} argument overrides (a pointer argument may point into the seed)
#   classes  {index: class} argument class overrides (the ledger C names it a0..a3)
#   words    {address: u32}, bytes {address: hex}   absolute patches (pointer words guarded)
#   fill     [(start, size, u32)]  words laid out but left to the search (it may scalarise them)
#   ret_by_cb, seed  as in a case
# Addresses come from sym() (the arena slot the verifier gives a retail global) and SEED_AREA.
SEED_AREA = ARENA + 0x3200   # GENERIC_BUFS end at ARENA + 0x3100; the arena is 0x4000 bytes
assert VB.GENERIC_BUFS[-1] + 0x180 <= SEED_AREA and SEED_AREA + 0xe00 <= ARENA + VB.ARENA_BYTES


def sym(name, off=0):
    return ARENA + w59.LAYOUT[name][1] + off


def _seeds():
    S = SEED_AREA
    OUT, S1, S2, S3 = S, S + 0x100, S + 0x400, S + 0x800   # 0x100, 0x300, 0x400, 0x600 bytes
    out = {}

    def slots(name, value, n=BLE_ACTIVITY_MAX):
        return {sym(name, 4 * i): value for i in range(n)}

    def variants(base_spec, struct=S1, size=0x300, inner=S2):
        """The structure zero-filled, and with every word pointing at a zeroed inner structure
        (the search then turns the scalar fields into scalars; the pointer fields stay)."""
        zero = dict(base_spec)
        filled = dict(base_spec, fill=[(struct, size, inner)])
        return [zero, filled]

    # flash.o: flash_env word 0 is the emulated flash buffer the byte writer stores into
    # (r_flash_init sets it from the NVDS area); NULL in the fixture, so retail faulted on
    # the first store of the identify sequence.
    out["r_flash_identify"] = [dict(base=0, args={0: S + 0x100}, words={sym("flash_env"): S})]
    # lld_scan.o: lld_scan_env is the scan environment table (one pointer per activity);
    # entry a0 is a scan environment whose byte 61 is the current PDU state (0..3).
    # a3 is the caller's rx descriptor output (lld_scan_process_pkt_rx: a stack struct).
    out["r_lld_scan_process_pkt_rx_ext_adv"] = [
        dict(base=0, args={0: 0, 1: 7, 2: 0, 3: S + 0x100}, classes={3: ("ptr",)},
             words={sym("lld_scan_env"): S + 0x40, S + 0x40: S + 0x80}, bytes={S + 0x80 + 61: f"{st:02x}"})
        for st in range(4)]
    # *_start: the activity is idle (its environment pointer NULL) and r_ke_malloc returns a
    # fresh block for the environment (and the next allocation); the HCI layer's parameter
    # block is the generic buffer.
    out["r_lld_scan_start"] = [dict(base=0, args={0: a}, words={sym("lld_scan_env"): 0},
                                    ret_by_cb={"r_ke_malloc": [S1, S2, S3]}) for a in (0, 1)]
    out["r_lld_per_adv_start"] = [dict(base=0, args={0: a}, words=slots("lld_per_adv_env", 0),
                                       ret_by_cb={"r_ke_malloc": [S1, S2, S3]}) for a in (0, 1)]
    # r_lld_sync_start(activity, params): the C names the index void *activity; it is a
    # sync index (lld_sync_env[activity]). r_sdk_config_get_opts returns the option block.
    # Option byte 13 is the number of sync slots (BLE_ACTIVITY_MAX here).
    # params word 0 points at the periodic advertiser's sync info (lbu 2 / lhu 0 of it).
    out["r_lld_sync_start"] = [dict(base=0, args={0: a, 1: OUT}, classes={0: ("idx",)},
                                    words={**slots("lld_sync_env", 0), OUT: OUT + 0x80},
                                    bytes={S3 + 13: f"{BLE_ACTIVITY_MAX:02x}"},
                                    ret_by_cb={"r_ke_malloc": [S1, S2], "r_sdk_config_get_opts": S3})
                               for a in (0, 1)]
    # Base 1: callee results default to a pointer (r_sdk_config_get_opts_ext's block).
    out["r_lld_init_start"] = variants(dict(base=1, words={sym("lld_init_env"): 0, sym("p_lld_env"): S3},
                                            ret_by_cb={"r_ke_malloc": [S1, S2]}), struct=S3, size=0x600, inner=S2)
    # Running activities: the environment pointer leads to a live environment.
    out["r_lld_con_sched_hack"] = variants(dict(base=0, args={0: 0}, words=slots("lld_con_env", S1)))
    out["r_lld_adv_frm_isr"] = variants(dict(base=0, args={0: 0}, words=slots("lld_adv_env", S1)))
    # The received PDU: r_emi_get_mem_addr_by_offset(0x1000) is the exchange memory's rx
    # descriptor area; descriptor 0 (p_lld_env byte 216 = current rx index) holds a
    # CONNECT_IND (header type 5), the only PDU the controller routes here.
    out["r_lld_adv_pkt_rx_connect_ind_hack"] = variants(
        dict(base=0, args={0: 0}, words={sym("p_lld_env"): S1, **slots("lld_adv_env", S3)},
             bytes={OUT + 4: "05"}, ret_by_cb={"r_emi_get_mem_addr_by_offset": OUT}))
    out["f_hci_le_ext_create_con_cmd_handler"] = variants(
        dict(base=0, words={sym("p_llm_env"): S1}, ret_by_cb={"r_sdk_config_get_opts": S3}))
    return out


SEEDS = _seeds()

# Automatic structure seeds (pass 3, --auto-seeds; ledger-truth item 3 phase B, ruling #1166).
# Pass 2's hand seeds all follow one pattern: the body's first tests read a global (a
# w59.LAYOUT slot) that still holds the shared fill (ENV_BUF, or ENV_BUF+0x400 inside it)
# where firmware keeps a pointer to a structure of the right type. Discovery reads that off
# the generic runs: Searcher.guard lists, in first-read order, every pointer word a run read;
# the ones that are LAYOUT slots holding the shared fill are the seed slots. Each slot gets pass
# 2's variants (NULL: an idle activity or empty environment; a zeroed structure; a structure
# whose words point at a zeroed inner one). lld_* slots are per-activity tables and get all
# BLE_ACTIVITY_MAX entries; others are single pointers. Getters and allocators the body calls
# return a zeroed seed block. Hand SEEDS take precedence. The domain is pass 2's: seed pointers
# into SEED_AREA are the only pointer values a case may add.
AUTO_SEED_LIMIT = 3
AUTO_GETTERS = ("r_ke_malloc", "r_sdk_config_get_opts", "r_emi_get_mem_addr_by_offset")
_LAYOUT_SPANS = sorted((ARENA + off, ARENA + off + size, name) for name, (_s, off, size) in w59.LAYOUT.items())


def layout_slot(addr):
    """(LAYOUT name, byte offset) of the slot holding addr, or None."""
    for lo, hi, name in _LAYOUT_SPANS:
        if lo <= addr < hi:
            return name, addr - lo
    return None


def shared_fill(value):
    """A pointer the fixture's shared fill leaves where firmware keeps a real one."""
    return value in (w59.ENV_BUF, w59.ENV_BUF + 0x400)


def is_table(name, off):
    """A per-activity table entry (lld_*_env[i]): its seed sets every entry, so one slot covers it."""
    return name.startswith("lld_") and off < 4 * BLE_ACTIVITY_MAX and w59.LAYOUT[name][2] >= 4 * BLE_ACTIVITY_MAX


def discover_slots(guard, called, null_slots=(), limit=AUTO_SEED_LIMIT):
    """([(LAYOUT name, offset)], [getter]) from a Searcher's guard map (first-read order), the
    callees the generic runs called, and the NULL slots read by generic cases that faulted."""
    slots = []
    for name, off in null_slots:
        hit = (name, 0) if is_table(name, off) else (name, off)
        if hit not in slots and len(slots) < limit:
            slots.append(hit)
    for addr, value in guard.items():
        if not shared_fill(value):
            continue
        hit = layout_slot(addr)
        if hit and is_table(*hit):
            hit = (hit[0], 0)
        if hit and hit not in slots and len(slots) < limit:
            slots.append(hit)
            if len(slots) == limit:
                break
    return slots, [g for g in AUTO_GETTERS if g in called]


def auto_seed_specs(slots, getters):
    """Pass 2's seed variants for the discovered slots (see above)."""
    S = SEED_AREA
    S1, S2, S3 = S + 0x100, S + 0x400, S + 0x800
    rbc = {g: S3 for g in getters}
    specs = []
    for name, off in slots:
        table = is_table(name, off)

        def words(value):
            if table:
                return {sym(name, 4 * i): value for i in range(BLE_ACTIVITY_MAX)}
            return {sym(name, off & ~3): value}
        for spec in (dict(base=0, words=words(0)), dict(base=0, words=words(S1)),
                     dict(base=0, words=words(S1), fill=[(S1, 0x300, S2)])):
            if rbc:
                spec["ret_by_cb"] = dict(rbc)
            specs.append(spec)
    if not specs and rbc:
        specs.append(dict(base=0, ret_by_cb=dict(rbc)))
    return specs


def spec_words(specs):
    """{address: value} of the pointer words specs lay out (allowed in a stored case)."""
    out = {a: v for spec in specs for a, v in spec.get("words", {}).items() if is_pointer(v)}
    for spec in specs:
        for start, size, word in spec.get("fill", ()):
            out.update({a: word for a in range(start, start + size, 4)})
    return out


def seed_entry(fn, spec, generic, classes):
    """(corpus pick, extra classes, guarded words) for one seed."""
    bi = spec.get("base", 0)
    args = list(generic[bi][0])
    for i, v in spec.get("args", {}).items():
        args += [0] * (i + 1 - len(args))
        args[i] = v
    patches = {}
    for a, v in spec.get("words", {}).items():
        for k, b in enumerate(v.to_bytes(4, "little")):
            patches[a + k] = b
    for start, size, word in spec.get("fill", ()):
        for a in range(start, start + size, 4):
            for k, b in enumerate(word.to_bytes(4, "little")):
                patches[a + k] = b
    for a, h in spec.get("bytes", {}).items():
        for k, b in enumerate(bytes.fromhex(h)):
            patches[a + k] = b
    guarded = {a: v for a, v in spec.get("words", {}).items() if is_pointer(v)}
    return (bi, tuple(args), spec.get("seed", generic[bi][2]), patches, dict(spec.get("ret_by_cb", {}))), guarded


def in_bufs(a):
    """The generic cases' argument buffers: the data a caller passes (HCI parameters, PDU
    descriptors). Their words may take any value, pointer-filled ones included."""
    return any(b <= a < b + 0x160 for b in VB.GENERIC_BUFS)


def text_range(elf):
    from elftools.elf.elffile import ELFFile
    with open(elf, "rb") as f:
        sec = ELFFile(f).get_section_by_name(".text")
        return sec["sh_addr"], sec["sh_addr"] + sec["sh_size"]


def watch_text(machine, elf):
    """Flag a data load from .text: a made-up pointer (a callee result or patched word near
    0x10000) that lands in code, where retail and candidate images differ."""
    lo, hi = text_range(elf)
    machine.text_read = False

    def hook(cpu, access, address, size, value, _):
        machine.text_read = True
    machine.cpu.hook_add(uc.UC_HOOK_MEM_READ, hook, begin=lo, end=hi - 1)


def is_pointer(v):
    return any(lo <= v < hi for lo, hi in POINTER)


def ledger_bodies():
    """{fn: (key, member, section, source)} for every graded body of the archive, as regress.py
    plans them."""
    ledger = json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"]
    out = {}
    for key, e in ledger.items():
        if e.get("archive") != "libbtdm_app_flash.a" or not e.get("branch_coverage") or not e.get("source"):
            continue
        sec = e.get("section", "")
        fn = key.split("::", 1)[-1].split("@")[0] if sec.startswith(".iram1") else \
            next((sec[len(p):] for p in (".text.", ".iram1.") if sec.startswith(p)), key.split("::", 1)[-1].split("@")[0])
        b, t = map(int, e["branch_coverage"].split("/"))
        out[fn] = dict(key=key, member=e["member"], section=sec, source=e["source"], both=b, total=t)
    return out


def searchable(fn):
    return fn not in fx.FIXTURED and fn not in LANE_A_HELD


def arg_classes(source, fn):
    """Per-argument class from the C prototype: ('ptr',), ('idx',), ('bits', n, signed), ('u32',).
    None when the prototype does not parse (the arguments are then kept)."""
    text = Path(source).read_text()
    m = re.search(r"\b" + re.escape(fn) + r"\s*\(([^)]*)\)\s*\{", text)
    if not m:
        return None
    params = [p.strip() for p in m.group(1).replace("\n", " ").split(",") if p.strip()]
    if params in ([], ["void"]):
        return []
    out = []
    for p in params:
        if p == "...":
            return None
        name = re.sub(r"\[.*\]", "", p).split()[-1].lstrip("*")
        named = next((c for rx, c in NAME_CLASSES if rx.search(name)), None)
        if "*" in p:
            out.append(("ptr",))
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


def clamp(cls, v, i):
    v &= 0xffffffff
    if cls[0] == "ptr":
        return v if is_pointer(v) and v >= ARENA else VB.GENERIC_BUFS[i % len(VB.GENERIC_BUFS)]
    if cls[0] == "idx":
        return v if v < BLE_ACTIVITY_MAX else v % BLE_ACTIVITY_MAX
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
    return v


class Searcher:
    def __init__(self, workdir, fn):
        self.fn = fn
        self.m = VB.FlashMachine(workdir / "retail.elf", fn)
        self.cand = VB.FlashMachine(workdir / "candidate.elf", fn)
        self.cand.init_secs = list(self.m.init_secs) + list(self.cand.init_secs)
        self.m.track_branches(workdir / "retail.elf")
        watch_text(self.m, workdir / "retail.elf")
        self.reads, self.guard, self.cmpvals, self.patched = {}, {}, set(), set()
        for lo, hi in READ_REGIONS:
            self.m.cpu.hook_add(uc.UC_HOOK_MEM_READ, self._read, begin=lo, end=hi - 1)
        self.ops = {}
        for pc in self.m.edges:
            insn = int.from_bytes(bytes(self.m.cpu.mem_read(pc, 4)), "little")
            self.ops[pc] = (8 + ((insn >> 7) & 7), 0) if insn & 3 != 3 else ((insn >> 15) & 31, (insn >> 20) & 31)
            self.m.cpu.hook_add(uc.UC_HOOK_CODE, self._cmp, begin=pc, end=pc)

    def _read(self, cpu, access, address, size, value, _):
        self.reads[address] = max(size, self.reads.get(address, 0))
        w = address & ~3
        if w not in self.guard and w not in self.patched and not in_bufs(w):
            v = int.from_bytes(bytes(cpu.mem_read(w, 4)), "little")
            if is_pointer(v):
                self.guard[w] = v

    def _cmp(self, cpu, address, size, _):
        for r in self.ops[address]:
            self.cmpvals.add((cpu.reg_read(rv.UC_RISCV_REG_X0 + r) if r else 0) & 0xffffffff)

    def try_case(self, run_args, patches, base=False):
        """(new_outcomes, result) or None when retail leaves the domain. A generic case is the
        verifier's own and is kept even when it asserts (it only seeds the search)."""
        before = {pc: set(e) for pc, e in self.m.edges.items()}
        self.reads = {}
        self.patched = {a & ~3 for a in patches}
        self.m.text_read = False
        try:
            result = self.m.checked_run(*run_args)
        except Exception:
            return None
        if not base and (self.m.text_read or any(c[0] in ASSERTS for c in result[3])):
            self.m.edges = before
            return None
        return sum(len(self.m.edges[pc] - before[pc]) for pc in before), result


def compare(cand, run_args, rr):
    """None, or the first difference between retail and the candidate (verify_one's order)."""
    try:
        cr = cand.run(*run_args)
    except Exception as e:
        return dict(what="candidate faulted", detail=str(e)[:200])
    aborted = bool(rr[3]) and rr[3][-1][0] in ASSERTS
    for i, what in ((3, "calls"), (0, "ret"), (2, "arena"), (4, "MMIO"), (5, "memory"), (1, "preserved registers")):
        if i == 1 and aborted:
            continue
        if rr[i] != cr[i]:
            d = dict(what=what)
            if i == 3:
                k = next((j for j in range(min(len(rr[3]), len(cr[3]))) if rr[3][j] != cr[3][j]),
                         min(len(rr[3]), len(cr[3])))
                d.update(first_call=k, retail=[str(c) for c in rr[3][max(0, k - 1):k + 3]],
                         candidate=[str(c) for c in cr[3][max(0, k - 1):k + 3]])
            elif i in (0, 1):
                d.update(retail=str(rr[i]), candidate=str(cr[i]))
            elif i == 2:
                o = next(j for j in range(len(rr[2])) if rr[2][j] != cr[2][j]) & ~3
                d.update(at=hex(ARENA + o), retail=rr[2][o:o + 8].hex(), candidate=cr[2][o:o + 8].hex())
            elif i == 5:
                d.update(at=hex(VB.wide_diff(rr[5], cr[5])))
            return d
    return None


def runs(patches):
    out = []
    for a in sorted(patches):
        if out and out[-1][0] + len(out[-1][1]) == a:
            out[-1][1].append(patches[a])
        else:
            out.append([a, bytearray([patches[a]])])
    return [[a, bytes(b).hex()] for a, b in out]


def seed_words(fn):
    """{address: value} of every pointer word a seed of FN lays out (allowed in a stored case)."""
    out = {a: v for spec in SEEDS.get(fn, ()) for a, v in spec.get("words", {}).items() if is_pointer(v)}
    for spec in SEEDS.get(fn, ()):
        for start, size, word in spec.get("fill", ()):
            out.update({a: word for a in range(start, start + size, 4)})
    return out


# Callee results (ret_by_cb) stay inside what the callee can return (rulings #1215, #1291). Only
# callees whose return width is confirmed from their RETAIL return paths in libbtdm_app_flash.a are
# confined to the values those paths can produce; every other callee is unknown-width and stays
# uncapped (0..0xffff). Evidence per callee:
RET_DOMAIN = {
    "r_sch_arb_insert": (0, 1),                      # +0x100 returns s1: .L90 li s1,1 / .L108 li s1,0
    "r_sch_arb_remove": (0, 2),                      # s0: li 0, or zext.b((a0^1)<<1) after the list extract
    "r_llm_activity_free_get": tuple(range(256)),    # s1: li 0 / li 7 / lbu / zext.b(s1+1)
    "lld_con_llcp_proc_type_get": tuple(range(256)), # lbu a0,13(a5); ret
    "r_llm_is_non_con_act_ongoing_check": (0, 1),    # li 0 / li 1 / andi a0,a0,1
}


def out_of_width(entry):
    """A stored case giving a retail-confirmed callee a result it cannot return."""
    for cb, v in (entry.get("ret_by_cb") or {}).items():
        domain = RET_DOMAIN.get(cb)
        if domain is not None and any(isinstance(x, int) and x not in domain for x in (v if isinstance(v, list) else [v])):
            return True
    return False


def forged_pointer(entry, generic, classes, allowed=None):
    """A stored case (from before the no-forged-pointer rule) whose mutated argument or
    patched word is a pointer value."""
    base = generic[entry["base"]][0]
    for i, v in enumerate(entry["args"]):
        cls = classes[i] if classes and i < len(classes) else ("u32",)
        if cls[0] not in ("ptr", "keep") and is_pointer(v) and (i >= len(base) or v != base[i]) \
                and not (v >= SEED_AREA and v < SEED_AREA + 0xe00):
            return True
    allowed = allowed or {}
    for a, h in entry.get("abs", ()):
        raw = bytes.fromhex(h)
        for k in range((-a) % 4, len(raw) - 3, 4):
            v = int.from_bytes(raw[k:k + 4], "little")
            if is_pointer(v) and allowed.get(a + k) != v:
                return True
    return False


def run_args_for(generic, entry):
    _a, mem, _s, z41, senv = generic[entry["base"]]
    patches = tuple((a, bytes.fromhex(h)) for a, h in entry.get("abs", ()))
    return (tuple(entry["args"]), mem, entry["seed"], z41, senv, False, patches, None, None,
            entry.get("ret_by_cb") or None)


def mutate(rng, s, pick, classes, called):
    bi, args, seed, patches, rbc = pick
    # Parameters past the generic four arrive as 0 (a4..a7 are cleared, then the stack).
    args = list(args) + [0] * max(0, len(classes) - len(args))
    patches, rbc = dict(patches), {k: (list(v) if isinstance(v, list) else v) for k, v in rbc.items()}
    pool = list(s.cmpvals)
    targets = [(a, n) for a, n in s.reads.items() if (a & ~3) not in s.guard]

    def value(cur, narrow=False):
        r = rng.random()
        if r < 0.35 and pool:
            v = (rng.choice(pool) + rng.choice((0, 0, 0, 1, -1))) & 0xffffffff
        elif r < 0.65:
            v = rng.choice(INTERESTING)
        elif r < 0.8:
            v = (cur + rng.choice((1, -1, 2, -2))) & 0xffffffff
        elif r < 0.9:
            v = cur ^ (1 << rng.randrange(32))
        else:
            v = rng.getrandbits(32)
        if narrow and v > 0xffff:
            v &= 0xffff
        # A mutated value never becomes a pointer (into code, stubs, tables or RAM): pointers
        # come only from the fixture (or become NULL), so no case aliases or forges a buffer.
        return 0 if is_pointer(v) else v

    for _ in range(rng.choice((1, 1, 1, 2, 2, 3, 4))):
        c = rng.random()
        if c < 0.12 and classes:
            i = rng.randrange(len(classes))
            if classes[i][0] == "idx":
                args[i] = rng.randrange(BLE_ACTIVITY_MAX)
            elif classes[i][0] == "id16":
                # Task and message ids, opcodes: one the body compares against (the ids its
                # dispatcher routes to it), or the base value.
                ids = [v for v in pool if v <= 0xffff]
                if ids:
                    args[i] = rng.choice(ids)
            elif classes[i][0] not in ("ptr", "keep"):
                args[i] = clamp(classes[i], value(args[i]), i)
        elif c < 0.17:
            seed = value(seed)
        elif c < 0.23:
            # A RAM pointer the run read becomes NULL: an idle environment (lld_scan_env before
            # a scan starts), an empty link, a callee that has not been registered. A NULL the
            # body dereferences or calls faults on retail, and such a case is never kept.
            ram = [w for w, v in s.guard.items() if v >= ARENA and any((w + k) in s.reads for k in range(4))]
            if ram:
                w = rng.choice(ram)
                for k in range(4):
                    patches[w + k] = 0
        elif c < 0.40 and called:
            cb = rng.choice(called)
            n = rng.choice((1, 1, 2, 3))
            vals = [value(0, narrow=True) for _ in range(n)]
            if cb in RET_DOMAIN:   # a result the callee can return (retail-confirmed)
                vals = [v if v in RET_DOMAIN[cb] else rng.choice(RET_DOMAIN[cb]) for v in vals]
            rbc[cb] = vals[0] if n == 1 else vals
        elif targets:
            addr, size = rng.choice(targets)
            if rng.random() < 0.3:
                addr, size = addr & ~3, 4
            if any((a & ~3) in s.guard for a in range(addr, addr + size)):
                continue
            cur = int.from_bytes(bytes(s.m.cpu.mem_read(addr, size)), "little")
            v = value(cur) & ((1 << (8 * size)) - 1)
            for k, b in enumerate(v.to_bytes(size, "little")):
                patches[addr + k] = b
    return bi, tuple(args), seed, patches, rbc


def search(fn, info, seconds, seed, stale_limit, resume=None, use_seeds=False, auto_seeds=False, discover_only=False):
    rng = random.Random(seed)
    seed_rejects = []
    classes = arg_classes(ROOT / info["source"], fn)
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        st, msg = VB.build_pair(d, fn, info["member"], ROOT / info["source"], info["section"])
        if st != "ok":
            return dict(function=fn, error=f"{st}: {msg}")
        s = Searcher(d, fn)
        generic = VB.generic_cases()
        corpus, base_ok = [], []
        null_slots = []
        for bi, (args, mem, sd, z41, senv) in enumerate(generic):
            got = s.try_case((args, mem, sd, z41, senv), {}, base=True)
            if got is None:
                # A generic case that faults: the LAYOUT words it read as NULL are where firmware
                # keeps a pointer the fixture never set (flash_env), candidate seed slots.
                for a in s.reads:
                    w = a & ~3
                    hit = layout_slot(w)
                    if hit and hit not in null_slots and not int.from_bytes(bytes(s.m.cpu.mem_read(w, 4)), "little"):
                        null_slots.append(hit)
                continue
            base_ok.append(bi)
            called = sorted({c[0] for c in got[1][3] if c[0] not in FIXED_CB})
            corpus.append(((bi, tuple(args), sd, {}, {}), dict(s.reads), called))
        start = sum(len(e) == 2 for e in s.m.edges.values())
        total = len(s.m.edges)
        seed_specs = list(SEEDS.get(fn, ())) if use_seeds else []
        discovered = ([], [])
        if discover_only or (auto_seeds and fn not in SEEDS):
            discovered = discover_slots(dict(s.guard), {c for _p, _r, called in corpus for c in called}, null_slots)
            if discover_only:
                return dict(function=fn, auto_slots=[f"{n}+{o:#x}" for n, o in discovered[0]],
                            auto_getters=discovered[1])
            seed_specs = auto_seed_specs(*discovered)
        if not corpus and not seed_specs:
            return dict(function=fn, error="no generic case runs cleanly on retail", total=total)
        allowed = {**seed_words(fn), **spec_words(seed_specs)}
        accepted = []
        if resume:
            for entry in resume:
                if forged_pointer(entry, generic, classes, allowed) or out_of_width(entry):
                    continue
                ra = run_args_for(generic, entry)
                got = s.try_case(ra, {a + k: b for a, h in entry.get("abs", ()) for k, b in enumerate(bytes.fromhex(h))})
                if got is None:
                    continue
                accepted.append(entry)
                called = sorted({c[0] for c in got[1][3] if c[0] not in FIXED_CB})
                pt = {a + k: b for a, h in entry.get("abs", ()) for k, b in enumerate(bytes.fromhex(h))}
                corpus.append(((entry["base"], tuple(entry["args"]), entry["seed"], pt, entry.get("ret_by_cb") or {}),
                               dict(s.reads), called))
        # Seeds after the stored cases, so a replay keeps every stored case that still adds.
        for spec in seed_specs:
            pick, guarded = seed_entry(fn, spec, generic, classes)
            for i, c in spec.get("classes", {}).items():
                if classes is not None and i < len(classes):
                    classes[i] = tuple(c)
            s.guard.update(guarded)
            bi, args, sd, patches, rbc = pick
            _a, mem, _s, z41, senv = generic[bi]
            ra = (args, mem, sd, z41, senv, False, tuple((a, bytes.fromhex(h)) for a, h in runs(patches)),
                  None, None, rbc or None)
            # Like a generic case, a seed that asserts still seeds the search (the mutations
            # then fix the field that tripped the check), but it is not itself a case.
            before = {pc: set(e) for pc, e in s.m.edges.items()}
            got = s.try_case(ra, patches, base=True)
            if got is None:
                seed_rejects.append(spec)
                continue
            called = sorted({c[0] for c in got[1][3] if c[0] not in FIXED_CB})
            corpus.append((pick, dict(s.reads), called))
            if s.m.text_read or any(c[0] in ASSERTS for c in got[1][3]):
                s.m.edges = before
                seed_rejects.append(spec)
            elif got[0]:
                entry = dict(base=bi, args=list(args), seed=sd, abs=runs(patches))
                if rbc:
                    entry["ret_by_cb"] = rbc
                accepted.append(entry)
        if classes is not None:
            nargs = len(classes)
        t0, stale, it, rejected = time.monotonic(), 0, 0, 0
        while time.monotonic() - t0 < seconds and stale < stale_limit:
            if all(len(e) == 2 for e in s.m.edges.values()):
                break
            it += 1
            pick, reads, called = corpus[-1 - min(int(rng.expovariate(0.15)), len(corpus) - 1)] \
                if rng.random() < 0.6 else rng.choice(corpus)
            s.reads = reads
            bi, args, sd, patches, rbc = mutate(rng, s, pick, classes or [], called)
            if classes is not None:
                args = tuple(clamp(classes[i], args[i], i) if i < nargs else args[i] for i in range(len(args)))
            _a, mem, _s, z41, senv = generic[bi]
            ra = (args, mem, sd, z41, senv, False, tuple((a, bytes.fromhex(h)) for a, h in runs(patches)),
                  None, None, rbc or None)
            got = s.try_case(ra, patches)
            if got is None:
                rejected += 1
                continue
            if not got[0]:
                stale += 1
                continue
            stale = 0
            called2 = sorted({c[0] for c in got[1][3] if c[0] not in FIXED_CB})
            corpus.append(((bi, args, sd, patches, rbc), {**reads, **s.reads}, called2))
            entry = dict(base=bi, args=list(args), seed=sd)
            if patches:
                entry["abs"] = runs(patches)
            if rbc:
                entry["ret_by_cb"] = rbc
            accepted.append(entry)
        searched_both = sum(len(e) == 2 for e in s.m.edges.values())
    rep = replay(fn, info, accepted)
    return dict(function=fn, key=info["key"], total=total, both_before=start, both_search=searched_both,
                ledger_before=info["both"], arg_classes=classes, base_ok=base_ok, iterations=it, rejected=rejected,
                seeds=len(seed_specs), seed_rejects=len(seed_rejects),
                auto_slots=[f"{n}+{o:#x}" for n, o in discovered[0]], auto_getters=discovered[1],
                seconds=round(time.monotonic() - t0, 1), **rep)


def replay(fn, info, cases):
    """The verifier's view: fresh images, generic cases then the kept cases in order. Keeps only
    cases that still reach a new outcome there; records every divergence."""
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        st, msg = VB.build_pair(d, fn, info["member"], ROOT / info["source"], info["section"])
        if st != "ok":
            return dict(error=f"replay {st}: {msg}")
        m = VB.FlashMachine(d / "retail.elf", fn)
        cand = VB.FlashMachine(d / "candidate.elf", fn)
        cand.init_secs = list(m.init_secs) + list(cand.init_secs)
        m.track_branches(d / "retail.elf")
        watch_text(m, d / "retail.elf")
        generic = VB.generic_cases()
        base_div = []
        for idx, ra in enumerate(generic):
            try:
                rr = m.checked_run(*ra)
            except Exception:
                continue
            dd = compare(cand, ra, rr)
            if dd:
                base_div.append(dict(case=idx, diagnostic=dd))
        kept, divs = [], []
        for entry in cases:
            ra = run_args_for(generic, entry)
            before = {pc: set(e) for pc, e in m.edges.items()}
            m.text_read = False
            try:
                rr = m.checked_run(*ra)
            except Exception:
                continue
            if m.text_read or any(c[0] in ASSERTS for c in rr[3]):
                m.edges = before
                continue
            new = sorted(hex(t - m.entry) for pc in before for t in m.edges[pc] - before[pc])
            if not new:
                continue
            dd = compare(cand, ra, rr)
            if dd:
                divs.append(dict(case=len(kept), diagnostic=dd))
            kept.append({**entry, "new_outcomes": new})
        both = sum(len(e) == 2 for e in m.edges.values())
        unreached = sorted(hex(pc - m.entry) for pc, e in m.edges.items() if len(e) != 2)
    return dict(both_after=both, cases=kept, new_cases=len(kept), unreached=unreached,
                base_divergences=base_div, divergences=divs)


def write_cases(fn, row, directory):
    path = directory / f"{fn}.json"
    if not row.get("cases"):
        path.unlink(missing_ok=True)
        return
    doc = dict(function=fn, generator="btdm_flash_search.py", ledger_key=row["key"],
               domain="evidence/search-btflash/README.md",
               branch_outcomes=f"{row['both_before']}/{row['total']} -> {row['both_after']}/{row['total']} both ways",
               arg_classes=row["arg_classes"], cases=row["cases"])
    path.write_text(json.dumps(doc, indent=1) + "\n")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("names", nargs="*")
    p.add_argument("--all", action="store_true", help="every searchable body with unreached outcomes")
    p.add_argument("-j", "--jobs", type=int, default=int(os.environ.get("TESTQ_JOBS", os.cpu_count() or 4)))
    p.add_argument("--seconds", type=float, default=120)
    p.add_argument("--stale", type=int, default=20000)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--min-gap", type=int, default=1, help="--all: only bodies with at least this many outcomes left")
    p.add_argument("--shard", default="0/1", help="--all: I/N, every N-th body from the I-th")
    p.add_argument("--resume", action="store_true", help="start from the stored case file")
    p.add_argument("--resume-dir", type=Path, help="--resume from this directory (default --case-dir)")
    p.add_argument("--write", action="store_true")
    p.add_argument("--seeds", action="store_true", help="start from the body's structure seeds (SEEDS) as well")
    p.add_argument("--discover", action="store_true",
                   help="print each named body's discovered seed slots and getters as JSON, and exit (no search)")
    p.add_argument("--auto-seeds", action="store_true",
                   help="for a body without hand SEEDS, discover its seed slots from the generic runs (pass 3)")
    p.add_argument("--case-dir", type=Path, default=VB.CASE_DIR)
    p.add_argument("--out", type=Path, default=ROOT / "local/btflash-search")
    p.add_argument("--summary", type=Path, help="single body: summary JSON path")
    a = p.parse_args()
    bodies = ledger_bodies()
    if a.discover:
        for fn in a.names:
            print(json.dumps(search(fn, bodies[fn], 0, a.seed, a.stale, discover_only=True)), flush=True)
        return
    if a.all or len(a.names) != 1:
        names = a.names or sorted((fn for fn, b in bodies.items() if searchable(fn) and b["total"] - b["both"] >= a.min_gap),
                                  key=lambda fn: bodies[fn]["both"] - bodies[fn]["total"])
        si, sn = map(int, a.shard.split("/"))
        names = names[si::sn]
        a.out.mkdir(parents=True, exist_ok=True)
        pending, running, rows = list(names), {}, []
        while pending or running:
            while pending and len(running) < a.jobs:
                fn = pending.pop(0)
                argv = [sys.executable, "-B", str(Path(__file__)), fn, "--seconds", str(a.seconds), "--stale", str(a.stale),
                        "--seed", str(a.seed), "--summary", str(a.out / f"{fn}.json"), "--case-dir", str(a.case_dir)]
                argv += ["--write"] * a.write + ["--resume"] * a.resume + ["--seeds"] * a.seeds + ["--auto-seeds"] * a.auto_seeds
                if a.resume_dir:
                    argv += ["--resume-dir", str(a.resume_dir)]
                running[fn] = subprocess.Popen(argv, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            for fn, proc in list(running.items()):
                if proc.poll() is None:
                    continue
                _out, err = proc.communicate()
                path = a.out / f"{fn}.json"
                row = json.loads(path.read_text()) if proc.returncode == 0 and path.is_file() else dict(function=fn, error=err[-1500:])
                print(json.dumps({k: row.get(k) for k in ("function", "ledger_before", "both_before", "both_after", "total",
                                                         "new_cases", "divergences", "error")}), flush=True)
                rows.append(row)
                del running[fn]
            time.sleep(0.2)
        slim = [{k: v for k, v in r.items() if k != "cases"} for r in rows]
        (a.out / "summary.json").write_text(json.dumps(slim, indent=1) + "\n")
        print(json.dumps(dict(bodies=len(rows), ledger_before=sum(r.get("ledger_before", 0) for r in rows),
                              both_after=sum(r.get("both_after", 0) for r in rows),
                              new_cases=sum(r.get("new_cases", 0) for r in rows),
                              divergent=[r["function"] for r in rows if r.get("divergences") or r.get("base_divergences")],
                              errors=[r["function"] for r in rows if "error" in r])))
        return
    fn = a.names[0]
    if fn not in bodies or not searchable(fn):
        raise SystemExit(f"{fn}: not a searchable libbtdm_app_flash.a body")
    resume = None
    rdir = a.resume_dir or a.case_dir
    if a.resume and (rdir / f"{fn}.json").is_file():
        resume = json.loads((rdir / f"{fn}.json").read_text())["cases"]
    row = search(fn, bodies[fn], a.seconds, a.seed, a.stale, resume, a.seeds, a.auto_seeds)
    if a.write and "error" not in row:
        a.case_dir.mkdir(parents=True, exist_ok=True)
        write_cases(fn, row, a.case_dir)
    text = json.dumps(row, indent=1) + "\n"
    if a.summary:
        a.summary.write_text(text)
    else:
        print(text)


if __name__ == "__main__":
    main()
