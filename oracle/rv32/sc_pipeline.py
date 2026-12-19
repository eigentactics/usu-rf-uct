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
_WIFI_ERR = (0, 0xffffffff, 0x102, 0x103, 0x3001, 0x3002)
EXTERNAL_RESULTS = {
    "esp_wifi_scan_stop": _WIFI_ERR,
    "esp_wifi_clear_ap_list": _WIFI_ERR,
    "esp_wifi_disconnect": _WIFI_ERR,
    "esp_wifi_set_promiscuous": _WIFI_ERR,
    "esp_wifi_set_promiscuous_filter": _WIFI_ERR,
    "esp_wifi_set_promiscuous_rx_cb": _WIFI_ERR,
    "esp_wifi_promiscuous_scan_start": _WIFI_ERR,
    "esp_wifi_set_channel": _WIFI_ERR,
    "esp_wifi_ipc_internal": _WIFI_ERR,
}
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
# The wave49 fixture allocator window (0x100..0x580; its allocator is replaced here) and
# bufs[3..5] (0x2c80..0x3100; the pipeline uses bufs[0..2]) join them.
HEAP_REGIONS = ((0x0100, 0x0580), (0x0e00, 0x1600), (0x1a00, 0x2000), (0x2c80, HEAP_HI))
_HEAP = {}  # id(machine) -> cursor offset for the running step
_IPC = {}   # id(machine) -> [(fn address, arg)] posted by the running step (esp_wifi_ipc_internal)
_NAMES = {}  # id(machine) -> {address: function name} of the running image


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
        if id(machine) in _HEAP and callback in ALLOC_SLOTS:
            a0, a1 = cpu.reg_read(rvc.UC_RISCV_REG_A0), cpu.reg_read(rvc.UC_RISCV_REG_A1)
            size = a0 * a1 if callback == "osi_slot_368" else a0
            if int.from_bytes(cpu.mem_read(W.RET_MAP[callback], 4), "little") == 0:
                cpu.reg_write(rvc.UC_RISCV_REG_A0, 0)   # allocation failure (in domain)
                return
            off = _HEAP[id(machine)].alloc(size)
            cpu.mem_write(arena + off, bytes(_HEAP[id(machine)].blocks[off]))
            cpu.reg_write(rvc.UC_RISCV_REG_A0, arena + off)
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

    def _entry_hook(self, t):
        def hook(cpu, address, size, _):
            regs = [cpu.reg_read(rv.UC_RISCV_REG_A0 + i) for i in range(8)]
            self.captures.append((t, bytes(cpu.mem_read(ARENA, ARENA_BYTES)), regs,
                                  None, len(self.edges)))
        return hook

    def _trace_hook(self, t, lo):
        def hook(cpu, address, size, _):
            prev = self._prev
            if prev is not None and prev[0] == t:
                self.edges.append((t, prev[1] - lo, address - lo))
            self._prev = (t, address)
        return hook

    def run(self, args, memory, heap, gap_us=0):
        """Run one step; returns ((ret, arena, calls), heap cursor, [posted IPC entry names + args])."""
        self.captures, self.edges, self._prev = [], [], None
        _HEAP[id(self.m)] = heap.copy()
        _HEAP[id(self.m)].now += gap_us
        _IPC[id(self.m)] = []
        _NAMES[id(self.m)] = self.addr_name
        try:
            result = self.m.run(tuple(args), memory, 0)
            posted = [(self.addr_name.get(fn, hex(fn)), arg) for fn, arg in _IPC[id(self.m)]]
            return result, _HEAP[id(self.m)], posted
        finally:
            _HEAP.pop(id(self.m), None)
            _IPC.pop(id(self.m), None)
            _NAMES.pop(id(self.m), None)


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
    for b in range(0x2800, 0x2800 + 6 * 0x180):
        mem[b] = 0
    return bytes(mem)


def relay_ssid(rng, ctx):
    return ctx.setdefault("ssid", bytes(rng.choice(b"abcdefghijklmnop0123456789") for _ in range(rng.randint(1, 12))))


def sender_lengths(rng, ctx=None):
    """Payload lengths of one protocol schedule from our own sender (bench/app-ab/sc_sender.py,
    snowball 06): ESP-Touch v1, v2 or AirKiss, random SSID and password. Search guidance only."""
    spec_ = importlib.util.spec_from_file_location("sc_sender", HERE.parents[1] / "bench/app-ab/sc_sender.py")
    S = importlib.util.module_from_spec(spec_)
    spec_.loader.exec_module(S)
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
    elif kind == "v2":
        sched = S.v2_schedule(ssid, pwd, bssid)
    else:
        sched = S.airkiss_schedule(ssid, pwd, rng.getrandbits(8))
    out = []
    for part in sched:
        lens = part[0] if isinstance(part, tuple) else part
        out.extend(int(x) for x in lens if isinstance(x, int))
    return out   # one full pass; the phone repeats it unchanged (choose_step)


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
    if entry == "esp_smartconfig_set_type_local":
        args = (rng.choice((0, 1, 2, 3)),)  # SC_TYPE_ESPTOUCH, _AIRKISS, _ESPTOUCH_AIRKISS, _ESPTOUCH_V2
        ctx["sc_type"] = args[0]
        ctx.pop("seq", None)   # the phone switches protocol with the device's type
        ctx.pop("pass", None)
    elif entry == "esp_smartconfig_start_local":
        cfg = bytes([rng.choice((0, 1)), rng.choice((0, 1))]) + bytes(2) + (ARENA + CONFIG + 8).to_bytes(4, "little")
        writes.append((CONFIG, cfg + bytes(rng.getrandbits(8) for _ in range(16))))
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
        length = seq.pop(0)
        # The FromDS relay frame snowball 06's sender injects (bench/app-ab/sc_sender.py
        # InjectTransport): QoS data, protected, addr1 broadcast, addr2 the AP, addr3 the phone,
        # carrying a CCMP UDP broadcast of `length` payload bytes. sig_len = header + body + FCS.
        hdr = (bytes([0x88, 0x42, 0, 0]) + b"\xff" * 6 + ctx.setdefault("bssid", bytes([0x02, 0xc3, 0x5c, 0, 0, rng.randint(1, 250)]))
               + ctx.setdefault("phone", bytes([0x02, 0xc3, 0x5c, 0, 1, rng.randint(1, 250)]))
               + ((ctx.setdefault("sn", rng.randrange(4096)) << 4) & 0xffff).to_bytes(2, "little") + bytes(2))
        ctx["sn"] = (ctx["sn"] + 1) & 0xfff
        # CCMP header: PN0 PN1, reserved 0, key id octet with ExtIV (0x20), PN2..PN5.
        pn = ctx.setdefault("pn", rng.randrange(1 << 20)) + 1
        ctx["pn"] = pn
        hdr += bytes([pn & 0xff, (pn >> 8) & 0xff, 0, 0x20 | (rng.choice((0, 1, 2)) << 6),
                      (pn >> 16) & 0xff, (pn >> 24) & 0xff, 0, 0])
        frame[48:48 + len(hdr)] = hdr
        # rx_ctrl primary channel (half-word +10, low 4 bits): the chain's channel.
        ch = ctx.setdefault("channel", rng.randint(1, 13))
        hw = int.from_bytes(frame[10:12], "little")
        frame[10:12] = ((hw & ~0xf) | ch).to_bytes(2, "little")
        sig_len = len(hdr) - 8 + length + 52 + 4   # 802.11 header + (CCMP 8 + LLC/IP/UDP 36 + MIC 8) + payload + FCS
        word = int.from_bytes(frame[44:48], "little")
        frame[44:48] = ((word & ~0xfff) | (sig_len & 0xfff)).to_bytes(4, "little")
        writes.append((FRAME, bytes(frame)))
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
            ctx["ap_meta"] = [(relay_ssid(rng, ctx) if i == 0 else bytes(rng.choice(b"abcdefgh0123") for _ in range(rng.randint(1, 32))),
                               3 if i == 0 else rng.choice((0, 2, 3, 4, 5)),
                               4 if i == 0 else rng.choice((0, 1, 2, 3, 4))) for i in range(len(aps))]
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
           "writes": [[hex(o), d.hex()] for o, d in writes], "results": {k: hex(v) for k, v in results.items()}}
    if len(step) > 4:
        out["via"] = step[4]   # "ipc": posted by the previous step through esp_wifi_ipc_internal
    return out


def step_from_json(j):
    step = (j["entry"], tuple(int(a, 16) for a in j["args"]),
            [(int(o, 16), bytes.fromhex(d)) for o, d in j["writes"]], {k: int(v, 16) for k, v in j["results"].items()})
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

    def replay_strict(self, chain):
        """Replay `chain` from the root checking every step is a legal event and every image is
        unstubbed; returns (state, heap env, captures, edges) of the last step. Fail closed."""
        state, bump, queue = self.root, Heap(), []
        caps, edges = [], []
        for i, step in enumerate(chain):
            img = self.images.get(step[0])
            if img is None:
                raise ChainError(f"step {i}: {step[0]} has no pipeline image")
            if img.stubbed_sc:
                raise ChainError(f"step {i}: {step[0]} image stubs archive bodies {img.stubbed_sc}")
            check_event(bump.env, queue, step)
            consume_event(bump.env, step)
            (ret, arena, _), bump, posted = img.run(step[1], apply_step(state, step), bump, step[3].get("gap_us", 0))
            note_lifecycle(bump.env, step, ret)
            queue.extend(posted)
            state, caps, edges = bytes(arena), list(img.captures), list(img.edges)
        return state, bump.env, caps, edges

    def verify(self, record):
        """Fail-closed check of one stored capture: strict replay, then the `occurrence`-th entry
        of `target` in the last step must match the stored arena hash and argument registers."""
        chain = [step_from_json(j) for j in record["chain"]]
        _, _, caps, _ = self.replay_strict(chain)
        hits = [c for c in caps if c[0] == record["target"]]
        if record["occurrence"] >= len(hits):
            raise ChainError(f"{record['target']}: occurrence {record['occurrence']} not reached")
        _, snap, regs, _, _ = hits[record["occurrence"]]
        if hashlib.sha256(snap).hexdigest() != record["arena_sha256"]:
            raise ChainError(f"{record['target']}: arena differs at the capture")
        if [hex(r) for r in regs] != record["regs"]:
            raise ChainError(f"{record['target']}: argument registers differ at the capture")
        return snap, regs

    def replay(self, chain, upto=None):
        """Run chain steps from the root; returns (state, bump, captures of the last step, edges)."""
        state, bump = self.root, Heap()
        caps, edges = [], []
        for i, step in enumerate(chain[:upto]):
            img = self.images[step[0]]
            mem = apply_step(state, step)
            consume_event(bump.env, step)
            (ret, arena, _), bump, posted = img.run(step[1], mem, bump, step[3].get("gap_us", 0))
            note_lifecycle(bump.env, step, ret)
            state, caps, edges = bytes(arena), list(img.captures), list(img.edges)
        return state, bump, caps, edges


class ChainError(Exception):
    """A stored chain that does not replay as a sequence of real transitions (fail closed)."""


PUBLIC_ENTRIES = {"esp_smartconfig_start_local", "esp_smartconfig_stop_local", "esp_smartconfig_set_type_local",
                  "esp_esptouch_set_timeout_local", "esp_smartconfig_fast_mode_local"}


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


def search(pipe, targets, sites, iters, seed, max_len=24):
    """Random chains: each new chain starts at the root, sets a type and starts SmartConfig, then
    applies random steps (frames weighted heaviest). Keeps a capture of target T when T produced
    an outcome at one of `sites[T]` (offset -> set of outcomes already covered) that is new."""
    rng = random.Random(seed)
    templates = frame_templates()
    kept, covered = [], {t: {s: set(o) for s, o in sites.get(t, {}).items()} for t in targets}
    for it in range(iters):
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
                (ret, arena, _), bump, posted = img.run(step[1], apply_step(state, step), bump, step[3].get("gap_us", 0))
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
                for t, snap, regs, b0, edge_i in img.captures:
                    occ[t] = occ.get(t, -1) + 1
                    if t in new_by_t:
                        kept.append({"target": t, "chain": [step_json(s) for s in chain[:k + 1]], "step": k,
                                     "occurrence": occ[t], "regs": [hex(r) for r in regs],
                                     "arena_sha256": hashlib.sha256(snap).hexdigest(),
                                     "new": sorted((hex(a), hex(b)) for a, b in new_by_t[t]),
                                     # Budget: iteration `iteration` of a search of `iters` chains
                                     # (random.Random(seed), chains of at most max_len steps).
                                     "budget": {"seed": seed, "iteration": it, "iters": iters,
                                                "max_len": max_len, "step": k}})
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
    if env["promisc"] and env["rx_cb"] == "sc_PackCallback" and env["channel"] == ctx.get("channel"):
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


def capture_record(pipe, chain, target, occurrence=0):
    """The stored form of a capture: the `occurrence`-th entry of `target` in the last step of
    `chain` (strict replay)."""
    _, _, caps, _ = pipe.replay_strict(chain)
    hits = [c for c in caps if c[0] == target]
    _, snap, regs, _, _ = hits[occurrence]
    return {"target": target, "chain": [step_json(s) for s in chain], "step": len(chain) - 1,
            "occurrence": occurrence, "regs": [hex(r) for r in regs],
            "arena_sha256": hashlib.sha256(snap).hexdigest()}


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
    pipe.verify(record)                                   # restored: verifies again
    if failures:
        raise SystemExit(f"selftest: accepted what it must reject: {failures}")
    print("selftest: ok")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("search", "selftest", "verify"))
    ap.add_argument("--targets", help="search: JSON {body: {site_hex: [outcome_hex, ...]}}: one-way sites and the outcomes already covered")
    ap.add_argument("--iters", type=int, default=50)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--max-len", type=int, default=24)
    ap.add_argument("--out", type=Path, help="search: where to write the kept captures")
    ap.add_argument("--chains", type=Path, help="verify: a search output or list of stored captures")
    a = ap.parse_args(argv)
    if a.command == "search" and not (a.targets and a.out):
        ap.error("search needs --targets and --out")
    if a.command == "verify" and not a.chains:
        ap.error("verify needs --chains")
    sites = {}
    if a.targets:
        spec = json.loads(Path(a.targets).read_text())
        sites = {t: {int(s, 16): {int(o, 16) for o in outs} for s, outs in d.items()} for t, d in spec.items()}
    with tempfile.TemporaryDirectory() as work:
        targets = sorted(sites) or ["sc_wifi_scan_done"]
        if a.command == "verify":
            data = json.loads(a.chains.read_text())
            records = data["kept"] if isinstance(data, dict) else data
            targets = sorted({r["target"] for r in records})
        pipe = Pipeline(Path(work), targets)
        stubbed = {e: img.stubbed_sc for e, img in pipe.images.items() if img.stubbed_sc}
        if stubbed:
            raise SystemExit(f"archive bodies stubbed in a pipeline image: {stubbed}")
        if a.command == "selftest":
            selftest(pipe, a.seed)
            return
        if a.command == "verify":
            bad = []
            for i, r in enumerate(records):
                try:
                    pipe.verify(r)
                except (ChainError, ValueError, uc.UcError) as exc:
                    bad.append((i, r["target"], str(exc)[:120]))
            print(f"verify: {len(records) - len(bad)}/{len(records)} captures replay")
            if bad:
                raise SystemExit(f"verify: failing captures: {bad[:10]}")
            return
        kept, covered = search(pipe, sorted(sites), sites, a.iters, a.seed, a.max_len)
    before = {t: sum(len(o) for o in d.values()) for t, d in sites.items()}
    after = {t: sum(len(o) for o in d.values()) for t, d in covered.items()}
    a.out.write_text(json.dumps({"kept": kept, "gained": {t: after[t] - before[t] for t in after},
                                 "faults": FAULTS}, indent=1))
    print("step errors", sorted(ERRORS.items(), key=lambda x: -x[1])[:8])
    print("steps reached", dict(sorted(LENGTHS.items())))
    print("kept", len(kept), "gained outcomes", {t: after[t] - before[t] for t in after if after[t] != before[t]})


if __name__ == "__main__":
    main()
