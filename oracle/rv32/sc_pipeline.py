#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""libsmartconfig pipeline harness (C3 snowball 07; coordinator rulings 2026-12-18).

Searches for in-domain cases for libsmartconfig decoder bodies whose decoder state is written only
by retail's own transitions.

Image. One wave49 image per entry point, linking EVERY libsmartconfig.a member real (ld -r of the
pinned archive) and stubbing only callees outside the archive: OS adapter slots, esp_wifi_*,
chm_get_band_from_chan, esp_crc8, strcmp, puts/putchar/sc_printf and the sc_fp_* table (verify.build
retail_object / keep_real). An inner sc_* callee is therefore the real retail body, never a stub.

Images. Every image roots every pipeline entry (verify.build extra_roots), so all retain the same
sections and share one layout; the pipeline refuses to run if any two differ. Root state: the
fixture's ABI words (g_osi_funcs_p, g_wifi_nvs, the adapter table) kept, every LAYOUT .bss object
zero, every .data/.rodata object its linked initial bytes, every stub result at its default.

Steps are events. A chain starts with set_type and start, then each step is a legal next event
given what earlier steps did through their external calls (Heap.env):
  - sc_PackCallback(frame, type): only while sniffing with sc_PackCallback as the rx callback
    (esp_wifi_set_promiscuous / _rx_cb succeeded); frame bytes are free input;
  - sc_wifi_scan_done(bss list, status): only while a scan the archive started is pending; the
    list is what the radio heard (a fixed AP set per chain; values free, structure valid);
  - a timer callback: only for a timer the archive armed (_timer_setfn/_arm), with its own
    function and argument;
  - work the archive posted with esp_wifi_ipc_internal(sync=0): next, in posting order;
  - public API calls (start, stop, set_type). Domain exclusion (coordinator ruling 2026-12-18):
    set_type between start and stop breaks IDF's documented precondition, so it is offered only
    while stopped.
esp_wifi_ipc_internal follows retail libnet80211: a non-zero stub result is the call failing and
nothing runs; sync=1 runs fn(arg) inline and returns its value. A step chooses only:
  - frame bytes and the frame type, and the scan list;
  - external stub results, each from a set the real callee can return (EXTERNAL_RESULTS);
  - allocation success or failure, and the time since the previous step (gap_us).
Each choice is recorded in the step. The OS allocator is replaced by a first-fit pipeline heap
(HEAP_REGIONS, freed by _free); a chain that exhausts it ends (a harness limit, reported).
_esp_timer_get_time is a monotonic clock. A body fault ends the chain and is reported as a fault.

Capture. A hook at each target body's entry snapshots the whole arena and a0..a7. A capture whose
invocation produced a new branch outcome at a target body is kept with its chain (up to the step),
the step index, the occurrence of T's entry within that step, the arena's sha256, and its search
budget (seed, iteration, iterations, max length).

Replay (Pipeline.verify; selftest; tools/test_sc_chains.py) re-runs a stored chain from the root,
checking each step is a legal event and that no image stubs an archive body, and requires the
stored arena hash and argument registers to equal the capture. Anything else fails closed.

    uv run --script oracle/rv32/sc_pipeline.py search --targets T.json --iters N --seed S --max-len L --out OUT.json
    uv run --script oracle/rv32/sc_pipeline.py verify --chains OUT.json
    uv run --script oracle/rv32/sc_pipeline.py selftest

Stored cases (coordinator approval 2026-12-18). `convert --chains OUT.json` replays each kept
capture and writes oracle/rv32/sc_chains/<body>.json: the arena as a diff against the body's
base case (with the capture's sha256), a0..a7, the archive callees' returns in that invocation
(the case's stub results; first value, differing ones listed in multi_valued), the search budget,
and the chain (chains_z: zlib + base64, frame writes as diffs, stub results as deltas). Rejected:
arguments into the stack, pointers into the fixture allocator window. targets.sc_chain_cases
loads them. `prune --chains FILE` grades the body now and keeps only the stored cases that reach an
edge no other case reaches. Sites closed are what the grader measures; pipeline counts are
diagnostics. Tier 2 (tools/check-case-pools.sh) runs the selftest, replays every stored file
(`verify`) and runs `vendor-check`: no non-trivial 16-byte window of a stored byte run may
occur in the pinned C3 archives.

    uv run --script oracle/rv32/sc_pipeline.py convert --chains OUT.json
    uv run --script oracle/rv32/sc_pipeline.py prune --chains oracle/rv32/sc_chains/BODY.json
    uv run --script oracle/rv32/sc_pipeline.py vendor-check
"""
import argparse
import hashlib
import json
import random
import subprocess
import sys
import tempfile
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
_spec = importlib.util.spec_from_file_location("rv32_verify", HERE / "verify.py")
V = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(V)
import targets as T  # noqa: E402
import wave49_callbacks as W  # noqa: E402

shared = V.shared
uc = shared.uc
rv = shared.rv
ARENA = shared.ARENA
ARENA_BYTES = 0x4000

# Timer callbacks the archive arms (sc_channel_timer_cb, restart_delay_cb post their *_local by IPC;
# the others run directly in the timer task).
TIMER_FNS = ("sc_channel_timer_cb", "restart_delay_cb")
ENTRIES = ("esp_smartconfig_set_type_local", "esp_smartconfig_start_local", "sc_PackCallback",
           "sc_wifi_scan_done", "sc_channel_timer_cb_local", "restart_delay_cb_local",
           "sc_smartconfig_restart_local", "esp_smartconfig_stop_local",
           "esp_esptouch_set_timeout_local", "esp_smartconfig_fast_mode_local")

# Results a real external callee can return (ESP-IDF v6.1.1): ESP_OK, ESP_FAIL and the errors each
# documents (ESP_ERR_INVALID_ARG 0x102, ESP_ERR_INVALID_STATE 0x103, ESP_ERR_WIFI_NOT_INIT 0x3001,
# ESP_ERR_WIFI_NOT_STARTED 0x3002, ESP_ERR_WIFI_IF 0x3005, ESP_ERR_WIFI_STATE 0x3007).
# Stub results each external callee can really return (retail, tools/stub_retsets.py): the wave49
# fixture's tables, shared so the per-body grading and the pipeline use one set.
EXTERNAL_RESULTS = W.STUB_RETURNS
WIFI_MODES = W.WIFI_MODES
ALLOC_SLOTS = ("osi_slot_360", "osi_slot_368", "osi_slot_372")
ENTRY_IMAGES = set()  # names with a pipeline image (Pipeline fills it)
# The pipeline's own heap for those slots (_wifi_malloc, _wifi_calloc, _wifi_zalloc): full-size,
# 16-aligned, zeroed, never wrapping, in an arena region no pipeline image section and no wave49
# fixture word uses. The fixture allocator (0x180 cap, wrapping window) would alias objects across
# steps. Its cursor is chain state; exhaustion ends the chain. A captured case carries these objects
# in its arena; grading the body per-body then allocates from the fixture window as usual.
HEAP_LO, HEAP_HI = 0x3100, 0x3f00
# Further arena regions no pipeline image section or wave49 fixture word uses (RET_MAP ends at
# 0xd94; the NVS object is 0x1600..0x1a00; LAYOUT starts at 0x2000).
# bufs[3..5] (0x2c80..0x3100; the pipeline uses bufs[0..2]) join them. The wave49 fixture's own
# allocator window (0x100..0x580) stays free: a converted case runs under that allocator.
# g_wifi_nvs->band_mode lies past the fixture's NVS object, at 0x1600 + 1480 = 0x1bc8: the heap skips
# that word (BAND_OFF), which pristine() sets to 1 (case_families/wave49.py; PROOF-band-mode.md).
BAND_OFF = 0x1600 + 1480  # 0x1bc8; the heap regions stay 16-aligned around it
HEAP_REGIONS = ((0x0e00, 0x1600), (0x1a00, BAND_OFF & ~0xf), (0x1bd0, 0x2000), (0x2c80, HEAP_HI))
_HEAP = {}  # id(machine) -> cursor offset for the running step
_IPC = {}   # id(machine) -> [(fn address, arg)] posted by the running step (esp_wifi_ipc_internal)
_NAMES = {}  # id(machine) -> {address: function name} of the running image
_HOOKS = {}  # id(machine) -> the running step's re-entrant log-hook state (Image.run, extras "log_hook")


class Heap:
    """First-fit allocator over [HEAP_LO, HEAP_HI): blocks 16-aligned, zeroed on allocation,
    returned by _free (slot 176). Its whole state is part of the chain state (copied per step)."""

    def __init__(self, blocks=(), free=None, now=1_000_000, env=None):
        self.now = now                                  # esp_timer_get_time, microseconds
        # The environment the archive set up through its external calls (legal next events):
        # timers {ptimer: [fn, arg, armed, repeat]}, a pending promiscuous scan, sniffing on/off
        # and the registered promiscuous rx callback.
        self.env = env if env is not None else {"timers": {}, "scan_pending": False, "promisc": False, "rx_cb": 0,
                                                "channel": 0}
        self.blocks = dict(blocks)                      # offset -> size of live blocks
        self.free = list(free) if free is not None else [(lo, hi - lo) for lo, hi in HEAP_REGIONS]

    def copy(self):
        import copy as _c
        return Heap(self.blocks, self.free, self.now, _c.deepcopy(self.env))

    def alloc(self, size):
        step = (max(size, 1) + 15) & ~15
        for i, (off, n) in enumerate(self.free):
            if n >= step:
                self.free[i:i + 1] = [(off + step, n - step)] if n > step else []
                self.blocks[off] = step
                return off
        raise ValueError("pipeline heap exhausted")

    def release(self, off):
        n = self.blocks.pop(off, None)
        if n is None:
            return False
        if getattr(self, "freed_log", None) is not None:
            self.freed_log.append((off, off + n))
        self.free.append((off, n))
        self.free.sort()
        merged = []
        for o, m in self.free:
            if merged and merged[-1][0] + merged[-1][1] == o:
                merged[-1] = (merged[-1][0], merged[-1][1] + m)
            else:
                merged.append((o, m))
        self.free = merged
        return True


FREE_SLOT = "osi_slot_176"  # _free
TIME_SLOT = "osi_slot_264"  # _esp_timer_get_time
TIMER_SLOTS = ("osi_slot_224", "osi_slot_228", "osi_slot_232", "osi_slot_236", "osi_slot_240")  # arm, disarm, done, setfn, arm_us


def _install_heap():
    if getattr(W, "_sc_pipeline_heap", False):
        return
    orig = W.observe

    def observe(machine, callback, arena, cpu, rvc):
        hs = _HOOKS.get(id(machine))
        if hs is not None and callback == "osi_slot_332" and hs["phase"] is None:
            lo, size = hs["range"]
            ra = cpu.reg_read(rvc.UC_RISCV_REG_RA)
            if lo <= ra < lo + size:
                hs["n"] += 1
                if hs["n"] == hs["spec"]["ordinal"]:
                    # The application's vprintf hook runs inside this _log_write on the Wi-Fi task and
                    # calls esp_smartconfig_stop(): internal_stop -> esp_wifi_ipc_internal (sync) ->
                    # ieee80211_ioctl inline -> esp_smartconfig_stop_local (reviews 28 and 33). The
                    # internal_* wrappers only post the _local function, so the hook enters
                    # stop_local directly, returning to this call's return address.
                    orig(machine, callback, arena, cpu, rvc)
                    hs.update(phase="stop", ret=ra, pre=bytes(cpu.mem_read(arena, ARENA_BYTES)),
                              cap=hs["image"]._cur.get(hs["target"]))
                    _HEAP[id(machine)].freed_log = []
                    cpu.reg_write(rvc.UC_RISCV_REG_RA, ra)
                    cpu.reg_write(rvc.UC_RISCV_REG_PC, hs["stop"])
                    return
        if id(machine) in _HEAP and callback in ALLOC_SLOTS:
            a0, a1 = cpu.reg_read(rvc.UC_RISCV_REG_A0), cpu.reg_read(rvc.UC_RISCV_REG_A1)
            size = a0 * a1 if callback == "osi_slot_368" else a0
            h = _HEAP[id(machine)]
            n = h.step_allocs
            h.step_allocs = n + 1
            if int.from_bytes(cpu.mem_read(W.RET_MAP[callback], 4), "little") == 0 or (h.step_fail >> n) & 1:
                cpu.reg_write(rvc.UC_RISCV_REG_A0, 0)   # allocation failure (in domain)
                return
            off = _HEAP[id(machine)].alloc(size)
            cpu.mem_write(arena + off, bytes(_HEAP[id(machine)].blocks[off]))
            cpu.reg_write(rvc.UC_RISCV_REG_A0, arena + off)
            return
        if id(machine) in _HEAP and callback == "esp_crc8":
            # the C3 ROM esp_crc8: CRC-8/MAXIM (reflected poly 0x8c, init 0) over a1 bytes at a0
            a0, a1 = cpu.reg_read(rvc.UC_RISCV_REG_A0), cpu.reg_read(rvc.UC_RISCV_REG_A1)
            machine.band_calls.append((callback, a0, a1))
            cpu.reg_write(rvc.UC_RISCV_REG_A0, W._crc8_maxim(bytes(cpu.mem_read(a0, a1))) if a1 else 0)
            return
        if id(machine) in _HEAP and callback == "chm_get_band_from_chan":
            machine.band_calls.append((callback, cpu.reg_read(rvc.UC_RISCV_REG_A0)))
            cpu.reg_write(rvc.UC_RISCV_REG_A0, 1)   # pure on the C3: always 1 (2.4 GHz)
            return
        if id(machine) in _HEAP and callback == "esp_wifi_get_mode":
            # returns its stub result; on ESP_OK it stores the Wi-Fi mode at *a0 (the chain's mode)
            a0 = cpu.reg_read(rvc.UC_RISCV_REG_A0)
            ret = int.from_bytes(cpu.mem_read(W.RET_MAP[callback], 4), "little")
            machine.band_calls.append((callback, a0))
            if ret == 0:
                cpu.mem_write(a0, int(_HEAP[id(machine)].env.get("wifi_mode", 1)).to_bytes(4, "little"))
            cpu.reg_write(rvc.UC_RISCV_REG_A0, ret)
            return
        if id(machine) in _HEAP and callback == TIME_SLOT:
            # esp_timer_get_time: monotonic microseconds, 100 us per read within a step; the gap
            # between steps is part of each step (Pipeline: "gap_us").
            h = _HEAP[id(machine)]
            h.now += 100
            cpu.reg_write(rvc.UC_RISCV_REG_A0, h.now & 0xffffffff)
            cpu.reg_write(rvc.UC_RISCV_REG_A1, h.now >> 32)
            return
        if id(machine) in _HEAP and callback in TIMER_SLOTS + ("esp_wifi_promiscuous_scan_start", "esp_wifi_scan_stop",
                                                              "esp_wifi_set_promiscuous", "esp_wifi_set_promiscuous_rx_cb",
                                                              "esp_wifi_set_channel"):
            env = _HEAP[id(machine)].env
            a0, a1, a2 = (cpu.reg_read(rvc.UC_RISCV_REG_A0 + i) for i in range(3))
            ok = callback.startswith("osi_") or int.from_bytes(cpu.mem_read(W.RET_MAP[callback], 4), "little") == 0
            t = env["timers"]
            if callback == "osi_slot_236":          # _timer_setfn(ptimer, fn, arg)
                t[a0] = [_NAMES[id(machine)].get(a1, hex(a1)), a2, False, False]
            elif callback in ("osi_slot_224", "osi_slot_240") and a0 in t:   # _timer_arm(_us)(ptimer, t, repeat)
                t[a0][2], t[a0][3] = True, bool(a2 & 0xff)
            elif callback in ("osi_slot_228", "osi_slot_232") and a0 in t:   # _timer_disarm / _timer_done
                t[a0][2] = False
            elif callback == "esp_wifi_promiscuous_scan_start" and ok:
                env["scan_pending"] = True
            elif callback == "esp_wifi_scan_stop" and ok:
                env["scan_pending"] = False
            elif callback == "esp_wifi_set_promiscuous" and ok:
                env["promisc"] = bool(a0 & 0xff)
            elif callback == "esp_wifi_set_channel" and ok:
                env["channel"] = a0 & 0xff          # esp_wifi_set_channel(primary, second)
            elif callback == "esp_wifi_set_promiscuous_rx_cb" and ok:
                env["rx_cb"] = _NAMES[id(machine)].get(a0, hex(a0)) if a0 else 0
            if callback.startswith("osi_"):
                return orig(machine, callback, arena, cpu, rvc)
        if id(machine) in _HEAP and callback == FREE_SLOT:
            ptr = cpu.reg_read(rvc.UC_RISCV_REG_A0)
            if ptr and not _HEAP[id(machine)].release(ptr - arena):
                raise ValueError(f"free of a pointer the pipeline heap did not hand out: {ptr:#x}")
            return
        if id(machine) in _IPC and callback == "esp_wifi_ipc_internal":
            # esp_wifi_ipc_internal(&{fn, arg, arg_size}, sync), as retail libnet80211 does it: a
            # non-zero stub result is the call failing (message allocation, Wi-Fi not initialised)
            # and nothing runs. Otherwise a sync call runs fn(arg) and returns its result: here as
            # a call from the stub (PC to fn, ra untouched, so fn returns straight to the caller).
            # An async call posts fn(arg) to the Wi-Fi task; the chain runs it as its next step(s)
            # (via "ipc"). arg_size is 0 at every libsmartconfig post (arg passed as a pointer).
            cfg, sync = cpu.reg_read(rvc.UC_RISCV_REG_A0), cpu.reg_read(rvc.UC_RISCV_REG_A1) & 0xff
            fn, arg, size = (int.from_bytes(cpu.mem_read(cfg + 4 * i, 4), "little") for i in range(3))
            if size:
                raise ValueError(f"esp_wifi_ipc_internal with arg_size {size}: not modelled")
            if int.from_bytes(cpu.mem_read(W.RET_MAP[callback], 4), "little") == 0:
                if sync:
                    if fn not in _NAMES[id(machine)]:
                        raise ValueError(f"sync IPC to {fn:#x}, not a function of this image")
                    machine.band_calls.append((callback, cfg, sync))
                    cpu.reg_write(rvc.UC_RISCV_REG_A0, arg)
                    cpu.reg_write(rvc.UC_RISCV_REG_PC, fn)
                    return
                _IPC[id(machine)].append((fn, arg))
        return orig(machine, callback, arena, cpu, rvc)
    W.observe = observe
    W._sc_pipeline_heap = True


def libsmartconfig_object(work):
    """(ld -r of every libsmartconfig.a member, names of the archive's defined functions)."""
    tool = shared.tool
    archive = shared.sdk_archive().parent / "libsmartconfig.a"
    x = work / "members"
    x.mkdir(exist_ok=True)
    subprocess.run([tool("ar"), "x", str(archive)], cwd=x, check=True)
    objs = sorted(str(p) for p in x.glob("*.o"))
    subprocess.run([tool("ld"), "-r", "-o", str(work / "all.o"), *objs], check=True)
    defined = set()
    for o in objs:
        out = subprocess.run([tool("nm"), "--defined-only", o], capture_output=True, text=True).stdout
        defined |= {p[2] for p in (line.split() for line in out.splitlines()) if len(p) == 3 and p[1] in "Tt"}
    return (work / "all.o").read_bytes(), defined


class Image:
    """One pipeline image entered at `entry`, with entry and branch hooks on the target bodies."""

    def __init__(self, work, entry, obj, defined, targets, roots=(), drop=frozenset(), tag=""):
        d = work / (entry + tag)
        d.mkdir()
        # Every archive body is real; `drop` stubs some anyway (selftest negative control only).
        self.archive_defined = frozenset(defined & set(W.CALLBACKS))
        self.keep_real = self.archive_defined - drop
        code, error = V.build(d, entry, None, retail_object=obj, keep_real=self.keep_real, extra_roots=roots)
        if code:
            raise SystemExit(f"{entry}: pipeline build failed: {error}")
        self.entry = entry
        self.m = V.Machine(d / "retail.elf", entry)
        # A step runs a whole pipeline (callback plus every real inner body), so it gets a larger
        # instruction budget than a single body (leaf-campaign run's opt-in instruction_bound).
        self.m.instruction_bound = 5_000_000
        import elftools.elf.elffile as E
        with open(d / "retail.elf", "rb") as f:
            symtab = E.ELFFile(f).get_section_by_name(".symtab")
            funcs = {s.name: (s["st_value"], s["st_size"]) for s in symtab.iter_symbols()
                     if s["st_info"]["type"] == "STT_FUNC" and s["st_size"]}
        # An archive body bound to the stub region would be a stubbed sc_* step (fail closed).
        # Archive bodies the entry never references are simply not linked; that is not stubbing.
        lo_stub = W.CALLBACK_BASE
        hi_stub = W.CALLBACK_BASE + W.STUB_STRIDE * len(W.CALLBACKS)
        with open(d / "retail.elf", "rb") as f:
            allsyms = {s.name: s["st_value"] for s in E.ELFFile(f).get_section_by_name(".symtab").iter_symbols()}
        self.stubbed_sc = sorted(n for n in self.archive_defined if lo_stub <= allsyms.get(n, 0) < hi_stub)
        self.ranges = {t: funcs[t] for t in targets if t in funcs}
        self.addr_name = {lo: n for n, (lo, _) in funcs.items()}
        self.captures = []
        self.edges = []
        self._prev = None
        for t, (lo, size) in self.ranges.items():
            self.m.cpu.hook_add(uc.UC_HOOK_CODE, self._entry_hook(t), begin=lo, end=lo)
            self.m.cpu.hook_add(uc.UC_HOOK_CODE, self._trace_hook(t, lo), begin=lo, end=lo + size - 1)
        self.returns, self._cur, self._pending = {}, {}, {}
        if self.ranges:
            for name, (lo, _) in funcs.items():
                self.m.cpu.hook_add(uc.UC_HOOK_CODE, self._callee_hook(name), begin=lo, end=lo)

    def _entry_hook(self, t):
        def hook(cpu, address, size, _):
            regs = [cpu.reg_read(rv.UC_RISCV_REG_A0 + i) for i in range(8)]
            self._cur[t] = len(self.captures)
            self.returns[len(self.captures)] = []
            n = STACK_ARG_TARGETS.get(t)
            stack = ({i: bytes(cpu.mem_read(r, n)) for i, r in enumerate(regs[:4]) if STACK[0] <= r < STACK[1]}
                     if n else None)
            self.captures.append((t, bytes(cpu.mem_read(ARENA, ARENA_BYTES)), regs,
                                  stack, len(self.edges)))
        return hook

    def _callee_hook(self, name):
        """At an archive function's entry: if it was called from a target body (ra inside it),
        expect its return there (callee returns per capture, for the case's stub results)."""
        def hook(cpu, address, size, _):
            hs = _HOOKS.get(id(self.m))
            if hs is not None and hs["phase"] in ("stop", "start"):
                return   # the app hook's transition, not a call the target makes
            ra = cpu.reg_read(rv.UC_RISCV_REG_RA)
            for t, (lo, n) in self.ranges.items():
                if lo <= ra < lo + n and t in self._cur and t != name:
                    self._pending[ra] = (self._cur[t], name)
        return hook

    def _hook_return(self, cpu, address):
        """The log hook's transition returned to the _log_write call site: chain start_local, or
        record the transition's effect and make the blocks it freed fail-closed."""
        hs = _HOOKS[id(self.m)]
        if hs["phase"] == "stop" and hs["spec"]["action"] == "stop+start":
            # esp_smartconfig_start(config) from the same hook: the app's config at bufs[1], as the
            # start step passes it (esp_smartconfig_start_local's argument).
            cfg = bytes.fromhex(hs["spec"]["config"])
            cpu.mem_write(ARENA + CONFIG, cfg)
            cpu.reg_write(rv.UC_RISCV_REG_A0, ARENA + CONFIG)
            cpu.reg_write(rv.UC_RISCV_REG_RA, address)
            cpu.reg_write(rv.UC_RISCV_REG_PC, hs["start"])
            hs["phase"] = "start"
            return
        heap = _HEAP[id(self.m)]
        post = bytes(cpu.mem_read(ARENA, ARENA_BYTES))
        writes, o = [], 0
        pre = hs["pre"]
        while o < len(post):
            if post[o] != pre[o]:
                e = o
                while e < len(post) and post[e] != pre[e]:
                    e += 1
                writes.append([hex(o), post[o:e].hex()])
                o = e
            else:
                o += 1
        live = sorted((b, b + n) for b, n in heap.blocks.items())
        freed = []
        for lo, hi in sorted(heap.freed_log):
            cur = lo
            for b, e in live:
                if e <= cur or b >= hi:
                    continue
                if b > cur:
                    freed.append([cur, b])
                cur = max(cur, e)
            if cur < hi:
                freed.append([cur, hi])
        heap.freed_log = None
        hs["phase"] = "done"
        self.hook_records[hs["cap"]] = {"ordinal": hs["spec"]["ordinal"], "action": hs["spec"]["action"],
                                        "config": hs["spec"].get("config"), "writes": writes, "freed": freed}

        def uaf(uc_, access, addr, size, value, user_data):
            if self._uaf is None:
                self._uaf = (addr, uc_.reg_read(rv.UC_RISCV_REG_PC))
            uc_.emu_stop()
            return True

        for lo, hi in freed:
            self._uaf_hooks.append(cpu.hook_add(uc.UC_HOOK_MEM_READ | uc.UC_HOOK_MEM_WRITE, uaf,
                                                begin=ARENA + lo, end=ARENA + hi - 1))

    def _trace_hook(self, t, lo):
        def hook(cpu, address, size, _):
            hs = _HOOKS.get(id(self.m))
            if hs is not None and hs["phase"] in ("stop", "start") and address == hs["ret"] and t == hs["target"]:
                self._hook_return(cpu, address)
                if hs["phase"] == "start":
                    return
            if address in self._pending:
                idx, callee = self._pending.pop(address)
                self.returns[idx].append((callee, cpu.reg_read(rv.UC_RISCV_REG_A0)))
            prev = self._prev
            if prev is not None and prev[0] == t:
                self.edges.append((t, prev[1] - lo, address - lo))
            self._prev = (t, address)
        return hook

    def run(self, args, memory, heap, gap_us=0, extras=None):
        """Run one step; returns ((ret, arena, calls), heap cursor, [posted IPC entry names + args])."""
        self.captures, self.edges, self._prev = [], [], None
        self.returns, self._cur, self._pending = {}, {}, {}
        self.hook_records, self._uaf = {}, None
        for h in getattr(self, "_uaf_hooks", ()):
            self.m.cpu.hook_del(h)
        self._uaf_hooks = []
        spec = (extras or {}).get("log_hook")
        if spec:
            # Re-entrant application log hook (C3 snowball 07, coordinator approval 2026-12-19): at
            # the spec's n-th _log_write called from the target body, the app's hook stops (and
            # restarts) smartconfig inline. Only for a target this image hooks.
            if spec["target"] not in self.ranges:
                raise ValueError(f"log hook for {spec['target']}, not a target of this image")
            names = {n: a for a, n in self.addr_name.items()}
            _HOOKS[id(self.m)] = {"spec": spec, "target": spec["target"], "range": self.ranges[spec["target"]],
                                  "n": 0, "phase": None, "image": self,
                                  "stop": names["esp_smartconfig_stop_local"], "start": names["esp_smartconfig_start_local"]}
        _HEAP[id(self.m)] = heap.copy()
        _HEAP[id(self.m)].now += gap_us
        # x_alloc_fail: bit n fails the step's n-th allocation (any ALLOC_SLOTS callee), in domain
        _HEAP[id(self.m)].step_allocs = 0
        _HEAP[id(self.m)].step_fail = int((extras or {}).get("x_alloc_fail", 0))
        if extras and "x_wifi_mode" in extras:
            _HEAP[id(self.m)].env["wifi_mode"] = extras["x_wifi_mode"]
        _IPC[id(self.m)] = []
        _NAMES[id(self.m)] = self.addr_name
        try:
            result = self.m.run(tuple(args), memory, 0)
            hs = _HOOKS.get(id(self.m))
            if hs is not None and hs["phase"] not in (None, "done"):
                raise ValueError("log hook: the transition did not return to its _log_write call")
            if self._uaf is not None:
                raise ValueError(f"use after free: {self._uaf[0]:#x} at pc {self._uaf[1]:#x} after the log hook")
            if getattr(self.m, "fault_at", None):
                # An entry in verify.FAULT_TARGETS records a NULL-region access as a fault outcome
                # and returns. In a chain it is still the step's (and the chain's) last event: raise
                # as an unmapped access does, with the PC at the faulting instruction.
                self.m.cpu.reg_write(rv.UC_RISCV_REG_PC, self.m.fault_at[2])
                raise uc.UcError(uc.UC_ERR_READ_UNMAPPED if self.m.fault_at[0] == "load" else uc.UC_ERR_WRITE_UNMAPPED)
            posted = [(self.addr_name.get(fn, hex(fn)), arg) for fn, arg in _IPC[id(self.m)]]
            return result, _HEAP[id(self.m)], posted
        finally:
            _HEAP.pop(id(self.m), None)
            _IPC.pop(id(self.m), None)
            _NAMES.pop(id(self.m), None)
            _HOOKS.pop(id(self.m), None)


def elf_symbols(path):
    import elftools.elf.elffile as E
    with open(path, "rb") as f:
        e = E.ELFFile(f)
        syms = [(s["st_value"], s["st_size"], s.name) for s in e.get_section_by_name(".symtab").iter_symbols()
                if s["st_info"]["type"] in ("STT_FUNC", "STT_OBJECT") and s["st_value"]]
        loaded = [(s["sh_addr"], s["sh_addr"] + s["sh_size"]) for s in e.iter_sections()
                  if s["sh_flags"] & 2 and s["sh_size"] and not (ARENA <= s["sh_addr"] < ARENA + ARENA_BYTES)]
        init = {}
        for s in e.iter_sections():
            if s.name.startswith(".w49_") and s["sh_type"] == "SHT_PROGBITS":
                init[s["sh_addr"] - ARENA] = s.data()
    return syms, loaded, init


def pristine(image_dirs):
    """Root state: the fixture's base arena (OS adapter pointer and table, NVS, buffers), every
    LAYOUT .bss object zero, every LAYOUT .data/.rodata object its linked initial bytes, every
    stub result slot at its in-domain default (ESP_OK; allocations succeed).

    Initial bytes come from every image: each keeps (gc-sections) only the objects its entry
    reaches, so one image alone misses some (set_type_local's has no br_addr). Images must agree."""
    _, mem = next(iter(T.cases("esp_smartconfig_start_local", ARENA, V.NVS, V.IC, V.case, base_only=True)))
    mem = bytearray(mem)
    init = {}
    for d in image_dirs:
        for off, data in elf_symbols(d / "retail.elf")[2].items():
            if init.setdefault(off, data) != data:
                raise ValueError(f"images disagree on the initial bytes at arena {off:#x}")
    for sym, (secs, off, size) in W.LAYOUT.items():
        mem[off:off + size] = bytes(size)
    for off, data in init.items():
        mem[off:off + len(data)] = data
    for cb, slot in W.RET_MAP.items():
        o = slot - ARENA
        mem[o:o + 4] = (1 if cb in ALLOC_SLOTS else 0).to_bytes(4, "little")
    mem[BAND_OFF:BAND_OFF + 4] = (1).to_bytes(4, "little")   # band mode: 1 (in domain on the C3)
    for b in range(0x2800, 0x2800 + 6 * 0x180):
        mem[b] = 0
    return bytes(mem)


# AES-128-CBC/PKCS5 for the simulated phone's ESPTouch v2 crypt (sc_sender.aes_cbc_pkcs5 uses the
# `cryptography` package, which the oracle does not depend on). Checked against FIPS-197 C.1.
def _xt(a):
    return ((a << 1) ^ 0x1b) & 0xff if a & 0x80 else a << 1


def _sbox():
    inv = [0] * 256
    for a in range(1, 256):
        for b in range(1, 256):
            x, y, p = a, b, 0
            while y:
                if y & 1:
                    p ^= x
                x, y = _xt(x), y >> 1
            if p == 1:
                inv[a] = b
                break
    box = []
    for a in range(256):
        b, s = inv[a], inv[a]
        for _ in range(4):
            b = ((b << 1) | (b >> 7)) & 0xff
            s ^= b
        box.append(s ^ 0x63)
    return box


SBOX = _sbox()


def aes128_encrypt_block(key, block):
    w = [list(key[i:i + 4]) for i in range(0, 16, 4)]
    rcon = 1
    for i in range(4, 44):
        t = list(w[i - 1])
        if i % 4 == 0:
            t = [SBOX[b] for b in t[1:] + t[:1]]
            t[0] ^= rcon
            rcon = _xt(rcon)
        w.append([x ^ y for x, y in zip(w[i - 4], t)])
    s = [b ^ k for b, k in zip(block, sum(w[0:4], []))]
    for r in range(1, 11):
        s = [SBOX[b] for b in s]
        s = [s[(i + 4 * (i % 4)) % 16] for i in range(16)]          # ShiftRows (column-major)
        if r != 10:
            m = []
            for c in range(4):
                a = s[4 * c:4 * c + 4]
                t = a[0] ^ a[1] ^ a[2] ^ a[3]
                m += [a[i] ^ t ^ _xt(a[i] ^ a[(i + 1) % 4]) for i in range(4)]
            s = m
        s = [b ^ k for b, k in zip(s, sum(w[4 * r:4 * r + 4], []))]
    return bytes(s)


def aes_cbc_pkcs5(key, data, iv=bytes(16)):
    n = 16 - len(data) % 16
    data = data + bytes([n]) * n
    out, prev = b"", iv
    for i in range(0, len(data), 16):
        prev = aes128_encrypt_block(key, bytes(a ^ b for a, b in zip(data[i:i + 16], prev)))
        out += prev
    return out


def relay_ssid(rng, ctx):
    return ctx.setdefault("ssid", bytes(rng.choice(b"abcdefghijklmnop0123456789") for _ in range(rng.randint(1, 12))))


def sender_lengths(rng, ctx=None):
    """Payload lengths of one protocol schedule from our own sender (bench/app-ab/sc_sender.py,
    snowball 06): ESP-Touch v1, v2 or AirKiss, random SSID and password. Search guidance only."""
    spec_ = importlib.util.spec_from_file_location("sc_sender", HERE.parents[1] / "bench/app-ab/sc_sender.py")
    S = importlib.util.module_from_spec(spec_)
    spec_.loader.exec_module(S)
    S.aes_cbc_pkcs5 = aes_cbc_pkcs5   # pure-Python AES (above) in place of the cryptography package
    # The phone sends the credentials of the AP it is on: the relay AP the device scanned (the
    # chain's BSSID and that AP's SSID), so the device's BSSID-CRC and SSID matching can succeed.
    ctx = {} if ctx is None else ctx
    ssid = relay_ssid(rng, ctx)
    pwd = bytes(rng.choice(b"abcdefghijklmnop0123456789") for _ in range(rng.choice((0, 8, 9, 12))))
    bssid = ctx.setdefault("bssid", bytes([0x02, 0xc3, 0x5c, 0, 0, rng.randint(1, 250)]))
    # The phone sends the protocol the device is set to (search guidance; frames stay free input):
    # SC_TYPE_ESPTOUCH v1, _AIRKISS AirKiss, _ESPTOUCH_AIRKISS either, _ESPTOUCH_V2 v2.
    kind = {0: "v1", 1: "ak", 2: rng.choice(("v1", "ak")), 3: "v2"}.get(ctx.get("sc_type"), rng.choice(("v1", "v2", "ak")))
    if kind == "v1":
        sched = S.v1_schedule(ssid, pwd, bssid, bytes([10, 42, 0, 2]))
        if SYNC_GUIDE and ctx.setdefault("g_guide", rng.choice(("std", "perm", "shift", "spread"))) != "std":
            sched = [(sync_guide(rng, ctx), 0.008, 2.0)] + list(sched[1:])
    elif kind == "v2":
        sched = S.v2_schedule(ssid, pwd, bssid, aes_key=ctx.get("v2_key") if ctx.get("v2_crypt") else None)
    else:
        # AirKiss (search guidance, per chain): sometimes credentials the device must reject or
        # cannot match: a password length outside what KISS_Deal_with_ht20 accepts (> 64) or with
        # (length + 1) % 4 == 0, an SSID longer than 32 bytes or empty, or the SSID of an AP the
        # scan never heard. The phone can send any of these; the frames stay free input.
        shape = ctx.setdefault("ak_shape", rng.choice(("relay",) * 4 + ("pwd", "long", "empty", "other")))
        if shape == "pwd":
            pwd = bytes(rng.choice(b"abcdefghijklmnop0123456789") for _ in range(rng.choice((3, 7, 11, 63, 64, 65, 90))))
        elif shape == "long":
            ssid = bytes(rng.choice(b"abcdefgh0123") for _ in range(rng.randint(33, 40)))
        elif shape == "empty":
            ssid = b""
        elif shape == "other":
            ssid = bytes(rng.choice(b"qrstuvwxyz") for _ in range(rng.randint(1, 32)))
        sched = S.airkiss_schedule(ssid, pwd, rng.getrandbits(8))
    out = []
    for part in sched:
        lens = part[0] if isinstance(part, tuple) else part
        out.extend(int(x) for x in lens if isinstance(x, int))
    return out   # one full pass; the phone repeats it unchanged (choose_step)


# Sync-threshold guidance (sc-lengths, 2026-12-22; `search --sync-guide`). Off by default, so earlier
# seeds reproduce. TOUCH_Find_sync_ht20/_ht40 accept a received length only in [g_sync_len_min,
# 640] (12-bit sig_len), keep a short history of earlier lengths, and test the differences to the
# first three earlier lengths within 3 of it: their sum and product must each be +-2 or +-6, then
# the RSSI of those frames must be within 20 of this one. Our sender's guide pass
# (515..512 descending) only ever gives the negative classes. A phone or any other station can send
# frames of any length, order and RSSI, so these are search guidance only, never a domain bound.
SYNC_GUIDE = False
NO_ALLOC_FAIL = False   # `search --no-alloc-fail`: chains in which every allocation succeeds


def sync_guide(rng, ctx):
    """A guide pass of four payload lengths whose sig_len lies in the sync window (or one past
    either edge): the usual four consecutive lengths in another order ("perm"), four consecutive
    lengths shifted along the window ("shift"), or four distinct lengths within a span of 7
    ("spread"), in random order."""
    over = 66 if ctx.get("open") else 82   # sig_len - payload (choose_step: header, LLC/IP/UDP, MIC, FCS)
    lo, hi = 574 - over, 640 - over        # g_sync_len_min (574 with the live writers) .. 640
    shape = ctx["g_guide"]
    if shape == "perm":
        vals = [512, 513, 514, 515]
    elif shape == "shift":
        b = rng.randint(lo - 1, hi - 2)
        vals = [b, b + 1, b + 2, b + 3]
    else:
        b = rng.randint(lo - 1, hi - 5)
        vals = rng.sample(range(b, b + 7), 4)
    rng.shuffle(vals)
    return vals


APLIST, APNODE, APLIST_SIZE = 0x2b00, 0x60, 0x180  # the scan list sc_wifi_scan_done receives (bufs[2])
FRAME = 0x2800   # bufs[0]: the frame buffer sc_PackCallback receives (wifi_promiscuous_pkt_t)
CONFIG = 0x2980  # bufs[1]: smartconfig_start_config_t for esp_smartconfig_start_local


def choose_step(rng, entry, templates, ctx=None):
    """One step: (entry, args, writes [(arena offset, bytes)], results {callback: value}). Every
    choice is something the real caller or callee can produce (module docstring)."""
    writes, results = [], {}
    ctx = {} if ctx is None else ctx
    gaps = {"sc_PackCallback": (1_000, 20_000), "sc_wifi_scan_done": (60_000, 200_000),
            "sc_channel_timer_cb_local": (50_000, 500_000), "restart_delay_cb_local": (500_000, 5_000_000)}
    lo, hi = gaps.get(entry, (1_000, 100_000))
    results["gap_us"] = rng.randint(lo, hi)
    for cb, values in EXTERNAL_RESULTS.items():
        results[cb] = values[0] if rng.random() < 0.85 else rng.choice(values)
    for cb in ALLOC_SLOTS:
        results[cb] = 1 if rng.random() < 0.99 else 0   # allocation failure is in domain (rate: search policy)
        if NO_ALLOC_FAIL:
            results[cb] = 1   # --no-alloc-fail: every allocation succeeds (same random stream)
    # the Wi-Fi mode esp_wifi_get_mode reports (app configuration; STA mostly), recorded per step
    results["x_wifi_mode"] = ctx.setdefault("wifi_mode", 1 if rng.random() < 0.8 else rng.choice(WIFI_MODES))
    if entry == "esp_smartconfig_set_type_local":
        args = (rng.choice((0, 1, 2, 3)),)  # SC_TYPE_ESPTOUCH, _AIRKISS, _ESPTOUCH_AIRKISS, _ESPTOUCH_V2
        ctx["sc_type"] = args[0]
        ctx.pop("seq", None)   # the phone switches protocol with the device's type
        ctx.pop("pass", None)
    elif entry == "esp_smartconfig_start_local":
        crypt = rng.choice((0, 1))
        key = bytes(rng.getrandbits(8) for _ in range(16))
        # smartconfig_start_config_t {enable_log, esp_touch_v2_enable_crypt, esp_touch_v2_key}. Search
        # guidance: sometimes crypt enabled with no key. That is in domain (the header states only the
        # key's length); retail tests for it (esp_smartconfig_start_local 0x25a).
        nokey = crypt == 1 and ctx.setdefault("v2_nokey", rng.random() < 0.1)
        cfg = bytes([rng.choice((0, 1)), crypt]) + bytes(2) + (0 if nokey else ARENA + CONFIG + 8).to_bytes(4, "little")
        writes.append((CONFIG, cfg + key))
        # The phone app is given the same ESPTouch v2 key as the device (search guidance).
        if (crypt, key) != (ctx.get("v2_crypt"), ctx.get("v2_key")):
            ctx["v2_crypt"], ctx["v2_key"] = crypt, key
            ctx.pop("pass", None)
            ctx.pop("seq", None)
        args = (ARENA + CONFIG,)
    elif entry == "sc_PackCallback":
        # Frame bytes are free input. Search guidance only (it never constrains the domain): one
        # sender template per chain (ctx), and sig_len (rx_ctrl word +44, low 12 bits) drawn from
        # the length sequences ESPTouch and AirKiss phones send, or at random.
        frame = bytearray(ctx.setdefault("template", rng.choice(templates) if templates else bytes(0x180)))
        # ctx["clean"] (search guidance): frames exactly as our sender sends them, no byte noise.
        for _ in range(0 if ctx.get("clean") else rng.randint(0, 3)):
            i = rng.randrange(len(frame))
            frame[i] = rng.getrandbits(8)
        # The phone repeats one pass of its sender sequence (same SSID, password and BSSID) until
        # the device answers; a new pass is drawn only when the protocol changes (set_type).
        seq = ctx.setdefault("seq", [])
        if not seq:
            if "pass" not in ctx:
                ctx["pass"] = sender_lengths(rng, ctx)
            seq.extend(ctx["pass"])
        # --sync-guide (search guidance, per chain): a link-layer retransmission repeats the last
        # frame (same length, sequence number and PN); both the phone's ToDS uplink and then the AP's
        # FromDS relay of the same payload are heard ("g_mix"); per-frame RSSI varies ("g_rssi").
        retx = SYNC_GUIDE and "g_last" in ctx and rng.random() < ctx.setdefault("g_retx", rng.choice((0, 0, 0.15, 0.3)))
        if retx:
            length, ctx["sn"], pn, ctx["tods"] = ctx["g_last"]
            if pn is not None:
                ctx["pn"] = pn - 1   # the header step below adds 1 back
        elif SYNC_GUIDE and ctx.setdefault("g_mix", rng.random() < 0.4):
            if "g_relay" in ctx:
                length, ctx["tods"] = ctx.pop("g_relay"), False
            else:
                length, ctx["tods"] = seq.pop(0), True
                ctx["g_relay"] = length
        else:
            length = seq.pop(0)
        # The FromDS relay frame snowball 06's sender injects (bench/app-ab/sc_sender.py
        # InjectTransport): QoS data, protected, addr1 broadcast, addr2 the AP, addr3 the phone,
        # carrying a CCMP UDP broadcast of `length` payload bytes. sig_len = header + body + FCS.
        # Or (per chain, search guidance) the phone's own ToDS uplink of the same broadcast: addr1 the
        # AP, addr2 the phone, addr3 broadcast. AirKiss tells them apart by where the group address
        # is (KISS_Find_channel: addr1 -> KISS_Find_channel_trans, addr3 -> KISS_Find_channel_direct).
        bssid = ctx.setdefault("bssid", bytes([0x02, 0xc3, 0x5c, 0, 0, rng.randint(1, 250)]))
        phone = ctx.setdefault("phone", bytes([0x02, 0xc3, 0x5c, 0, 1, rng.randint(1, 250)]))
        # ctx["open"] (search guidance, per chain): the relay AP is an open network, so its frames
        # carry no Protected bit, CCMP header or MIC.
        prot = 0 if ctx.get("open") else 0x40
        if ctx.setdefault("tods", rng.random() < 0.35):
            addrs = bytes([0x88, 0x01 | prot, 0, 0]) + bssid + phone + b"\xff" * 6
        else:
            addrs = bytes([0x88, 0x02 | prot, 0, 0]) + b"\xff" * 6 + bssid + phone
        hdr = (addrs + ((ctx.setdefault("sn", rng.randrange(4096)) << 4) & 0xffff).to_bytes(2, "little") + bytes(2))
        ctx["sn"] = (ctx["sn"] + 1) & 0xfff
        if prot:
            # CCMP header: PN0 PN1, reserved 0, key id octet with ExtIV (0x20), PN2..PN5.
            pn = ctx.setdefault("pn", rng.randrange(1 << 20)) + 1
            ctx["pn"] = pn
            hdr += bytes([pn & 0xff, (pn >> 8) & 0xff, 0, 0x20 | (rng.choice((0, 1, 2)) << 6),
                          (pn >> 16) & 0xff, (pn >> 24) & 0xff, 0, 0])
        frame[48:48 + len(hdr)] = hdr
        if SYNC_GUIDE:
            ctx["g_last"] = (length, (ctx["sn"] - 1) & 0xfff, ctx.get("pn"), ctx["tods"])
            mode = ctx.setdefault("g_rssi", rng.choice((None, "jitter", "weak", "swing")))
            if mode == "jitter":
                frame[0] = (-rng.randint(25, 95)) & 0xff
            elif mode == "weak":
                frame[0] = (-rng.randint(60, 95)) & 0xff
            elif mode == "swing":
                frame[0] = rng.choice((-rng.randint(20, 40), -rng.randint(70, 95), rng.randint(-128, 127))) & 0xff
        # rx_ctrl primary channel (half-word +10, low 4 bits): the chain's channel, or with
        # --sync-guide "g_follow" the channel the device listens on (a sender heard on every channel).
        ch = ctx["listen"] if SYNC_GUIDE and ctx.get("g_follow") and "listen" in ctx else ctx.setdefault("channel", rng.randint(1, 13))
        hw = int.from_bytes(frame[10:12], "little")
        frame[10:12] = ((hw & ~0xf) | ch).to_bytes(2, "little")
        if prot:
            sig_len = len(hdr) - 8 + length + 52 + 4   # 802.11 header + (CCMP 8 + LLC/IP/UDP 36 + MIC 8) + payload + FCS
        else:
            sig_len = len(hdr) + length + 36 + 4       # 802.11 header + LLC/IP/UDP 36 + payload + FCS
        word = int.from_bytes(frame[44:48], "little")
        frame[44:48] = ((word & ~0xfff) | (sig_len & 0xfff)).to_bytes(4, "little")
        writes.append((FRAME, bytes(frame)))
        # --sync-guide "g_misc" (per chain): the share of frames the driver reports as MISC (type 3,
        # metadata only, as for HT40 frames); sc_PackCallback runs TOUCH_Find_sync_ht40 on those.
        misc = ctx.setdefault("g_misc", rng.choice((0, 0, 0.5, 1.0))) if SYNC_GUIDE else 0
        if misc and rng.random() < misc:
            args = (ARENA + FRAME, 3)
        else:
            args = (ARENA + FRAME, 2 if ctx.get("clean") or rng.random() < 0.85 else rng.choice((0, 1, 3)))  # DATA mostly
    elif entry == "sc_wifi_scan_done":
        # The scan-done callback esp_wifi calls with (bss list, status). The list (as sc_wifi_scan_done
        # and sc_add_bss read it: +0 next, +4 bssid, +10 ssid (33 bytes, NUL-terminated), +43 primary
        # channel, +44 secondary channel, +45 rssi, +46 authmode, +64 group cipher, +68 pairwise
        # cipher) holds what the radio heard: free values, built in a free buffer.
        # One AP is the chain's relay BSSID on the chain's channel, as when the phone's AP is in range.
        chan = ctx.setdefault("channel", rng.randint(1, 13))
        bssid = ctx.setdefault("bssid", bytes([0x02, 0xc3, 0x5c, 0, 0, rng.randint(1, 250)]))
        # The chain's radio environment: a fixed set of nearby APs (the phone's AP among them);
        # each scan hears a subset, with its own RSSI.
        aps = ctx.get("aps")
        if aps is None:
            aps = [(bssid, chan)] + [(bytes([0x02, 0xc3, 0x5c, 0, 2, rng.randint(1, 250)]), rng.randint(1, 13))
                                     for _ in range(rng.randint(0, 3))]
            ctx["aps"] = aps
            # The relay AP is the bench AP: WPA2-PSK (authmode 3), CCMP pairwise and group (4),
            # matching the CCMP framing of the relay frames; the other APs are free.
            # An open relay AP (ctx["open"]): authmode 0, no cipher.
            relay = (0, 0) if ctx.get("open") else (3, 4)
            ctx["ap_meta"] = [(relay_ssid(rng, ctx) if i == 0 else bytes(rng.choice(b"abcdefgh0123") for _ in range(rng.randint(1, 32))),
                               relay[0] if i == 0 else rng.choice((0, 2, 3, 4, 5)),
                               relay[1] if i == 0 else rng.choice((0, 1, 2, 3, 4))) for i in range(len(aps))]
            # Sometimes a second AP carries the relay SSID under another BSSID (an extended network),
            # ahead of or behind the relay AP in the list: AirKiss's SSID walk then meets an SSID
            # match whose BSSID is not the one it locked on. Search guidance; scan data stay free.
            if rng.random() < 0.25:
                at = rng.randint(0, len(aps))
                aps.insert(at, (bytes([0x02, 0xc3, 0x5c, 0, 3, rng.randint(1, 250)]), rng.randint(1, 13)))
                ctx["ap_meta"].insert(at, (ctx["ap_meta"][0][0], rng.choice((0, 2, 3, 4, 5)), rng.choice((0, 1, 2, 3, 4))))
        heard = [i for i in range(len(aps)) if rng.random() < 0.8] or [0]
        n = len(heard)
        blob = bytearray(APLIST_SIZE)
        for slot, i in enumerate(heard):
            node = bytearray(APNODE)
            if slot + 1 < n:
                node[0:4] = (ARENA + APLIST + (slot + 1) * APNODE).to_bytes(4, "little")
            ssid, auth, cipher = ctx["ap_meta"][i]
            node[4:10] = aps[i][0]
            node[10:10 + len(ssid)] = ssid
            node[43] = aps[i][1]   # primary channel (sc_add_bss: mask bit 1 << +43)
            node[44] = 0           # secondary channel: none (HT20)
            node[45] = (-rng.randint(20, 95)) & 0xff
            node[46] = auth
            node[64] = cipher   # group cipher
            node[68] = cipher   # pairwise cipher
            blob[slot * APNODE:(slot + 1) * APNODE] = node
        writes.append((APLIST, bytes(blob)))
        status = 0 if rng.random() < 0.9 else 1
        args = (ARENA + APLIST, status)
    else:
        args = (0,)
    return entry, args, writes, results


def apply_step(state, step):
    mem = bytearray(state)
    writes, results = step[2], step[3]
    for off, data in writes:
        mem[off:off + len(data)] = data
    for cb, value in results.items():
        if cb not in W.RET_MAP:
            continue
        o = W.RET_MAP[cb] - ARENA
        mem[o:o + 4] = (value & 0xffffffff).to_bytes(4, "little")
    return bytes(mem)


def step_json(step):
    entry, args, writes, results = step[:4]
    out = {"entry": entry, "args": [hex(a) for a in args],
           "writes": [[hex(o), d.hex()] for o, d in writes],
           "results": {k: hex(v) for k, v in results.items() if k != "log_hook"}}
    if "log_hook" in results:
        out["log_hook"] = results["log_hook"]   # the app's log hook for this step (check_results)
    if len(step) > 4:
        out["via"] = step[4]   # "ipc": posted by the previous step through esp_wifi_ipc_internal
    return out


def step_from_json(j):
    step = (j["entry"], tuple(int(a, 16) for a in j["args"]),
            [(int(o, 16), bytes.fromhex(d)) for o, d in j["writes"]],
            {**{k: int(v, 16) for k, v in j["results"].items()}, **({"log_hook": j["log_hook"]} if "log_hook" in j else {})})
    return step + (j["via"],) if "via" in j else step


class Pipeline:
    def __init__(self, work, targets):
        _install_heap()
        obj, defined = libsmartconfig_object(work)
        # Every image roots every pipeline entry, so all retain the same sections and share one
        # layout: a code or rodata address one step leaves in the arena means the same in the next.
        roots = tuple(ENTRIES + TIMER_FNS)
        self._build = (work, obj, defined, targets, roots)
        self.images = {e: Image(work, e, obj, defined, targets, roots) for e in roots}
        ENTRY_IMAGES.update(self.images)
        layouts = {e: elf_symbols(work / e / "retail.elf")[0] for e in roots}
        first = layouts[roots[0]]
        for e, syms in layouts.items():
            if sorted(syms) != sorted(first):
                raise SystemExit(f"pipeline images differ in layout ({roots[0]} vs {e})")
        self.root = pristine([work / e for e in self.images])
        self.syms, self.loaded, _ = elf_symbols(work / ENTRIES[0] / "retail.elf")

    def replay_strict(self, chain, fault_last=None):
        """Replay `chain` from the root checking every step is a legal event and every image is
        unstubbed; returns (state, heap env, captures, edges) of the last step. Fail closed.
        fault_last: the last step must fault (unmapped access) at exactly this "function+0xoff",
        and only there (FAULT_TARGETS fault-outcome captures); state is then None."""
        state, bump, queue = self.root, Heap(), []
        caps, edges = [], []
        for i, step in enumerate(chain):
            if fault_last is not None and i == len(chain) - 1:
                img = self.images.get(step[0])
                if img is None or img.stubbed_sc:
                    raise ChainError(f"step {i}: {step[0]} has no unstubbed pipeline image")
                check_event(bump.env, queue, step)
                check_results(step)
                consume_event(bump.env, step)
                try:
                    img.run(step[1], apply_step(state, step), bump, step[3].get("gap_us", 0), step[3])
                except uc.UcError:
                    pc = img.m.cpu.reg_read(rv.UC_RISCV_REG_PC)
                    fn = max((a for a in img.addr_name if a <= pc), default=0)
                    where = f"{img.addr_name.get(fn, '?')}+{pc - fn:#x}"
                    if where != fault_last:
                        raise ChainError(f"last step faults at {where}, not {fault_last}")
                    return None, bump.env, list(img.captures), list(img.edges)
                raise ChainError(f"last step does not fault (expected {fault_last})")
            img = self.images.get(step[0])
            if img is None:
                raise ChainError(f"step {i}: {step[0]} has no pipeline image")
            if img.stubbed_sc:
                raise ChainError(f"step {i}: {step[0]} image stubs archive bodies {img.stubbed_sc}")
            check_event(bump.env, queue, step)
            check_results(step)
            consume_event(bump.env, step)
            (ret, arena, _), bump, posted = img.run(step[1], apply_step(state, step), bump, step[3].get("gap_us", 0), step[3])
            note_lifecycle(bump.env, step, ret)
            queue.extend(posted)
            state, caps, edges = bytes(arena), list(img.captures), list(img.edges)
        return state, bump.env, caps, edges

    def verify(self, record):
        """Fail-closed check of one stored capture: strict replay, then the `occurrence`-th entry
        of `target` in the last step must match the stored arena hash and argument registers."""
        chain = [step_from_json(j) for j in record["chain"]]
        _, _, caps, _ = self.replay_strict(chain, record.get("fault_at"))
        # A record may capture at another body's entry (capture_target) and carry a free argument
        # in "regs"; then the capture's own registers are "capture_regs".
        target = record.get("capture_target", record["target"])
        hits = [c for c in caps if c[0] == target]
        if record["occurrence"] >= len(hits):
            raise ChainError(f"{target}: occurrence {record['occurrence']} not reached")
        _, snap, regs, _, _ = hits[record["occurrence"]]
        if hashlib.sha256(snap).hexdigest() != record["arena_sha256"]:
            raise ChainError(f"{target}: arena differs at the capture")
        idx = [i for i, c in enumerate(caps) if c[0] == target][record["occurrence"]]
        hook = self.images[chain[-1][0]].hook_records.get(idx)
        if hook != record.get("log_hook"):
            # The recorded log-hook effect must be exactly what the real transition does here.
            raise ChainError(f"{target}: log hook effect differs from the replay")
        if record.get("stack_args"):
            got = {str(i): b.hex() for i, b in (caps[idx][3] or {}).items()}
            want = {i: (v[1] if isinstance(v, list) else v) for i, v in record["stack_args"].items()}
            if any(got.get(i) != h for i, h in want.items()):
                raise ChainError(f"{target}: stack argument bytes differ at the capture")
        if [hex(r) for r in regs] != record.get("capture_regs", record["regs"]):
            raise ChainError(f"{target}: argument registers differ at the capture")
        if "capture_target" in record:
            return snap, [int(r, 16) for r in record["regs"]]
        return snap, regs

    def replay(self, chain, upto=None):
        """Run chain steps from the root; returns (state, bump, captures of the last step, edges)."""
        state, bump = self.root, Heap()
        caps, edges = [], []
        for i, step in enumerate(chain[:upto]):
            img = self.images[step[0]]
            mem = apply_step(state, step)
            consume_event(bump.env, step)
            (ret, arena, _), bump, posted = img.run(step[1], mem, bump, step[3].get("gap_us", 0), step[3])
            note_lifecycle(bump.env, step, ret)
            state, caps, edges = bytes(arena), list(img.captures), list(img.edges)
        return state, bump, caps, edges


class ChainError(Exception):
    """A stored chain that does not replay as a sequence of real transitions (fail closed)."""


PUBLIC_ENTRIES = {"esp_smartconfig_start_local", "esp_smartconfig_stop_local", "esp_smartconfig_set_type_local",
                  "esp_esptouch_set_timeout_local", "esp_smartconfig_fast_mode_local"}


def check_results(step):
    """Raise ChainError if a recorded stub result is not one the real callee can return
    (EXTERNAL_RESULTS), or a recorded Wi-Fi mode is not a wifi_mode_t."""
    for cb, v in step[3].items():
        if cb in EXTERNAL_RESULTS and v not in EXTERNAL_RESULTS[cb]:
            raise ChainError(f"{step[0]}: {cb} result {v:#x} is not one the callee returns")
        if cb == "x_wifi_mode" and v not in WIFI_MODES:
            raise ChainError(f"{step[0]}: Wi-Fi mode {v} out of range")
        if cb == "log_hook":
            # An app log hook may stop, or stop and restart, smartconfig (in domain, reviews 28/33);
            # only on a frame step, only for an opted-in target, with a smartconfig_start_config_t
            # an app can pass (two bools, then the key pointer: NULL or the key right after it).
            ok = (step[0] == "sc_PackCallback" and v.get("target") in W.LOG_HOOK_TARGETS
                  and v.get("action") in ("stop", "stop+start") and int(v.get("ordinal", 0)) >= 1)
            if ok and v["action"] == "stop+start":
                cfg = bytes.fromhex(v.get("config", ""))
                ok = (len(cfg) == 24 and cfg[0] in (0, 1) and cfg[1] in (0, 1)
                      and int.from_bytes(cfg[4:8], "little") in (0, ARENA + CONFIG + 8))
            if not ok:
                raise ChainError(f"{step[0]}: log hook {v} is not one an app can install")


def check_event(env, queue, step):
    """Raise ChainError unless `step` is a legal next event: a queued IPC post (in order), an
    armed timer's own function and argument, a frame while sniffing with sc_PackCallback as the rx
    callback, a scan-done while a scan is pending, or a public API call (set_type only while
    stopped: out of domain between start and stop, coordinator ruling 2026-12-18)."""
    entry, args, via = step[0], step[1], step[4] if len(step) > 4 else None
    if queue:
        if via != "ipc" or (entry, args[0]) != queue[0]:
            raise ChainError(f"{entry} {via}: an IPC post {queue[0]} is pending and runs first")
        queue.pop(0)
        return
    if via == "ipc":
        raise ChainError(f"{entry}: no IPC post pending")
    if via and via.startswith("timer:"):
        tm = env["timers"].get(int(via.split(":")[1], 16))
        if not tm or not tm[2] or tm[0] != entry or tm[1] != args[0]:
            raise ChainError(f"{entry} {via}: no such armed timer ({tm})")
        return
    if via:
        raise ChainError(f"{entry}: unknown event source {via}")
    if entry == "sc_PackCallback":
        if not (env["promisc"] and env["rx_cb"] == "sc_PackCallback"):
            raise ChainError("frame while not sniffing with sc_PackCallback")
        hw = int.from_bytes(step[2][0][1][10:12], "little") if step[2] else 0
        if (hw & 0xf) != env["channel"]:
            raise ChainError(f"frame reports channel {hw & 0xf}, device listens on {env['channel']}")
    elif entry == "sc_wifi_scan_done":
        if not env["scan_pending"]:
            raise ChainError("scan done with no scan pending")
    elif entry == "esp_smartconfig_set_type_local":
        if env.get("started"):
            raise ChainError("set_type between start and stop (out of domain)")
    elif entry not in PUBLIC_ENTRIES:
        raise ChainError(f"{entry}: not an event")


def frame_templates():
    """Frame bytes of the existing sc_PackCallback cases (frame bytes are free input)."""
    out = []
    for args, mem in T.cases("sc_PackCallback", ARENA, V.NVS, V.IC, V.case, base_only=True):
        out.append(bytes(mem)[FRAME:FRAME + 0x180])
    return out


ERRORS, LENGTHS = {}, {}
FAULTS = []  # chains that ended in a body fault (search output only; local triage)


def search(pipe, targets, sites, iters, seed, max_len=24, checkpoint=None):
    """Random chains: each new chain starts at the root, sets a type and starts SmartConfig, then
    applies random steps (frames weighted heaviest). Keeps a capture of target T when T produced
    an outcome at one of `sites[T]` (offset -> set of outcomes already covered) that is new."""
    rng = random.Random(seed)
    templates = frame_templates()
    kept, covered = [], {t: {s: set(o) for s, o in sites.get(t, {}).items()} for t in targets}
    for it in range(iters):
        if checkpoint and it and it % 50 == 0:
            checkpoint(kept, covered, it)
        ctx = {}
        chain = [choose_step(rng, "esp_smartconfig_set_type_local", templates, ctx),
                 choose_step(rng, "esp_smartconfig_start_local", templates, ctx)]
        state, bump = pipe.root, Heap()
        for k in range(max_len):
            if k >= len(chain):
                step = next_event(rng, bump.env, templates, ctx)
                if step is None:
                    break
                chain.append(step)
            step = chain[k]
            img = pipe.images[step[0]]
            consume_event(bump.env, step)
            try:
                (ret, arena, _), bump, posted = img.run(step[1], apply_step(state, step), bump, step[3].get("gap_us", 0), step[3])
                note_lifecycle(bump.env, step, ret)
                if any(name not in pipe.images for name, _ in posted):
                    raise ValueError(f"IPC post of a function with no pipeline image: {posted}")
            except (ValueError, uc.UcError) as exc:
                # A body fault (unmapped access) is the chain's last outcome; anything else is a
                # harness limit. Both end the chain; the report counts them apart.
                kind = "fault" if isinstance(exc, uc.UcError) else "harness"
                if kind == "fault":
                    pc = img.m.cpu.reg_read(rv.UC_RISCV_REG_PC)
                    fn = max((a for a in img.addr_name if a <= pc), default=0)
                    where = f"{img.addr_name.get(fn, '?')}+{pc - fn:#x}"
                else:
                    where = str(exc)[:90]
                ERRORS[(kind, step[0], where)] = ERRORS.get((kind, step[0], where), 0) + 1
                if kind == "fault" or "instruction bound" in where:
                    regs = {n: hex(img.m.cpu.reg_read(getattr(rv, f"UC_RISCV_REG_{n.upper()}")))
                            for n in ("ra", "sp", "a0", "a1", "a2", "a3", "a4", "a5", "s0", "s1", "s2", "s3")}
                    FAULTS.append({"where": where, "step": k, "regs": regs,
                                   "chain": [step_json(x) for x in chain[:k + 1]]})
                chain.pop()
                break
            LENGTHS[k] = LENGTHS.get(k, 0) + 1
            # Posted IPC work runs next, in posting order, before anything else (the Wi-Fi task
            # drains its queue after the current callback returns).
            for j, (name, arg) in enumerate(posted):
                forced = choose_step(rng, name, templates, ctx)
                chain.insert(k + 1 + j, (name, (arg,), forced[2] if name != "sc_PackCallback" else [], forced[3], "ipc"))
            new_by_t = {}
            for t, off, nxt in img.edges:
                cov = covered.get(t, {})
                if off in cov and nxt not in cov[off]:
                    cov[off].add(nxt)
                    new_by_t.setdefault(t, set()).add((off, nxt))
            if new_by_t:
                occ = {}
                for ci, (t, snap, regs, b0, edge_i) in enumerate(img.captures):
                    occ[t] = occ.get(t, -1) + 1
                    if t in new_by_t:
                        kept.append({"target": t, "chain": [step_json(s) for s in chain[:k + 1]], "step": k,
                                     "occurrence": occ[t], "regs": [hex(r) for r in regs],
                                     "arena_sha256": hashlib.sha256(snap).hexdigest(),
                                     # what each archive callee returned to T in this invocation
                                     "callee_returns": [[c, hex(v)] for c, v in img.returns.get(ci, [])],
                                     "new": sorted((hex(a), hex(b)) for a, b in new_by_t[t]),
                                     # Budget: iteration `iteration` of a search of `iters` chains
                                     # (random.Random(seed), chains of at most max_len steps).
                                     "budget": {"seed": seed, "iteration": it, "iters": iters,
                                                "max_len": max_len, "step": k,
                                                **({"sync_guide": True} if SYNC_GUIDE else {}),
                                                **({"no_alloc_fail": True} if NO_ALLOC_FAIL else {})}})
            state = bytes(arena)
    return kept, covered


def consume_event(env, step):
    """Before an event step runs: a scan-done consumes the pending scan, and a one-shot timer that
    fires is no longer armed. The step's own calls may start a new scan or re-arm the timer."""
    if step[0] == "sc_wifi_scan_done":
        env["scan_pending"] = False
    if len(step) > 4 and step[4].startswith("timer:"):
        tm = env["timers"].get(int(step[4].split(":")[1], 16))
        if tm and not tm[3]:
            tm[2] = False


def note_lifecycle(env, step, ret):
    """After a step: start_local returning ESP_OK starts smartconfig; stop_local stops it."""
    if step[0] == "esp_smartconfig_start_local" and ret == 0:
        env["started"] = True
    elif step[0] == "esp_smartconfig_stop_local":
        env["started"] = False


def next_event(rng, env, templates, ctx):
    """A legal next event given the environment the archive set up (Heap.env): a frame only while
    sniffing with sc_PackCallback registered, a scan-done only while a scan is pending, a timer only
    for an armed timer (its own function and argument), and the public API calls at any time."""
    options = []
    # The relay AP's frames are heard only while the device listens on the AP's channel.
    if SYNC_GUIDE and env["promisc"] and env["rx_cb"] == "sc_PackCallback" and ctx.setdefault("g_follow", rng.random() < 0.3) \
            and 1 <= env["channel"] <= 13:
        ctx["listen"] = env["channel"]
        options.append((40, lambda: choose_step(rng, "sc_PackCallback", templates, ctx)))
    elif env["promisc"] and env["rx_cb"] == "sc_PackCallback" and env["channel"] == ctx.get("channel"):
        options.append((40, lambda: choose_step(rng, "sc_PackCallback", templates, ctx)))
    if env["scan_pending"]:
        options.append((8, lambda: choose_step(rng, "sc_wifi_scan_done", templates, ctx)))
    for ptimer, (fn, arg, armed, repeat) in sorted(env["timers"].items()):
        if armed and fn in ENTRY_IMAGES:
            def fire(fn=fn, arg=arg, ptimer=ptimer):
                st = choose_step(rng, fn, templates, ctx)
                return (fn, (arg,), [], st[3], f"timer:{ptimer:#x}")
            options.append((3, fire))
    # App calls are rare next to radio and timer events (search guidance; any order stays legal).
    options += [(0.02, lambda: choose_step(rng, "esp_smartconfig_stop_local", templates, ctx)),
                (0.02, lambda: choose_step(rng, "esp_smartconfig_start_local", templates, ctx))]
    # Domain exclusion (coordinator ruling, 2026-12-18): esp_smartconfig_set_type between start and
    # stop is out of domain. IDF documents the precondition ("set it before calling
    # esp_smartconfig_start"); a call breaking a documented API precondition is app misuse. The
    # event model offers set_type only while smartconfig is stopped.
    if not env.get("started"):
        options.append((0.01, lambda: choose_step(rng, "esp_smartconfig_set_type_local", templates, ctx)))
    w = [o[0] for o in options]
    return rng.choices(options, w)[0][1]()


def capture_record(pipe, chain, target, occurrence=0, fault_at=None):
    """The stored form of a capture: the `occurrence`-th entry of `target` in the last step of
    `chain` (strict replay). fault_at: the last step faults there, after the capture (a
    FAULT_TARGETS fault-outcome case; verify requires the same fault)."""
    _, _, caps, _ = pipe.replay_strict(chain, fault_at)
    idx = [i for i, c in enumerate(caps) if c[0] == target][occurrence]
    _, snap, regs, _, _ = caps[idx]
    rec = {"target": target, "chain": [step_json(s) for s in chain], "step": len(chain) - 1,
           "occurrence": occurrence, "regs": [hex(r) for r in regs],
           "arena_sha256": hashlib.sha256(snap).hexdigest()}
    if fault_at is not None:
        rec["fault_at"] = fault_at
    hook = pipe.images[chain[-1][0]].hook_records.get(idx)
    if hook is not None:
        rec["log_hook"] = hook
    if caps[idx][3]:
        rec["stack_args"] = {str(i): b.hex() for i, b in caps[idx][3].items()}
    # what each archive callee returned to the target in this invocation (convert: stub results)
    rec["callee_returns"] = [[c, hex(v)] for c, v in pipe.images[chain[-1][0]].returns.get(idx, [])]
    return rec


def selftest(pipe, seed=1):
    """Fail-closed replay checks: a real chain verifies; a mutated root state word, an image that
    stubs an archive body, a frame before sniffing starts and an unarmed timer event all fail."""
    rng, templates, ctx = random.Random(seed), frame_templates(), {}
    chain = [choose_step(rng, "esp_smartconfig_set_type_local", templates, ctx),
             choose_step(rng, "esp_smartconfig_start_local", templates, ctx)]
    for step in chain:
        step[3].update({k: 1 for k in ALLOC_SLOTS})
        for k in list(step[3]):
            if k.startswith("esp_wifi"):
                step[3][k] = 0
    _, env, _, _ = pipe.replay_strict(chain)
    if not env["scan_pending"]:
        raise SystemExit("selftest: start_local left no scan pending")
    scan = choose_step(rng, "sc_wifi_scan_done", templates, ctx)
    chain.append(scan)
    record = capture_record(pipe, chain, "sc_wifi_scan_done")
    pipe.verify(json.loads(json.dumps(record)))          # (a) verifies, also after a JSON round trip
    failures = []

    def expect_fail(label, fn):
        try:
            fn()
        except ChainError as exc:
            print(f"selftest: {label}: rejected ({exc})")
            return
        failures.append(label)

    root = pipe.root
    off = W.LAYOUT["g_sync_len_min"][1]   # initialised data no step of this chain writes
    pipe.root = root[:off] + bytes([root[off] ^ 1]) + root[off + 1:]   # (b) one state word mutated
    expect_fail("mutated state word", lambda: pipe.verify(record))
    pipe.root = root
    work, obj, defined, targets, roots = pipe._build
    real = pipe.images["sc_wifi_scan_done"]
    pipe.images["sc_wifi_scan_done"] = Image(work, "sc_wifi_scan_done", obj, defined, targets, roots,
                                             drop=frozenset({"sc_add_bss"}), tag=".stubbed")
    expect_fail("stubbed sc_* step", lambda: pipe.verify(record))   # (c)
    pipe.images["sc_wifi_scan_done"] = real
    frame = choose_step(rng, "sc_PackCallback", templates, ctx)
    expect_fail("frame before sniffing", lambda: pipe.replay_strict(chain[:1] + [frame]))   # (d)
    timer = ("sc_channel_timer_cb", (0,), [], {"gap_us": 1000}, "timer:0x4020ac")
    expect_fail("unarmed timer", lambda: pipe.replay_strict(chain[:2] + [timer]))   # (e)
    snap, regs = pipe.verify(record)                      # restored: verifies again
    if window_pointers(snap, regs[:2]):
        failures.append("real capture flagged by the allocator-window check")
    planted = bytearray(snap)
    planted[0x2a00:0x2a04] = (ARENA + FIXTURE_ALLOC[0] + 0x40).to_bytes(4, "little")   # (f)
    if window_pointers(bytes(planted), regs[:2]):
        print("selftest: pointer into the allocator window: rejected")
    else:
        failures.append("pointer into the allocator window")
    if failures:
        raise SystemExit(f"selftest: accepted what it must reject: {failures}")
    if aes128_encrypt_block(bytes(range(16)), bytes.fromhex("00112233445566778899aabbccddeeff")).hex() \
            != "69c4e0d86a7b0430d8cdb78070b4c55a":
        failures.append("AES-128 FIPS-197 C.1 vector")
        raise SystemExit(f"selftest: accepted what it must reject: {failures}")
    print("selftest: ok")


def pack_chain(chain):
    """Stored form of a chain (list of step_json): a frame write is stored as the bytes that differ
    from the chain's previous frame write ("frame_diff"); everything else as step_json has it."""
    out, prev, last = [], bytes(0x180), {}
    for st in chain:
        st = dict(st)
        # stub results: only those that differ from the previous step's (restored on unpack)
        res = st.get("results", {})
        st["results"] = {k: v for k, v in res.items() if last.get(k) != v}
        gone = sorted(k for k in last if k not in res)
        if gone:
            st["results_gone"] = gone
        last = dict(res)
        writes = []
        for off, data in st.get("writes", []):
            d = bytes.fromhex(data)
            if int(off, 16) == FRAME and len(d) == len(prev):
                runs, o = [], 0
                while o < len(d):
                    if d[o] != prev[o]:
                        e = o
                        while e < len(d) and d[e] != prev[e]:
                            e += 1
                        runs.append([o, d[o:e].hex()])
                        o = e
                    else:
                        o += 1
                st["frame_diff"] = runs
                prev = d
            else:
                writes.append([off, data])
        st["writes"] = writes
        out.append(st)
    return out


def unpack_chain(packed):
    out, prev, last = [], bytearray(0x180), {}
    for st in packed:
        st = dict(st)
        res = dict(last)
        for k in st.pop("results_gone", []):
            res.pop(k, None)
        res.update(st.get("results", {}))
        st["results"] = res
        last = dict(res)
        if "frame_diff" in st:
            for o, data in st.pop("frame_diff"):
                d = bytes.fromhex(data)
                prev[o:o + len(d)] = d
            st["writes"] = [[hex(FRAME), bytes(prev).hex()]] + st["writes"]
        out.append(st)
    return out


def load_chains(data):
    """The stored chains table: "chains_z" (zlib + base64 of the packed table) or plain "chains"."""
    if "chains_z" in data:
        import base64
        import zlib
        return json.loads(zlib.decompress(base64.b64decode(data["chains_z"])))
    return data.get("chains", {})


def write_stored(path, data, chains):
    import base64
    import zlib
    data = {k: v for k, v in data.items() if k not in ("chains", "chains_z")}
    data["chains_z"] = base64.b64encode(zlib.compress(json.dumps(chains, separators=(",", ":")).encode(), 9)).decode()
    path.write_text(json.dumps(data, indent=1) + "\n")


def expand_records(data):
    """Records of a search output ("kept") or a stored sc_chains file ("cases" + "chains")."""
    if not isinstance(data, dict):
        return data
    if "kept" in data:
        return data["kept"]
    chains = {k: unpack_chain(v) for k, v in load_chains(data).items()}
    out = []
    for c in data.get("cases", []):
        r = dict(c)
        if "chain_id" in r:
            r["chain"] = chains[r["chain_id"]][:r["step"] + 1]
        out.append(r)
    return out


FIXTURE_ALLOC = (0x100, 0x580)   # wave49 fixture allocator window (wave49_callbacks ALLOC_BASE/END)
STACK = (0x700000, 0x900000)     # the oracle's stack region (as wave49_callbacks' "SP" mapping)
# Bodies whose argument is a caller's stack local, relocated into the arena for grading (convert):
# body -> bytes copied. sc_recv_callback_broadcast's a0 is sc_recv_callback's 48-byte frame at sp+8
# (sc_esptouch_v2.o sc_recv_callback 0x44); the body only loads through it (review 33, §C 1).
STACK_ARG_TARGETS = {"sc_recv_callback_broadcast": 40}
STACK_ARG_OFF = 0x3f00   # arena bytes no pipeline image, pipeline heap (HEAP_HI) or wave49 fixture word uses


def window_pointers(snap, regs):
    """Aligned arena words and argument registers that point into the fixture allocator window:
    the grading fixture's allocator writes there, so a stored case must not hold such a pointer."""
    lo, hi = ARENA + FIXTURE_ALLOC[0], ARENA + FIXTURE_ALLOC[1]
    hits = [f"arena+{o:#x}" for o in range(0, len(snap) - 3, 4)
            if lo <= int.from_bytes(snap[o:o + 4], "little") < hi]
    return hits + [f"a{i}" for i, r in enumerate(regs) if lo <= r < hi]


def convert(pipe, records, out_dir):
    """Stored cases (oracle/rv32/sc_chains/<body>.json) from kept captures. Each capture is first
    replayed strictly (Pipeline.verify). Its arena is stored as a diff against the body's own
    wave49 base case, with the capture's sha256; the archive callees' returns inside that
    invocation become the case's stub results (first value; a callee that returned differing
    values is listed in multi_valued, and the grader decides what the case reaches). Rejected:
    an argument into the stack, any pointer into the fixture allocator window."""
    by_body, rejected = {}, []
    for r in records:
        t = r["target"]
        snap, regs = pipe.verify(r)
        args0, base_mem = next(iter(T.cases(t, ARENA, V.NVS, V.IC, V.case, base_only=True)))
        if "capture_target" in r:
            regs = [int(x, 16) for x in r["regs"]]
        arity = len(args0)
        stack_args = {}
        if r.get("stack_args") and t in STACK_ARG_TARGETS:
            # The caller's stack local, copied into the arena at STACK_ARG_OFF (STACK_ARG_TARGETS).
            regs, off = list(regs), STACK_ARG_OFF
            for i, h in sorted(r["stack_args"].items()):
                i = int(i)
                if i < arity and STACK[0] <= regs[i] < STACK[1]:
                    stack_args[str(i)] = [hex(off), h]
                    regs[i] = ARENA + off
                    off += (len(h) // 2 + 15) & ~15
        why = [f"a{i} -> stack" for i, v in enumerate(regs[:arity]) if STACK[0] <= v < STACK[1]]
        why += window_pointers(snap, regs[:arity])[:4]
        if why:
            rejected.append((t, r["step"], why))
            continue
        base_mem = bytes(base_mem)
        diff, o = [], 0
        while o < len(snap):
            if snap[o] != base_mem[o]:
                e = o
                while e < len(snap) and (snap[e] != base_mem[e] or (e + 8 < len(snap) and snap[e:e + 8] != base_mem[e:e + 8])):
                    e += 1
                diff.append([hex(o), snap[o:e].hex()])
                o = e
            else:
                o += 1
        rets, multi = {}, []
        for callee, value in r.get("callee_returns", []):
            if callee not in W.RET_MAP:
                continue
            if callee in rets and rets[callee] != value and callee not in multi:
                multi.append(callee)
            rets.setdefault(callee, value)
        case = {"target": t, "chain_full": r["chain"], "step": r["step"], "occurrence": r["occurrence"],
                "regs": [hex(x) for x in regs] if stack_args else r["regs"], "arity": arity, "arena_sha256": r["arena_sha256"], "arena_diff": diff,
                "ret_map": rets, "multi_valued": multi, "budget": r.get("budget"),
                "pipeline_new_outcomes": r.get("new", [])}
        for key in ("capture_target", "capture_regs", "occurrence_note", "provenance", "fault_at", "log_hook"):
            if key in r:
                case[key] = r[key]
        if stack_args:
            case["stack_args"] = stack_args
            case.setdefault("capture_regs", r.get("capture_regs", r["regs"]))
        by_body.setdefault(t, []).append(case)
    out_dir.mkdir(parents=True, exist_ok=True)
    for t, cases in sorted(by_body.items()):
        path = out_dir / f"{t}.json"
        prior = json.loads(path.read_text()) if path.is_file() else {}
        old = prior.get("cases", [])
        chains = load_chains(prior)
        for c in cases:
            # One stored chain per search iteration: a case's chain is a prefix of it.
            full = c.pop("chain_full")
            b = c.get("budget") or {}
            cid = f"seed{b.get('seed')}-it{b.get('iteration')}"
            if b.get("hook"):
                # a log-hook variant of one step: its own chain (the prefix is shared, the step is not)
                cid += f"-s{b['step']}-{b['hook']}"
            have = unpack_chain(chains[cid]) if cid in chains else []
            if len(full) > len(have):
                if have and full[:len(have)] != have:
                    raise SystemExit(f"convert: {t}: chains of {cid} disagree")
                chains[cid] = pack_chain(full)
            elif full != have[:len(full)]:
                raise SystemExit(f"convert: {t}: chains of {cid} disagree")
            c["chain_id"] = cid
        ident = lambda c: (c["arena_sha256"], tuple(c["regs"][:c["arity"]]), json.dumps(c["ret_map"], sort_keys=True),
                           json.dumps(c.get("log_hook"), sort_keys=True), c.get("fault_at"))
        seen = {ident(c) for c in old}
        for c in cases:
            key = ident(c)
            if key not in seen:
                seen.add(key)
                old.append(c)
        write_stored(path, {"body": t, "generator": "oracle/rv32/sc_pipeline.py convert",
                            "note": "pipeline_new_outcomes are search diagnostics, not coverage; "
                                    "the grader measures what these cases reach; chains_z is the "
                                    "chains table (zlib, base64) that tier 2 replays",
                            "cases": old}, chains)
        print(f"convert: {t}: {len(old)} stored cases")
    for t, step, why in rejected:
        print(f"convert: rejected {t} step {step}: {why}")
    return by_body, rejected


def fresh_case_edges(body, work):
    """verify.py --case-edges for `body` on the tree as it is now (its ledger source), so prune
    always measures the stored cases it is about to rewrite."""
    ledger = json.loads((HERE.parents[1] / "ledger/esp32c3.json").read_text())["entries"]
    source = next(e["source"] for k, e in ledger.items() if k.split("@")[0] == body and e.get("source"))
    edges = Path(work) / f"{body}.edges.json"
    # as tools/regress.py grades it: verify.py under uv with its own pinned dependencies
    proc = subprocess.run(["uv", "run", "-q", "--script", str(HERE / "verify.py"), body, str(HERE.parents[1] / source),
                           "--receipt", str(Path(work) / f"{body}.receipt.json"), "--case-edges", str(edges)],
                          cwd=HERE.parents[1], capture_output=True, text=True)
    if proc.returncode or not edges.is_file():
        raise SystemExit(f"prune: grading {body} failed: {proc.stderr[-1500:]}")
    return edges


def prune(path, edges_path):
    """Keep only the stored cases the grader shows are needed: a case stays if it reaches an
    in-domain (site, outcome) edge that no other case of the body (the generic and searched
    cases, then the stored cases already kept, richest first) reaches, or if it is a fault-outcome
    case (fault_at). `edges_path` is
    verify.py --case-edges output for this body (tools/regress.py --case-edges). When that output
    tags the stored cases and their twins ("stored": the case's index in the file), the tags decide
    which cases are stored and which twins belong to each; otherwise (older output) the stored cases
    must come last (targets.sc_chain_cases), followed only by the in-domain twins of the body's
    labelled cases (targets._w49_stub_domain), in labelling order, and their arguments must match. A
    stored case that is itself labelled is credited with its twins' edges."""
    data = json.loads(path.read_text())
    stored = data["cases"]
    per_case = json.loads(Path(edges_path).read_text())["cases"]
    edges = lambda c: {(s, o) for s, outs in c["edges"].items() for o in outs} if c.get("beyond_domain") is None else set()
    want = [[int(r, 16) for r in sc["regs"][:sc["arity"]]] for sc in stored]
    if any("stored" in c for c in per_case):
        # verify.py --case-edges names each stored case and each of its twins (targets.SC_CHAIN_TAG).
        # The position rule below cannot place them since twins became variants (audit A-1222: up to
        # three per labelled case, plus argument twins), so the tags decide: a stored case is credited
        # with the in-domain edges of itself and its twins; every untagged case counts as covered.
        tagged = {}
        for k, c in enumerate(per_case):
            if "stored" in c:
                tagged.setdefault(c["stored"], []).append(k)
        if sorted(tagged) != list(range(len(stored))) or any(
                [a & 0xffffffff for a in per_case[ks[0]]["args"]] != want[i] for i, ks in tagged.items()
                if per_case[ks[0]].get("beyond_domain") is None):
            raise SystemExit(f"prune: {path.name}: the tagged cases do not match the stored cases")
        covered = set().union(*(edges(c) for c in per_case if "stored" not in c))
        mine = [(i, set().union(*(edges(per_case[k]) for k in tagged[i]))) for i in range(len(stored))]
        return _prune_keep(path, data, stored, covered, mine)
    args = lambda k: [a & 0xffffffff for a in per_case[k]["args"]]
    labelled = lambda ks: [k for k in ks if per_case[k].get("beyond_domain") is not None]
    # The block start: the twins after it are one per labelled case of the whole body.
    first = next((k for k in range(len(per_case) - len(stored), -1, -1)
                  if all(args(k + i) == w for i, w in enumerate(want))
                  and len(per_case) - k - len(stored) == len(labelled(range(k + len(stored))))), None)
    if first is None:
        raise SystemExit(f"prune: {path.name}: the stored cases are not the body's last cases before its twins")
    end = first + len(stored)
    own = labelled(range(first, end))           # their twins are the last len(own) cases
    twin_of = dict(zip(own, range(len(per_case) - len(own), len(per_case))))
    covered = set().union(*(edges(c) for c in per_case[:first] + per_case[end:len(per_case) - len(own)]))
    mine = [(i, edges(per_case[twin_of.get(first + i, first + i)])) for i in range(len(stored))]
    return _prune_keep(path, data, stored, covered, mine)


def _prune_keep(path, data, stored, covered, mine):
    """prune's choice: fault-outcome, builder-base and log-hook cases, then greedy edge cover."""
    # A fault-outcome case (fault_at; FAULT_TARGETS) is kept for its fault, which is not an edge; a
    # builder base (header_base; targets.w49_recv_header_cases) for the cases derived from it.
    keep = [i for i, _ in mine if "fault_at" in stored[i] or stored[i].get("header_base")]
    # A log-hook case (log_hook) is kept for the hook outcome it shows: one per action, fault and
    # path (its edge set), even when its edges are covered elsewhere.
    hook_seen = set()
    for i, e in mine:
        h = stored[i].get("log_hook")
        if h and i not in keep:
            key = (h["action"], stored[i].get("fault_at"), frozenset(e))
            if key not in hook_seen:
                hook_seen.add(key)
                keep.append(i)
    mine = [m for m in mine if m[0] not in keep]
    while True:
        best = max(mine, key=lambda m: len(m[1] - covered), default=None)
        if best is None or not best[1] - covered:
            break
        keep.append(best[0])
        covered |= best[1]
        mine.remove(best)
    kept = [stored[i] for i in sorted(keep)]
    ids = {c["chain_id"] for c in kept}
    data["cases"] = kept
    write_stored(path, data, {k: v for k, v in load_chains(data).items() if k in ids})
    print(f"prune: {path.name}: kept {len(kept)} of {len(stored)} stored cases, {len(ids)} chains")


def stored_byte_runs(data):
    """Every byte run a stored sc_chains file carries: arena diffs, and every write and frame diff
    of its chains."""
    for c in data.get("cases", []):
        for off, h in c["arena_diff"]:
            yield f"case step {c['step']} arena {off}", bytes.fromhex(h)
        for off, h in c.get("log_hook", {}).get("writes", []):
            yield f"case step {c['step']} log hook {off}", bytes.fromhex(h)
    for cid, chain in load_chains(data).items():
        for i, st in enumerate(chain):
            for off, h in st.get("writes", []):
                yield f"chain {cid} step {i} write {off}", bytes.fromhex(h)
            for off, h in st.get("frame_diff", []):
                yield f"chain {cid} step {i} frame +{off}", bytes.fromhex(h)


def trivial_window(w):
    """Windows that occur in any binary and carry nothing of an archive: fewer than 4 non-zero
    bytes; only 0x00 and 0xff (the broadcast address, masks); or only small counters (<= 0x0f)."""
    nz = [b for b in w if b]
    return len(nz) < 4 or set(nz) == {0xff} or max(nz) <= 0x0f


def vendor_windows(paths, archives, window=16):
    """16-byte windows of stored bytes that occur in the pinned archives (trivial windows
    excluded, trivial_window). Returns [(file, where, offset, hex)]."""
    blob = b"".join(Path(a).read_bytes() for a in archives)
    hits = []
    for path in paths:
        data = json.loads(Path(path).read_text())
        for where, run in stored_byte_runs(data):
            for o in range(0, len(run) - window + 1):
                w = run[o:o + window]
                if not trivial_window(w) and w in blob:
                    hits.append((Path(path).name, where, o, w.hex()))
    return hits


CMP_PROVENANCE = {
    "argument": "free (peer header byte): header[3] of the ESP-Touch v2 header group, chosen by the sender",
    "state_point": "sc_recv_completed entry. On the !had_bssid path sc_recv_completed writes nothing that "
                   "sc_cmp_bssid_crc reads between its entry and the call at +0x7ba (decode-path "
                   "non-interference below), so the state at the call equals the captured entry state.",
    "read_set": "sc_cmp_bssid_crc loads (section-aware): pAPListHead and its nodes (+49, +84, +88); its "
                "argument; g_change_ap (byte); lock_type+4; g_config_data -> cfg+0xa36 and cfg+0xaed; "
                "SnifGlob/SC_TAG/g_osi_funcs_p for logging.",
    "decode_path_non_interference": "sc_recv_completed 0x0..0xb2, .L108 (0x746..0x758), .L130 "
                "(0x7b4..0x7ba), and sc_decode_data.part.0, memcmp, memcpy, esp_crc8 on that path, neither "
                "read nor write g_change_ap, lock_type+4, cfg+0xa36 or cfg+0xaed. Their other writers are "
                "the sync and lock writers (sc_is_sync_frame, ht40_scanning_sync_frame, "
                "sc_recv_callback_broadcast, sc_recv_callback_ht40_ctrl, "
                "sc_ht40_get_qos_auth_group_info), the session lifecycle (TOUCH_v2_init_glob / "
                "TOUCH_v2_free_glob), sc_recv_completed's band-mode AUTO branch (infeasible on the C3) and "
                "sc_cmp_bssid_crc itself.",
    "approval": "coordinator, 2026-12-19 (sc_cmp_bssid_crc reclassified to cases; zero-BSSID relay AP)",
}


def cmp_bssid_records(pipe, iters, seed, max_len, per_chain=3, recv=False):
    """sc_cmp_bssid_crc cases (coordinator approval 2026-12-19): v2 chains whose relay AP and
    frames use the all-zero BSSID (a peer may beacon as 00:00:00:00:00:00), captured at
    sc_recv_completed's entry while the record's BSSID (cfg+0xaee) is still zero, so a decoded
    header takes the !had_bssid call. The argument is free: the CRC-8 of each scanned BSSID (the
    matching branches) and one value no scanned BSSID has.
    recv: sc_recv_completed's own cases from the same chains (C3 snowball 07, coordinator
    2026-12-19): every other chain uses a non-zero relay BSSID instead, and each capture where the
    header is still to be decoded (cfg+0xa38 = 0, the +0x44 test) is one record, the body's real
    argument."""
    rng = random.Random(seed)
    templates = frame_templates()
    cd_off = W.LAYOUT["g_config_data"][1]
    head_off = W.LAYOUT["pAPListHead"][1]
    out, seen = [], set()
    for it in range(iters):
        ctx = {"bssid": bytes(6), "clean": True}
        if recv and it % 2:
            ctx["bssid"] = bytes([0x02, 0xc3, 0x5c, 0, 0, rng.randint(1, 250)])
        if recv:
            ctx["open"] = it % 4 < 2
        st = choose_step(rng, "esp_smartconfig_set_type_local", templates, ctx)
        chain = [(st[0], (3,), st[2], st[3])]
        ctx["sc_type"] = 3
        chain.append(choose_step(rng, "esp_smartconfig_start_local", templates, ctx))
        state, heap, n = pipe.root, Heap(), 0
        for k in range(max_len):
            if k >= len(chain):
                step = next_event(rng, heap.env, templates, ctx)
                if step is None:
                    break
                chain.append(step)
            step = chain[k]
            img = pipe.images[step[0]]
            consume_event(heap.env, step)
            try:
                (ret, arena, _), heap, posted = img.run(step[1], apply_step(state, step), heap,
                                                       step[3].get("gap_us", 0), step[3])
            except (ValueError, uc.UcError):
                break
            note_lifecycle(heap.env, step, ret)
            for j, (name, arg) in enumerate(posted):
                forced = choose_step(rng, name, templates, ctx)
                chain.insert(k + 1 + j, (name, (arg,), forced[2] if name != "sc_PackCallback" else [], forced[3], "ipc"))
            occ = -1
            for t, snap, regs, _, _ in img.captures:
                if t != "sc_recv_completed":
                    continue
                occ += 1
                cfg = int.from_bytes(snap[cd_off:cd_off + 4], "little")
                if not (ARENA <= cfg < ARENA + ARENA_BYTES):
                    continue
                if recv:
                    h = hashlib.sha256(snap).hexdigest()
                    if snap[cfg - ARENA + 0xa38] == 0 and h not in seen:
                        seen.add(h)
                        out.append({"target": "sc_recv_completed", "chain": [step_json(x) for x in chain[:k + 1]],
                                    "step": k, "occurrence": occ, "regs": [hex(r) for r in regs],
                                    "arena_sha256": h,
                                    "budget": {"seed": seed, "iteration": it, "iters": iters, "max_len": max_len, "step": k}})
                        n += 1
                    continue
                if snap[cfg - ARENA + 0xaee:cfg - ARENA + 0xaf4] != bytes(6):
                    continue
                h = hashlib.sha256(snap).hexdigest()
                if h in seen:
                    continue
                seen.add(h)
                crcs, node = set(), int.from_bytes(snap[head_off:head_off + 4], "little")
                node = int.from_bytes(snap[node - ARENA + 88:node - ARENA + 92], "little") if node else 0
                while node and ARENA <= node < ARENA + ARENA_BYTES and len(crcs) < 16:
                    crcs.add(W._crc8_maxim(bytes(snap[node - ARENA:node - ARENA + 6])))
                    node = int.from_bytes(snap[node - ARENA + 88:node - ARENA + 92], "little")
                other = next(b for b in range(256) if b not in crcs)
                for b in sorted(crcs) + [other]:
                    out.append({"target": "sc_cmp_bssid_crc", "capture_target": "sc_recv_completed",
                                "chain": [step_json(x) for x in chain[:k + 1]], "step": k, "occurrence": occ,
                                "capture_regs": [hex(r) for r in regs], "regs": [hex(b)],
                                "arena_sha256": h, "provenance": CMP_PROVENANCE,
                                "budget": {"seed": seed, "iteration": it, "iters": iters, "max_len": max_len, "step": k}})
                n += 1
            state = bytes(arena)
            if n >= per_chain:
                break
    return out


def hook_records(pipe, iters, seed, max_len, target="sc_recv_callback_broadcast", per_chain=4):
    """Cases with a re-entrant app log hook (C3 snowball 07, coordinator approval 2026-12-19):
    ESP-Touch v2 chains started with enable_log = 1; at each frame step whose `target` entry runs
    with logging on, the same step is also run with an app hook at its 1st..3rd _log_write from the
    target that stops smartconfig, or stops and restarts it (enable_log 0 or 1, no key). A hook that
    fires gives one record (capture_record: strict replay, the hook's recorded effect); one whose
    step then faults gives a fault-outcome record (fault_at), for FAULT_TARGETS bodies."""
    rng = random.Random(seed)
    templates = frame_templates()
    log_off = W.LAYOUT["SnifGlob"][1] + 24
    out, seen = [], set()
    for it in range(iters):
        ctx = {"clean": True, "sc_type": 3}
        st = choose_step(rng, "esp_smartconfig_set_type_local", templates, ctx)
        chain = [(st[0], (3,), st[2], st[3])]
        start = choose_step(rng, "esp_smartconfig_start_local", templates, ctx)
        writes = [(o, bytes([1]) + d[1:]) if o == CONFIG else (o, d) for o, d in start[2]]
        chain.append((start[0], start[1], writes, start[3]))
        state, heap, n = pipe.root, Heap(), 0
        for k in range(max_len):
            if k >= len(chain):
                step = next_event(rng, heap.env, templates, ctx)
                if step is None:
                    break
                chain.append(step)
            step = chain[k]
            img = pipe.images[step[0]]
            env0 = heap.copy()
            consume_event(heap.env, step)
            try:
                (ret, arena, _), heap, posted = img.run(step[1], apply_step(state, step), heap,
                                                       step[3].get("gap_us", 0), step[3])
            except (ValueError, uc.UcError):
                break
            note_lifecycle(heap.env, step, ret)
            caps = [i for i, c in enumerate(img.captures) if c[0] == target and c[1][log_off] == 1]
            if step[0] == "sc_PackCallback" and caps and n < per_chain:
                for action in ("stop", "stop+start"):
                    cfg = bytes([rng.choice((0, 1)), 0, 0, 0]) + bytes(4) + bytes(16)
                    for ordinal in (1, 2, 3):
                        spec = {"target": target, "ordinal": ordinal, "action": action}
                        if action == "stop+start":
                            spec["config"] = cfg.hex()
                        variant = (step[0], step[1], step[2], dict(step[3], log_hook=spec)) + tuple(step[4:])
                        trial = chain[:k] + [variant]
                        where = None
                        try:
                            h = env0.copy()
                            consume_event(h.env, variant)
                            img.run(variant[1], apply_step(state, variant), h, variant[3].get("gap_us", 0), variant[3])
                        except uc.UcError:
                            pc = img.m.cpu.reg_read(rv.UC_RISCV_REG_PC)
                            fn = max((a for a in img.addr_name if a <= pc), default=0)
                            where = f"{img.addr_name.get(fn, '?')}+{pc - fn:#x}"
                        except ValueError:
                            continue   # e.g. a use after free in the rest of the step: not a case
                        if not img.hook_records:
                            continue
                        idx = min(img.hook_records)
                        occ = [i for i, c in enumerate(img.captures) if c[0] == target].index(idx)
                        try:
                            rec = capture_record(pipe, trial, target, occ, fault_at=where)
                        except (ChainError, ValueError, uc.UcError):
                            continue
                        key = (rec["arena_sha256"], json.dumps(rec.get("log_hook"), sort_keys=True), where)
                        if key in seen:
                            continue
                        seen.add(key)
                        rec["budget"] = {"seed": seed, "iteration": it, "iters": iters, "max_len": max_len, "step": k,
                                         "hook": f"{action}@{ordinal}"}
                        out.append(rec)
                        n += 1
                        break
            for j, (name, arg) in enumerate(posted):
                forced = choose_step(rng, name, templates, ctx)
                chain.insert(k + 1 + j, (name, (arg,), forced[2] if name != "sc_PackCallback" else [], forced[3], "ipc"))
            state = bytes(arena)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("search", "selftest", "verify", "convert", "prune", "vendor-check",
                                        "cmpcases", "recvcases", "mark-header-bases", "hookcases"))
    ap.add_argument("--targets", help="search: JSON {body: {site_hex: [outcome_hex, ...]}}: one-way sites and the outcomes already covered")
    ap.add_argument("--iters", type=int, default=50)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--max-len", type=int, default=24)
    ap.add_argument("--sync-guide", action="store_true", help="search: sync-threshold guidance (SYNC_GUIDE; sc-lengths)")
    ap.add_argument("--no-alloc-fail", action="store_true", help="search: every allocation succeeds (NO_ALLOC_FAIL)")
    ap.add_argument("--out", type=Path, help="search: where to write the kept captures")
    ap.add_argument("--chains", type=Path, help="verify / convert: a search output or a stored sc_chains file")
    ap.add_argument("--cases-dir", type=Path, default=HERE / "sc_chains", help="convert: where stored cases go")
    a = ap.parse_args(argv)
    global SYNC_GUIDE, NO_ALLOC_FAIL
    SYNC_GUIDE, NO_ALLOC_FAIL = a.sync_guide, a.no_alloc_fail
    if a.command == "vendor-check":
        # No stored file may carry retail bytes: no 16-byte window of any stored byte run may occur
        # in the pinned C3 Wi-Fi, PHY or BT archives (IDF_PATH).
        import glob
        import os
        idf = Path(os.environ["IDF_PATH"])
        archives = sorted(glob.glob(str(idf / "components/esp_wifi/lib/esp32c3/*.a"))
                          + glob.glob(str(idf / "components/esp_phy/lib/esp32c3/*.a"))
                          + glob.glob(str(idf / "components/bt/controller/lib_esp32c3_family/esp32c3/*.a")))
        paths = [a.chains] if a.chains else sorted((HERE / "sc_chains").glob("*.json"))
        hits = vendor_windows(paths, archives)
        print(f"vendor-check: {len(paths)} stored files, {len(archives)} archives, {len(hits)} matching windows")
        for h in hits[:20]:
            print("vendor-check: MATCH", *h)
        if hits:
            raise SystemExit(1)
        return
    if a.command == "mark-header-bases":
        # Marks the stored sc_recv_completed cases targets.w49_recv_header_bases selects (run before
        # prune, which keeps them).
        if not a.chains:
            ap.error("mark-header-bases needs --chains (the stored file)")
        data = json.loads(a.chains.read_text())
        base = list(T.cases(data["body"], ARENA, V.NVS, V.IC, V.case, base_only=True))
        picks = set(T.w49_recv_header_bases(data["body"], base, ARENA))
        for i, c in enumerate(data["cases"]):
            c.pop("header_base", None)
            if i in picks:
                c["header_base"] = True
        write_stored(a.chains, data, load_chains(data))
        print(f"mark-header-bases: {len(picks)} of {len(data['cases'])} stored cases")
        return
    if a.command == "prune":
        if not a.chains:
            ap.error("prune needs --chains (the stored file oracle/rv32/sc_chains/BODY.json)")
        with tempfile.TemporaryDirectory() as work:
            # Grades the body now, with the stored file as it stands, then prunes on that result.
            prune(a.chains, fresh_case_edges(json.loads(a.chains.read_text())["body"], work))
        return
    if a.command == "search" and not (a.targets and a.out):
        ap.error("search needs --targets and --out")
    if a.command in ("cmpcases", "recvcases", "hookcases") and not a.out:
        ap.error("cmpcases needs --out")
    if a.command in ("verify", "convert") and not a.chains:
        ap.error(f"{a.command} needs --chains")
    sites = {}
    if a.targets:
        spec = json.loads(Path(a.targets).read_text())
        sites = {t: {int(s, 16): {int(o, 16) for o in outs} for s, outs in d.items()} for t, d in spec.items()}
    with tempfile.TemporaryDirectory() as work:
        targets = sorted(sites) or (["sc_recv_callback_broadcast"] if a.command == "hookcases" else ["sc_recv_completed"] if a.command in ("cmpcases", "recvcases") else ["sc_wifi_scan_done"])
        if a.command in ("verify", "convert"):
            data = json.loads(a.chains.read_text())
            records = expand_records(data)
            targets = sorted({r.get("capture_target", r["target"]) for r in records}) or ["sc_wifi_scan_done"]
        pipe = Pipeline(Path(work), targets)
        stubbed = {e: img.stubbed_sc for e, img in pipe.images.items() if img.stubbed_sc}
        if stubbed:
            raise SystemExit(f"archive bodies stubbed in a pipeline image: {stubbed}")
        if a.command == "selftest":
            selftest(pipe, a.seed)
            return
        if a.command == "hookcases":
            records = hook_records(pipe, a.iters, a.seed, a.max_len)
            a.out.write_text(json.dumps({"kept": records}, indent=1))
            print(f"hookcases: {len(records)} records", sorted({r['budget']['hook'] for r in records}),
                  sum(1 for r in records if "fault_at" in r), "fault-outcome")
            return
        if a.command in ("cmpcases", "recvcases"):
            records = cmp_bssid_records(pipe, a.iters, a.seed, a.max_len, recv=a.command == "recvcases")
            a.out.write_text(json.dumps({"kept": records}, indent=1))
            print(f"cmpcases: {len(records)} records from {len({r['arena_sha256'] for r in records})} captures")
            return
        if a.command == "convert":
            convert(pipe, records, a.cases_dir)
            return
        if a.command == "verify":
            bad = []
            for i, r in enumerate(records):
                try:
                    snap, regs = pipe.verify(r)
                    if "arity" in r:   # a stored case: no pointer into the fixture allocator window
                        hits = window_pointers(snap, regs[:r["arity"]])
                        if hits:
                            raise ChainError(f"pointer into the fixture allocator window: {hits[:4]}")
                except (ChainError, ValueError, uc.UcError) as exc:
                    bad.append((i, r["target"], str(exc)[:120]))
            print(f"verify: {len(records) - len(bad)}/{len(records)} captures replay")
            if bad:
                raise SystemExit(f"verify: failing captures: {bad[:10]}")
            return
        before = {t: sum(len(o) for o in d.values()) for t, d in sites.items()}

        def write(kept, covered, done):
            after = {t: sum(len(o) for o in d.values()) for t, d in covered.items()}
            a.out.write_text(json.dumps({"kept": kept, "gained": {t: after[t] - before[t] for t in after},
                                         "faults": FAULTS, "iterations_done": done}, indent=1))
        kept, covered = search(pipe, sorted(sites), sites, a.iters, a.seed, a.max_len, checkpoint=write)
        write(kept, covered, a.iters)
    after = {t: sum(len(o) for o in d.values()) for t, d in covered.items()}
    print("step errors", sorted(ERRORS.items(), key=lambda x: -x[1])[:8])
    print("steps reached", dict(sorted(LENGTHS.items())))
    print("kept", len(kept), "gained outcomes", {t: after[t] - before[t] for t in after if after[t] != before[t]})


if __name__ == "__main__":
    main()
