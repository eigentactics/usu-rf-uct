#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""libmesh chain harness, phase P1: image, OS model and scheduler (C3 snowball 08; coordinator
approval 2026-12-19). Later phases add steps from net80211 (frames, Wi-Fi events, timers), capture,
replay and stored cases, as sc_pipeline.py does for libsmartconfig.

Image. All of libmesh.a, linked real (one `ld -r --whole-archive`), plus:
  - one hooked `ret` for every function libmesh calls outside the archive. A call returns the
    result of that function's model (MODELS), or 0 when it has none. A model's citation says where
    its behaviour comes from. A chain records every model it used (Chain.models), so chains
    resting on a model found wrong later can be dropped;
  - the C library routines libmesh calls (memset, memcpy, memcmp, strnlen...), as plain C;
  - the outside data objects libmesh names, each with its defining member's initial bytes
    (zero for .bss) when that member is in the pinned Wi-Fi archives, else zero (listed);
  - g_osi_funcs_p pointing at a table of hooked OSI slots, in the order of wifi_os_adapter.h as
    preprocessed for the C3 (osi_slot_names).

OS model (FreeRTOS semantics, single core). Queues (FIFO, fixed item size, length bound),
binary/counting semaphores, mutexes, event groups, a first-fit-free bump heap (allocation failure
is a step choice), timers (armed timers are recorded; firing is a later-phase step), tasks.

Scheduler. Each task has its own stack and saved CPU context. The running task is the
highest-priority ready task; among equal priorities, the one that became ready first (FIFO). A task
blocks only inside an OSI call: queue receive on an empty queue, queue send to a full queue,
semaphore or mutex take when unavailable, or event-group wait, with a non-zero timeout. Waking a task
of higher priority than the running one preempts it at that OSI call, as xQueueSend does. A
blocked task resumes when its object becomes available: the item is copied, a0 is set to pdTRUE and
the call returns. Finite timeouts expire only when a step advances time (later phases). Time
slicing among equal priorities is not modelled.

    uv run --script oracle/rv32/mesh_chain.py smoke
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
PORT_MAX_DELAY = 0xFFFFFFFF
PD_TRUE, PD_FALSE = 1, 0
SENTINEL = 0xF00000         # return address of a step's call: reaching it ends the call
STACKS = 0xE00000           # task stacks grow down from here, STACK_SIZE each
STACK_SIZE = 0x10000
HEAP_BASE, HEAP_END = 0x800000, 0xC00000
LIBC = ("memset", "memcpy", "memmove", "memcmp", "strlen", "strnlen", "strcmp", "strncmp", "strcpy",
        "strncpy", "strchr")
LIBC_C = r"""
typedef unsigned int size_t;
void *memset(void *d, int c, size_t n) { unsigned char *p = d; while (n--) *p++ = (unsigned char)c; return d; }
void *memcpy(void *d, const void *s, size_t n) { unsigned char *p = d; const unsigned char *q = s; while (n--) *p++ = *q++; return d; }
void *memmove(void *d, const void *s, size_t n) { unsigned char *p = d; const unsigned char *q = s;
  if (p < q) while (n--) *p++ = *q++; else { p += n; q += n; while (n--) *--p = *--q; } return d; }
int memcmp(const void *a, const void *b, size_t n) { const unsigned char *p = a, *q = b;
  for (; n; n--, p++, q++) if (*p != *q) return *p - *q; return 0; }
size_t strlen(const char *s) { size_t n = 0; while (s[n]) n++; return n; }
size_t strnlen(const char *s, size_t m) { size_t n = 0; while (n < m && s[n]) n++; return n; }
int strcmp(const char *a, const char *b) { while (*a && *a == *b) a++, b++; return (unsigned char)*a - (unsigned char)*b; }
int strncmp(const char *a, const char *b, size_t n) { for (; n; n--, a++, b++) if (*a != *b || !*a) return (unsigned char)*a - (unsigned char)*b; return 0; }
char *strcpy(char *d, const char *s) { char *r = d; while ((*d++ = *s++)) ; return r; }
char *strncpy(char *d, const char *s, size_t n) { char *r = d; while (n && *s) { *d++ = *s++; n--; } while (n--) *d++ = 0; return r; }
char *strchr(const char *s, int c) { for (; *s; s++) if (*s == (char)c) return (char *)s; return c ? 0 : (char *)s; }
"""

# libnet80211 members linked real into the image (graded nowhere: no libnet80211 ledger effect).
# ieee80211_mesh_quick.o defines the mesh globals libmesh reads (g_mesh_is_started, esp_mesh_appie,
# esp_mesh_ps_duty, ...) and writes them in ieee80211_mesh_quick_init/deinit, which libmesh reaches
# through esp_wifi_vnd_mesh_init/deinit (VND_MESH below).
REAL_NET80211 = ("ieee80211_mesh_quick.o",)

# esp_wifi_vnd_mesh_init(a0, a1, a2) / _deinit(a0) (libnet80211 ieee80211_api.o) post an ioctl whose
# handler (ieee80211_ioctl.o wifi_mesh_ie_init_progress / _deinit_progress) calls
# ieee80211_mesh_quick_init(a0, a1, a2 != 0), then esf_buf_setup_for_mesh, or
# ieee80211_mesh_quick_deinit(a0). The ioctl runs its handler on the Wi-Fi task while the caller waits
# (reviews 28/33/36/38: esp_wifi_ipc_internal / ieee80211_ioctl are synchronous), so the model runs
# the real handler target to completion on the caller's stack before the caller resumes. Only the
# path libmesh takes is modelled: Wi-Fi initialised and started, non-NULL arguments. Anything else
# ends the chain as unmodelled.
VND_MESH = {
    "esp_wifi_vnd_mesh_init": ("ieee80211_mesh_quick_init", lambda a: (a[0], a[1], 1 if a[2] & 0xFF else 0), 2),
    "esp_wifi_vnd_mesh_deinit": ("ieee80211_mesh_quick_deinit", lambda a: (a[0],), 1),
}
VND_MESH_CITATION = ("libnet80211 esp_wifi_vnd_mesh_init/_deinit -> ieee80211_ioctl -> wifi_mesh_ie_init/deinit_progress "
                     "-> ieee80211_mesh_quick_init/deinit; synchronous per reviews 28/33/36/38")
TRAMPOLINE = 0xF00010         # return address of a modelled nested call into real code
# Mapped memory (review 42 G1): page 0 (0..0xFFFF) stays unmapped, so a NULL dereference faults
MEMORY_MAPS = ((0x10000, 0x1000000 - 0x10000),)
# g_ic's interface pointers, non-NULL after esp_wifi_init and dereferenced by the linked
# ieee80211_mesh_quick.o (review 42 G1); no model yet, so each points into its own guard window
VIF_POINTERS = (("g_ic", 16, "STA vif"), ("g_ic", 20, "AP vif"))
WIFI_TASK_PRIO = 23           # libpp pp_create_task: configMAX_PRIORITIES (25) - 2
MAX_SWITCHES = 200_000     # scheduler steps in one run(): far above any modelled schedule (a full queue is 32 events)
GUARD_BASE, GUARD_SPAN = 0x30000000, 0x10000   # unmapped: one guard window per unmodelled pointer

# ---- models of outside functions: (citation, fn(harness, args) -> result) -------------------------
# A function with no model returns 0. Every model used by a chain is recorded with it.
MODELS = {
    "chm_check_channel_is_valid": (
        "libnet80211 wl_chm.o chm_check_channel_is_valid +0x0..0x20 (review 48 C1): it does not look at the country; "
        "with bit 0 of g_wifi_nvs+1480 set (the band mode; default 2.4 GHz only, ieee80211_nvs item 62) it accepts "
        "1..14. A non-zero result means the channel is valid. Country and policy changes (esp_wifi_set_country) are "
        "not modelled: that call ends the chain",
        lambda h, a: 1 if 1 <= a[0] <= 14 else 0),
}
DATA_MODELS = {  # outside data whose initial value is a modelling choice
    "event bases": ("ESP-IDF esp_event_base.h ESP_EVENT_DEFINE_BASE: each base is a distinct non-NULL pointer to its "
                    "name string (WIFI_EVENT in esp_wifi/src/wifi_init.c, WIFI_MESH_EVENT in libnet80211); NULL would "
                    "be ESP_EVENT_ANY_BASE", None),
    "g_wifi_global_lock": ("esp32c3.rom.ld binds it to ROM data; libnet80211 locks it around its API; "
                           "after esp_wifi_init it holds a valid (recursive) mutex", None),
    "g_log_level": ("ESP-IDF wifi_init.c esp_wifi_set_log_level (called by esp_wifi_init) passes the level for "
                    "CONFIG_LOG_MAXIMUM_LEVEL, which defaults to LOG_DEFAULT_LEVEL = INFO (log/Kconfig.level); "
                    "libnet80211 esp_wifi_internal_set_log_level stores it unchanged: WIFI_LOG_INFO = 3 "
                    "(esp_private/wifi.h). Not an application step: that setter is esp_private (coordinator "
                    "2026-12-19)", 3),
}
OSI_MODELS = {  # OSI slots whose behaviour is a modelling choice beyond FreeRTOS semantics
    "_nvs_open": ("ESP-IDF nvs.h nvs_open: ESP_OK and a fresh handle written to *out_handle (first boot)", None),
    "_nvs_get": ("ESP-IDF nvs.h nvs_get_*: ESP_ERR_NVS_NOT_FOUND (0x1102) when nothing is stored (first boot)", None),
}


def osi_slot_names(idf):
    """wifi_osi_funcs_t member names in order, preprocessed for the C3."""
    header = Path(idf, "components/esp_wifi/include/esp_private/wifi_os_adapter.h").read_text()
    m = re.search(r"typedef struct wifi_osi_funcs_t\s*\{(.*?)\}\s*wifi_osi_funcs_t;", header, re.S)
    with tempfile.NamedTemporaryFile("w", suffix=".h", delete=False) as f:
        f.write(m.group(1))
    try:
        body = subprocess.run(["riscv32-esp-elf-cpp", "-P", "-DCONFIG_IDF_TARGET_ESP32C3=1", f.name],
                              capture_output=True, text=True, check=True).stdout
    finally:
        os.unlink(f.name)
    names = []
    for decl in " ".join(body.split("\n")).split(";"):
        decl = decl.strip()
        if decl:
            mm = re.search(r"\(\s*\*\s*(_\w+)\s*\)", decl) or re.search(r"(_\w+)\s*$", decl)
            names.append(mm.group(1))
    return names


class Image:
    """The linked harness image (see the module docstring)."""

    def __init__(self, work, idf=None):
        from elftools.elf.elffile import ELFFile
        idf = idf or os.environ.get("IDF_PATH") or sys.exit("IDF_PATH is not set (source export.sh)")
        self.work = Path(work)
        lib = Path(idf, "components/esp_wifi/lib/esp32c3")
        run = lambda *c: subprocess.run(c, cwd=self.work, capture_output=True, text=True, check=True)
        # libmesh.a, plus the libnet80211 members linked real (REAL_NET80211; coordinator 2026-12-19)
        run("riscv32-esp-elf-ar", "x", str(lib / "libnet80211.a"), *REAL_NET80211)
        run("riscv32-esp-elf-ld", "-r", "-o", "mesh_all.o", *REAL_NET80211, "--whole-archive", str(lib / "libmesh.a"))
        undef = run("riscv32-esp-elf-nm", "-u", "mesh_all.o").stdout.split()
        undef = [u for u in undef if u != "U"]
        rel = run("riscv32-esp-elf-objdump", "-r", "mesh_all.o").stdout
        called = {m[1] for m in re.finditer(r"R_RISCV_(?:CALL|CALL_PLT|JAL)\s+([^\s+]+)", rel)}
        self.slots = osi_slot_names(idf)
        self.data_init, outside_funcs, self.data_relocated = self._outside_data(lib)
        # a function: called, or defined as one in the pinned Wi-Fi archives (an address libmesh
        # stores in a callback table, such as is_esp_mesh_assoc, is still a function)
        self.functions = sorted(u for u in undef if (u in called or u in outside_funcs) and u not in LIBC)
        self.data = sorted(u for u in undef if u not in self.functions and u not in LIBC)
        asm = [".option norvc", ".section .text.zstubs", ".align 2"]
        for f in self.functions:
            asm += [f".globl {f}", f"{f}:", "ret"]
        asm += [".section .text.zosi", ".align 2"] + [x for i in range(len(self.slots)) for x in (f"osi_slot_{i}:", "ret")]
        asm += [".section .data.zosi", ".align 2", "g_osi_table:"] + [f".word osi_slot_{i}" for i in range(len(self.slots))]
        asm += [".section .data.zext", ".align 4"]
        for d in self.data:
            if d == "g_osi_funcs_p":
                asm += [".globl g_osi_funcs_p", "g_osi_funcs_p:", ".word g_osi_table"]
                continue
            init = self.data_init.get(d, b"")
            size = max(len(init), 64)
            asm += [".align 4", f".globl {d}", f"{d}:"]
            asm += [f".byte {', '.join(str(b) for b in init)}"] if init else []
            asm += [f".space {size - len(init)}"]
        (self.work / "stubs.S").write_text("\n".join(asm) + "\n")
        (self.work / "libc.c").write_text(LIBC_C)
        (self.work / "image.ld").write_text(
            "SECTIONS {\n  . = 0x10000;\n  .text : { *(.text .text.* .iram1 .iram1.* .iram* .wifi* .coexiram*) }\n"
            "  .rodata : { *(.rodata .rodata.* .rodata_wlog_* .srodata*) }\n  . = 0x200000;\n"
            "  .data : { *(.data .data.* .sdata* .dram*) }\n  .bss : { *(.bss .bss.* .sbss* COMMON) }\n}\n")
        gcc = ["riscv32-esp-elf-gcc", "-march=rv32imc", "-mabi=ilp32"]
        run(*gcc, "-c", "stubs.S", "-o", "stubs.o")
        run(*gcc, "-O1", "-fno-builtin", "-c", "libc.c", "-o", "libc.o")
        libgcc = run(*gcc, "-print-libgcc-file-name").stdout.strip()
        run("riscv32-esp-elf-ld", "-T", "image.ld", "-e", "esp_mesh_init", "-o", "image.elf",
            "mesh_all.o", "stubs.o", "libc.o", libgcc)
        with open(self.work / "image.elf", "rb") as f:
            elf = ELFFile(f)
            self.symbols = {s.name: s["st_value"] for s in elf.get_section_by_name(".symtab").iter_symbols() if s.name}
            self.funcs = sorted((s["st_value"], s.name) for s in elf.get_section_by_name(".symtab").iter_symbols()
                                if s["st_info"]["type"] == "STT_FUNC")
            self.segments = [(seg["p_paddr"], seg.data()) for seg in elf.iter_segments()
                             if seg["p_type"] == "PT_LOAD" and seg["p_filesz"]]
        self.stub_at = {self.symbols[f]: f for f in self.functions}
        self.slot_at = {self.symbols[f"osi_slot_{i}"]: n for i, n in enumerate(self.slots)}

    @staticmethod
    def _outside_data(lib):
        """({symbol: initial bytes} of outside data objects, {function names}, {objects whose initial
        value carries a data relocation: raw bytes, not the linked pointer}) defined in the pinned
        Wi-Fi archives other than libmesh.a."""
        from elftools.elf.elffile import ELFFile
        from elftools.elf.relocation import RelocationSection
        init, funcs, relocated = {}, set(), set()
        with tempfile.TemporaryDirectory() as d:
            for a in sorted(lib.glob("*.a")):
                if a.name == "libmesh.a":
                    continue
                sub = Path(d, a.stem)
                sub.mkdir()
                subprocess.run(["riscv32-esp-elf-ar", "x", str(a)], cwd=sub, check=True)
                for obj in sorted(sub.glob("*.o")):
                    with open(obj, "rb") as f:
                        elf = ELFFile(f)
                        secs = list(elf.iter_sections())
                        st = elf.get_section_by_name(".symtab")
                        rel_at = {}
                        for rs in elf.iter_sections():
                            if isinstance(rs, RelocationSection) and not (secs[rs["sh_info"]]["sh_flags"] & 4):
                                rel_at.setdefault(rs["sh_info"], []).extend(r["r_offset"] for r in rs.iter_relocations())
                        for s in (st.iter_symbols() if st else ()):
                            if s["st_info"]["type"] == "STT_FUNC" and s["st_info"]["bind"] != "STB_LOCAL" \
                                    and isinstance(s["st_shndx"], int):
                                funcs.add(s.name)
                                continue
                            if s["st_info"]["type"] != "STT_OBJECT" or s["st_info"]["bind"] == "STB_LOCAL":
                                continue
                            ndx = s["st_shndx"]
                            if not isinstance(ndx, int) or not s["st_size"]:
                                continue
                            sec = secs[ndx]
                            if sec["sh_type"] == "SHT_NOBITS":
                                init[s.name] = bytes(s["st_size"])
                            else:
                                init[s.name] = sec.data()[s["st_value"]:s["st_value"] + s["st_size"]]
                                if any(s["st_value"] <= o < s["st_value"] + s["st_size"] for o in rel_at.get(ndx, ())):
                                    relocated.add(s.name)
        return init, funcs, relocated

    def where(self, pc):
        best = None
        for v, n in self.funcs:
            if v > pc:
                break
            best = (n, pc - v)
        return f"{best[0]}+{best[1]:#x}" if best and best[1] < 0x10000 else hex(pc)


class Task:
    def __init__(self, tid, name, entry, arg, prio, stack_top):
        self.tid, self.name, self.entry, self.arg, self.prio = tid, name, entry, arg, prio
        self.stack_top = stack_top
        self.context = None       # saved unicorn context while not running
        self.state = "ready"      # ready | blocked | running | done
        self.ready_since = 0      # FIFO order among equal priorities
        self.waiting = None       # (kind, object, buffer) while blocked
        self.started = False
        self.nested = []          # pending modelled nested calls (VND_MESH): (name, caller's return address)


class Scheduler:
    """Ready-task choice under FreeRTOS rules, independent of the emulator (unit-tested alone)."""

    def __init__(self):
        self.tasks, self.clock = [], 0

    def add(self, task):
        self.clock += 1
        task.ready_since = self.clock
        self.tasks.append(task)

    def make_ready(self, task):
        self.clock += 1
        task.state, task.waiting, task.ready_since = "ready", None, self.clock

    def pick(self):
        """The highest-priority ready task; FIFO among equal priorities. None if all are blocked."""
        ready = [t for t in self.tasks if t.state == "ready"]
        return min(ready, key=lambda t: (-t.prio, t.ready_since)) if ready else None

    def preempts(self, woken, running):
        return running is not None and woken.prio > running.prio


def dispatch_order(handlers, base, eid):
    """The handlers an event (BASE, EID) runs, in registration order (review 42 6.2): esp_event v6.1.1
    registration adds a new loop node (esp_event.c 878-907) or base node (289-292) whenever a later
    registration would otherwise run earlier, and esp_event_loop_run (695-757) walks them in list order.
    An ANY_BASE (NULL) handler, a base's ESP_EVENT_ANY_ID handler, and the id's own all run."""
    any_id = 0xFFFFFFFF
    return [h for h in handlers
            if h["base"] == 0 or (base and h["base"] == base and (h["id"] == any_id or h["id"] == eid))]


class Chain:
    """One harness run: image + OS model + scheduler + steps."""

    def __init__(self, image, wifi=None):
        """WIFI: the initial Wi-Fi state, a step choice among the legal public-API orders (coordinator
        2026-12-19): {"inited", "started", "mode"}; default the mesh examples' order (started in STA)."""
        from unicorn import Uc, UC_ARCH_RISCV, UC_MODE_RISCV32, UC_HOOK_CODE, UC_HOOK_MEM_INVALID
        wifi = dict(wifi or {"inited": True, "started": True, "mode": 1})
        if not self.legal_wifi_state(wifi):
            raise ValueError(f"not a legal initial Wi-Fi state: {wifi}")
        self.img = image
        self.mu = Uc(UC_ARCH_RISCV, UC_MODE_RISCV32)
        for base, size in MEMORY_MAPS:
            self.mu.mem_map(base, size)
        for at, data in image.segments:
            self.mu.mem_write(at, data)
        # the sentinel's code hook stops emulation; the instruction under it may still execute, so
        # it is a harmless `j .` rather than an illegal instruction
        self.mu.mem_write(SENTINEL, (0x0000006F).to_bytes(4, "little"))
        self.mu.mem_write(TRAMPOLINE, (0x0000006F).to_bytes(4, "little"))
        self.mu.hook_add(UC_HOOK_CODE, self._code)
        self.mu.hook_add(UC_HOOK_MEM_INVALID, self._bad)
        self.sched = Scheduler()
        self.heap, self.handles = HEAP_BASE, 0x100
        self.queues, self.sems, self.timers, self.groups = {}, {}, {}, {}
        self.models, self.calls, self.slot_calls = Counter(), Counter(), Counter()
        self.events, self.fault, self.running, self.switch = [], None, None, None
        self.alloc_fail = False
        self.app_returned, self.app_result = False, None
        self.scan = {"active": False, "aps": [], "sorted": None, "cursor": 0, "scannum": 0, "starts": 0,
                     "scan_id": 0, "config": read_scan_config(self, 0)}   # SCAN_MODEL
        self.wifi_state = wifi   # WIFI_STATE_MODEL; a step choice
        self.handlers = []
        self.evq = []          # the default event loop's queue (EVENT_LOOP_MODEL)
        # g_wifi_global_lock (C3 ROM data, esp32c3.rom.ld): the Wi-Fi global mutex libnet80211 locks
        # around its API. Its writer is not in the pinned archives (ROM or Wi-Fi init); after
        # esp_wifi_init it holds a valid mutex, which is this model (a pre-init variant leaves it 0).
        if "g_wifi_global_lock" in image.symbols and self.wifi_state["inited"]:
            h = self.new_handle()
            self.sems[h] = {"max": 1, "count": 1, "mutex": True, "owner": None, "recursive": True, "depth": 0}
            self.mu.mem_write(image.symbols["g_wifi_global_lock"], h.to_bytes(4, "little"))
            self.models["g_wifi_global_lock"] += 1
        # Event bases: ESP_EVENT_DEFINE_BASE(X) makes X a const char * pointing at the string "X" (esp_event_base.h).
        # NULL is ESP_EVENT_ANY_BASE, so an unresolved base must not stay 0 (DATA_MODELS "event bases").
        for base in ("WIFI_EVENT", "WIFI_MESH_EVENT", "IP_EVENT"):
            if base in image.symbols:
                p = self.alloc(len(base) + 1, internal=True)
                self.mu.mem_write(p, base.encode() + b"\0")
                self.mu.mem_write(image.symbols[base], p.to_bytes(4, "little"))
                self.models["event bases"] += 1
        # Outside data whose initializer is a relocated pointer and that has no model (coordinator
        # 2026-12-19, g_wifi_nvs): it points into its own unmapped guard window, so a chain that
        # dereferences it ends as "unmodelled: <name> dereferenced" instead of reading NULL.
        self.guards = {}
        modelled = {"WIFI_EVENT", "WIFI_MESH_EVENT", "IP_EVENT"}
        pointers = [(d, image.symbols[d]) for d in sorted(image.data_relocated)
                    if d in image.symbols and d not in modelled]
        pointers += [(f"{sym}+{off} ({what})", image.symbols[sym] + off) for sym, off, what in VIF_POINTERS
                     if sym in image.symbols]
        for k, (name, where) in enumerate(pointers):
            at = GUARD_BASE + GUARD_SPAN * k
            self.guards[name] = at
            self.mu.mem_write(where, at.to_bytes(4, "little"))
        # g_log_level: the value esp_wifi_init leaves (DATA_MODELS), before any mesh call
        if "g_log_level" in image.symbols:
            self.mu.mem_write(image.symbols["g_log_level"], DATA_MODELS["g_log_level"][1].to_bytes(4, "little"))
            self.models["g_log_level"] += 1
        app = Task(0, "app", None, 0, 1, STACKS)   # the application task that makes API calls
        app.started = True
        self.app = self.caller = app
        self.sched.add(app)
        app.state = "blocked"                       # idle callers are blocked
        # The Wi-Fi task, which runs net80211's receive path (frame steps): libpp pp_create_task
        # creates it at _task_get_max_priority() - 2, and ESP-IDF's adapter returns
        # configMAX_PRIORITIES (25) for that (esp32c3/esp_adapter.c, FreeRTOSConfig.h): 23.
        wifi = Task(1, "wifi", None, 0, WIFI_TASK_PRIO, STACKS - STACK_SIZE * 20)  # clear of the heap
        wifi.started = True
        self.wifi = wifi
        self.sched.add(wifi)
        wifi.state = "blocked"
        ev = Task(2, "event", None, 0, EVENT_TASK_PRIO, STACKS - STACK_SIZE * 21)
        ev.started = True
        ev.pending = []                 # handler calls left for the event being dispatched
        self.event_task = ev
        self.sched.add(ev)
        ev.state = "blocked"

    @staticmethod
    def legal_wifi_state(w):
        """A state reachable through public API: not inited; inited, not started (any mode); or started
        in STA, AP or APSTA."""
        return ((not w["inited"] and not w["started"] and w["mode"] == 0)
                or (w["inited"] and not w["started"] and w["mode"] in (0, 1, 2, 3))
                or (w["inited"] and w["started"] and w["mode"] in (1, 2, 3)))

    # ---- registers
    def reg(self, i):
        from unicorn.riscv_const import UC_RISCV_REG_A0
        return self.mu.reg_read(UC_RISCV_REG_A0 + i)

    def set_a0(self, v):
        from unicorn.riscv_const import UC_RISCV_REG_A0
        self.mu.reg_write(UC_RISCV_REG_A0, v & 0xFFFFFFFF)

    def pc(self):
        from unicorn.riscv_const import UC_RISCV_REG_PC
        return self.mu.reg_read(UC_RISCV_REG_PC)

    # ---- hooks
    def _bad(self, mu, access, address, size, value, _):
        name = next((n for n, at in self.guards.items() if at <= address < at + GUARD_SPAN), None)
        if name is not None:
            self.fault = f"unmodelled: {name} dereferenced (+{address - self.guards[name]:#x}) in {self.img.where(self.pc())}"
        else:
            self.fault = f"invalid access {access} at {address:#x} in {self.img.where(self.pc())}"
        return False

    def _code(self, mu, address, size, _):
        if address == SENTINEL:
            self._finish_running()
            return
        if address == TRAMPOLINE:
            return self._nested_return()
        name = self.img.stub_at.get(address)
        if name is not None and name in VND_MESH:
            return self._nested_call(name)
        if name is not None:
            self.calls[name] += 1
            model = MODELS.get(name)
            if model:
                self.models[name] += 1
                r = model[1](self, [self.reg(i) for i in range(8)])
                if r is not None:
                    self.set_a0(r)
                return
            self.set_a0(0)
            return
        slot = self.img.slot_at.get(address)
        if slot is not None:
            self.slot_calls[slot] += 1
            self._slot(slot)

    # ---- a modelled outside call that runs real code to completion (VND_MESH)
    def _nested_call(self, name):
        from unicorn.riscv_const import UC_RISCV_REG_RA, UC_RISCV_REG_PC, UC_RISCV_REG_A0
        self.calls[name] += 1
        self.models[name] += 1
        target, argmap, nargs = VND_MESH[name]
        a = [self.reg(i) for i in range(8)]
        # libnet80211's own checks before the ioctl (esp_wifi_vnd_mesh_init +0x10..0x2a, .L1530/1/3)
        if not self.wifi_state["inited"]:
            return self.set_a0(0x3001)
        if not self.wifi_state["started"]:
            return self.set_a0(0x3002)
        if name == "esp_wifi_vnd_mesh_init" and not all(a[:2]):
            return self.set_a0(258)
        if not all(a[:nargs]):
            self.fault = f"unmodelled: {name} with a NULL argument"
            self.mu.emu_stop()
            return
        self.running.nested.append((name, self._ra()))   # per task
        # review 41: running the handler on the caller is equivalent only while it neither blocks, wakes
        # another task, nor takes a mutex the caller holds (in retail it runs on ppTask, priority 23);
        # the mutexes the caller holds now are recorded for that check
        self.running.held_at_nest = {h for h, sm in self.sems.items() if sm.get("owner") is self.running}
        for i, v in enumerate(argmap(a)):
            self.mu.reg_write(UC_RISCV_REG_A0 + i, v)
        self.mu.reg_write(UC_RISCV_REG_RA, TRAMPOLINE)
        self.mu.reg_write(UC_RISCV_REG_PC, self.img.symbols[target])

    def _nested_return(self):
        from unicorn.riscv_const import UC_RISCV_REG_RA, UC_RISCV_REG_PC
        name, ra = self.running.nested.pop()
        self.events.append(("nested", name, self.reg(0)))
        # the handler's result is the call's result (init: on 0, retail then tail-calls
        # esf_buf_setup_for_mesh, which writes three libpp halfwords and returns 0; not modelled, as it
        # changes nothing libmesh reads)
        self.mu.reg_write(UC_RISCV_REG_RA, ra)
        self.mu.reg_write(UC_RISCV_REG_PC, ra)

    # ---- memory
    def alloc(self, n, internal=False):
        """Heap memory. With alloc_fail (a step choice) every allocation the code under test makes fails; the
        harness's own storage (INTERNAL: event-data copies, received frames, event bases) never does (review 48
        S5: retail copied event data at post time, and frames come from the driver's pool)."""
        if self.alloc_fail and not internal:
            return 0
        p = (self.heap + 15) & ~15
        if p + max(n, 1) > HEAP_END:
            return 0
        self.heap = p + max(n, 1)
        self.mu.mem_write(p, bytes(max(n, 1)))
        return p

    def new_handle(self):
        self.handles += 1
        return self.handles

    # ---- OSI slots
    def _slot(self, name):
        a = [self.reg(i) for i in range(8)]
        if name in ("_malloc", "_malloc_internal", "_wifi_malloc", "_zalloc", "_zalloc_internal", "_wifi_zalloc"):
            return self.set_a0(self.alloc(a[0]))
        if name in ("_calloc", "_calloc_internal", "_wifi_calloc"):
            return self.set_a0(self.alloc(a[0] * a[1]))
        if name in ("_realloc", "_realloc_internal", "_wifi_realloc"):
            p = self.alloc(a[1])
            if p and a[0]:
                self.mu.mem_write(p, bytes(self.mu.mem_read(a[0], a[1])))
            return self.set_a0(p)
        if name in ("_free",):
            return self.set_a0(0)
        if name in ("_semphr_create",):
            h = self.new_handle()
            self.sems[h] = {"max": a[0], "count": a[1], "mutex": False, "owner": None}
            return self.set_a0(h)
        if name in ("_mutex_create", "_recursive_mutex_create"):
            h = self.new_handle()
            self.sems[h] = {"max": 1, "count": 1, "mutex": True, "owner": None, "recursive": name.startswith("_rec"), "depth": 0}
            return self.set_a0(h)
        if name in ("_semphr_take", "_mutex_lock"):
            s = self.sems.get(a[0])
            if s is None:
                return self.set_a0(PD_FALSE)
            if self.running is not None and self.running.nested and a[0] in getattr(self.running, "held_at_nest", ()):
                self.fault = f"unmodelled: the nested {self.running.nested[-1][0]} handler took a mutex its caller holds"
                self.mu.emu_stop()
                return
            if s["mutex"] and s.get("recursive") and s["owner"] is self.running:
                s["depth"] += 1
                return self.set_a0(PD_TRUE)
            if s["count"]:
                s["count"] -= 1
                s["owner"], s["depth"] = self.running, 1
                return self.set_a0(PD_TRUE)
            timeout = PORT_MAX_DELAY if name == "_mutex_lock" else a[1]
            return self._block(("sem", a[0], None), timeout)
        if name in ("_semphr_give", "_mutex_unlock"):
            s = self.sems.get(a[0])
            if s is None:
                return self.set_a0(PD_FALSE)
            if s["mutex"] and s.get("recursive") and s["depth"] > 1:
                s["depth"] -= 1
                return self.set_a0(PD_TRUE)
            waiter = self._waiter("sem", a[0])
            if waiter:
                s["owner"], s["depth"] = waiter, 1
                return self._wake(waiter, PD_TRUE, PD_TRUE)
            if s["count"] >= max(s["max"], 1):
                return self.set_a0(PD_FALSE)
            s["count"] += 1
            s["owner"] = None
            return self.set_a0(PD_TRUE)
        if name == "_queue_create":
            h = self.new_handle()
            self.queues[h] = {"len": a[0], "size": a[1], "items": []}
            return self.set_a0(h)
        if name in ("_queue_send", "_queue_send_from_isr", "_queue_send_to_back", "_queue_send_to_front"):
            q = self.queues.get(a[0])
            if q is None:
                return self.set_a0(PD_FALSE)
            item = bytes(self.mu.mem_read(a[1], q["size"])) if q["size"] else b""
            waiter = self._waiter("recv", a[0])
            if waiter:
                self.mu.mem_write(waiter.waiting[2], item)
                return self._wake(waiter, PD_TRUE, PD_TRUE)
            if len(q["items"]) >= q["len"]:
                timeout = 0 if name.endswith("isr") else a[2]
                return self._block(("send", a[0], item), timeout)
            (q["items"].insert(0, item) if name.endswith("front") else q["items"].append(item))
            return self.set_a0(PD_TRUE)
        if name == "_queue_recv":
            q = self.queues.get(a[0])
            if q is None:
                return self.set_a0(PD_FALSE)
            if q["items"]:
                self.mu.mem_write(a[1], q["items"].pop(0))
                sender = self._waiter("send", a[0])
                if sender:
                    q["items"].append(sender.waiting[2])
                    return self._wake(sender, PD_TRUE, PD_TRUE)
                return self.set_a0(PD_TRUE)
            return self._block(("recv", a[0], a[1]), a[2])
        if name == "_queue_msg_waiting":
            q = self.queues.get(a[0])
            return self.set_a0(len(q["items"]) if q else 0)
        if name == "_queue_delete":
            self.queues.pop(a[0], None)
            return self.set_a0(0)
        if name in ("_task_create", "_task_create_pinned_to_core"):
            if self.running is not None and self.running.nested:
                self.fault = f"unmodelled: the nested {self.running.nested[-1][0]} handler created a task (VND_MESH)"
                self.mu.emu_stop()
                return
            tid = len(self.sched.tasks)
            name_s = self.cstr(a[1])
            t = Task(tid, name_s, a[0], a[3], a[4], STACKS - STACK_SIZE * tid)
            self.sched.add(t)
            if a[5]:
                self.mu.mem_write(a[5], (0x5000 + tid).to_bytes(4, "little"))
            self.events.append(("task_create", name_s, self.img.where(a[0]), a[4]))
            if self.sched.preempts(t, self.running):
                return self._yield_to(PD_TRUE)
            return self.set_a0(PD_TRUE)
        if name in ("_task_delete",):
            target = self.running if a[0] == 0 else next((t for t in self.sched.tasks if 0x5000 + t.tid == a[0]), None)
            if target is not None:
                target.state = "done"
                if target is self.running:
                    return self._stop_running()
            return self.set_a0(0)
        if name == "_event_group_create":
            h = self.new_handle()
            self.groups[h] = 0
            return self.set_a0(h)
        if name == "_event_group_set_bits":
            self.groups[a[0]] = self.groups.get(a[0], 0) | a[1]
            for t in [t for t in self.sched.tasks if t.state == "blocked" and t.waiting and t.waiting[0] == "bits" and t.waiting[1] == a[0]]:
                want, clear, all_ = t.waiting[2]
                bits = self.groups[a[0]]
                if (bits & want) == want if all_ else bits & want:
                    if clear:
                        self.groups[a[0]] &= ~want
                    return self._wake(t, bits, self.groups[a[0]])
            return self.set_a0(self.groups[a[0]])
        if name == "_event_group_clear_bits":
            old = self.groups.get(a[0], 0)
            self.groups[a[0]] = old & ~a[1]
            return self.set_a0(old)
        if name == "_event_group_wait_bits":
            bits = self.groups.get(a[0], 0)
            want, clear, all_ = a[1], a[2], a[3]
            if (bits & want) == want if all_ else bits & want:
                if clear:
                    self.groups[a[0]] = bits & ~want
                return self.set_a0(bits)
            return self._block(("bits", a[0], (want, clear, all_)), a[4], timeout_result=bits)
        if name == "_timer_setfn":
            self.timers[a[0]] = {"fn": a[1], "arg": a[2], "armed": None}
            return self.set_a0(0)
        if name in ("_timer_arm", "_timer_arm_us"):
            self.timers.setdefault(a[0], {"fn": None, "arg": None})["armed"] = (a[1], a[2], name)
            return self.set_a0(0)
        if name in ("_timer_disarm", "_timer_done"):
            if a[0] in self.timers:
                self.timers[a[0]]["armed"] = None
            return self.set_a0(0)
        if name == "_event_post":
            return post_event(self, a[0], a[1], a[2], a[3], a[4])
        if name == "_nvs_open":
            self.models["_nvs_open"] += 1
            if a[2]:
                self.mu.mem_write(a[2], self.new_handle().to_bytes(4, "little"))
            return self.set_a0(0)
        if name.startswith("_nvs_get"):
            self.models["_nvs_get"] += 1
            return self.set_a0(0x1102)
        return self.set_a0(0)

    def cstr(self, p, n=32):
        try:
            return bytes(self.mu.mem_read(p, n)).split(b"\0")[0].decode("latin1")
        except Exception:
            return f"<{p:#x}>"

    # ---- blocking and waking (inside an OSI call: pc is at the slot's `ret`, ra is the caller)
    def _waiter(self, kind, obj):
        ws = [t for t in self.sched.tasks if t.state == "blocked" and t.waiting and t.waiting[:2] == (kind, obj)]
        return min(ws, key=lambda t: (-t.prio, t.ready_since)) if ws else None

    def _block(self, waiting, timeout, timeout_result=PD_FALSE):
        if timeout == 0:
            return self.set_a0(timeout_result)
        if self.running is not None and self.running.nested:
            self.fault = f"unmodelled: the nested {self.running.nested[-1][0]} handler blocked (VND_MESH)"
            self.mu.emu_stop()
            return
        t = self.running
        t.waiting = waiting
        t.state = "blocked"
        t.wake_value = None
        self.events.append(("block", t.name, waiting[0], self.img.where(self._ra())))
        self._save_and_switch(t)

    def _wake(self, task, result, own_result):
        if self.running is not None and self.running.nested and task is not self.running:
            self.fault = f"unmodelled: the nested {self.running.nested[-1][0]} handler woke {task.name} (VND_MESH)"
            self.mu.emu_stop()
            return
        """Make TASK ready with a0 = RESULT; the running caller gets OWN_RESULT, and yields if TASK
        has higher priority (FreeRTOS: the woken task runs before the sender returns)."""
        task.wake_value = result
        self.sched.make_ready(task)
        self.events.append(("wake", task.name, task.prio))
        if self.sched.preempts(task, self.running):
            return self._yield_to(own_result)
        return self.set_a0(own_result)

    def _yield_to(self, own_result):
        t = self.running
        self.set_a0(own_result)
        self.sched.make_ready(t)
        t.wake_value = own_result
        self._save_and_switch(t)

    def _ra(self):
        from unicorn.riscv_const import UC_RISCV_REG_RA
        return self.mu.reg_read(UC_RISCV_REG_RA)

    def _save_and_switch(self, t):
        from unicorn.riscv_const import UC_RISCV_REG_PC
        self.mu.reg_write(UC_RISCV_REG_PC, self._ra())   # resume as if the OSI call returned
        t.context = self.mu.context_save()
        self.switch = True
        self.mu.emu_stop()

    def _finish_running(self):
        t = self.running
        if t is self.event_task:       # a handler returned: the loop goes on with its pending work
            t.context, t.state = None, "ready"
            self.switch = True
            self.mu.emu_stop()
            return
        t.state = "done" if t is not self.caller else "ready"
        if t is self.caller:
            self.events.append(("returned", t.name))
            self.app_returned = True
            self.app_result = self.reg(0)
        self.switch = True
        self.mu.emu_stop()

    def _stop_running(self):
        self.switch = True
        self.mu.emu_stop()

    # ---- running
    def _start_task(self, t):
        from unicorn.riscv_const import UC_RISCV_REG_SP, UC_RISCV_REG_RA, UC_RISCV_REG_A0, UC_RISCV_REG_PC
        self.mu.reg_write(UC_RISCV_REG_SP, t.stack_top)
        self.mu.reg_write(UC_RISCV_REG_RA, SENTINEL)
        self.mu.reg_write(UC_RISCV_REG_A0, t.arg)
        self.mu.reg_write(UC_RISCV_REG_PC, t.entry)
        t.started = True

    def run(self, budget=5_000_000):
        """Run the scheduler until the app task finishes its call (app_returned) or no task is
        ready. Returns 'app', 'idle', 'fault' or 'budget' (BUDGET instructions in one task run, or
        MAX_SWITCHES scheduler steps: a schedule that never settles)."""
        from unicorn import UcError
        from unicorn.riscv_const import UC_RISCV_REG_A0, UC_RISCV_REG_PC
        for _ in range(MAX_SWITCHES):
            t = self.sched.pick()
            if t is None:
                return "idle"
            if t is self.caller and self.app_returned:
                return "app"
            if t is self.event_task and t.context is None:
                step = self._next_handler(t)
                if step == "yield":
                    continue                   # still ready, nothing set up: the poster it woke runs first
                if not step:
                    t.state = "blocked"        # the loop waits for a post
                    continue
                if self._loop_yields(t):
                    continue                   # a poster it woke outranks it (review 42 E2)
            if getattr(t, "retry", None) is not None:
                if not self._retry_post(t):
                    continue                   # the queue is full again: blocked again
                if self.sched.pick() is not t:
                    t.state = "ready"
                    continue                   # its post readied the loop task, which outranks it
            self.running, t.state, self.switch = t, "running", False
            if t.context is not None:
                self.mu.context_restore(t.context)
                if t.wake_value is not None:
                    self.mu.reg_write(UC_RISCV_REG_A0, t.wake_value)
                t.context = None
            elif not t.started:
                self._start_task(t)
            try:
                self.mu.emu_start(self.pc(), 0xFFFFFFF0, count=budget)
            except UcError as e:
                self.fault = self.fault or f"{e} in {self.img.where(self.pc())}"
            if self.fault:
                return "fault"
            if not self.switch:
                return "budget"
        return "budget"

    def _next_handler(self, t):
        """Set up the event task's next handler call: the rest of the current event's handlers, else
        the next queued event (waking a poster blocked on the full queue). False when there is none;
        "yield" when taking an event with no handlers readied a poster that outranks the loop task, which
        then runs before the loop takes another (FreeRTOS: xQueueReceive yields to the higher-priority
        sender at once)."""
        if not t.pending:
            if not self._take_event(t):
                return False
            if not t.pending:
                if self._loop_yields(t):
                    return "yield"
                return self._next_handler(t)
        from unicorn.riscv_const import UC_RISCV_REG_SP, UC_RISCV_REG_RA, UC_RISCV_REG_A0, UC_RISCV_REG_PC
        fn, args = t.pending.pop(0)
        self.mu.reg_write(UC_RISCV_REG_SP, t.stack_top)
        self.mu.reg_write(UC_RISCV_REG_RA, SENTINEL)
        for i in range(8):
            self.mu.reg_write(UC_RISCV_REG_A0 + i, (args[i] & 0xFFFFFFFF) if i < len(args) else 0)
        self.mu.reg_write(UC_RISCV_REG_PC, fn)
        t.context = self.mu.context_save()
        t.wake_value = None
        return True

    def _take_event(self, t):
        """The loop takes the next queued event: a poster blocked on the full queue gets its slot and is
        made ready (FreeRTOS xQueueReceive; it outranks the loop task, so run() lets it go first); the
        event's handlers become pending. False when the queue is empty."""
        if not self.evq:
            return False
        base, eid, data = self.evq.pop(0)
        poster = self._waiter("evq", None)
        if poster:
            # review 44 E2': xQueueReceive only readies the sender; it copies its item when it runs again
            # (xQueueGenericSend retries), so the item waits in `retry` until then (_retry_post)
            poster.retry = poster.waiting[2]
            self.sched.make_ready(poster)
            self.events.append(("wake", poster.name, poster.prio))
        buf = self.alloc(max(len(data), 1), internal=True) if data else 0
        if data:
            self.mu.mem_write(buf, data)
        t.pending = [(h["handler"], (h["arg"], base, eid, buf)) for h in dispatch_order(self.handlers, base, eid)]
        self.events.append(("event", base, eid, len(t.pending)))
        return True

    def _loop_yields(self, t):
        """After the loop task took an event: True when a task it readied outranks it (review 42 E2)."""
        return self.sched.pick() is not t

    def _retry_post(self, t):
        """A woken poster's retried post (review 44 E2'): with room, its item joins the queue and the post
        returns ESP_OK; with the queue full again, it blocks again. True when the item was queued."""
        item, t.retry = t.retry, None
        if len(self.evq) < EVENT_QUEUE_SIZE:
            self.evq.append(item)
            t.wake_value = 0
            ev = self.event_task
            if ev.state == "blocked" and ev.waiting is None:
                self.sched.make_ready(ev)
            return True
        t.state, t.waiting, t.wake_value = "blocked", ("evq", None, item), None
        self.events.append(("block", t.name, "evq", "retry"))
        return False

    def call(self, function, args=(), caller=None):
        """A call made by CALLER (default: the application task) to FUNCTION (a symbol or an
        address); runs every task the call wakes, until the call returns and nothing of higher
        priority than the caller is ready. Returns (result, outcome). An idle caller is blocked."""
        from unicorn.riscv_const import UC_RISCV_REG_SP, UC_RISCV_REG_RA, UC_RISCV_REG_A0, UC_RISCV_REG_PC
        caller = caller or self.app
        self.caller = caller
        self.app_returned, self.app_result = False, None
        self.mu.reg_write(UC_RISCV_REG_SP, caller.stack_top)
        self.mu.reg_write(UC_RISCV_REG_RA, SENTINEL)
        for i in range(8):
            self.mu.reg_write(UC_RISCV_REG_A0 + i, (args[i] & 0xFFFFFFFF) if i < len(args) else 0)
        self.mu.reg_write(UC_RISCV_REG_PC, function if isinstance(function, int) else self.img.symbols[function])
        caller.context, caller.started = self.mu.context_save(), True
        caller.wake_value = None
        self.sched.make_ready(caller)
        outcome = self.run()
        caller.state = "blocked"
        return self.app_result, outcome

    def quiesce(self):
        """Let the mesh tasks run until every one is blocked (no caller has a call pending)."""
        return self.run()


# ---- frame steps (option 3: libmesh's own entries, net80211's receive path modelled) -------------
BEACON_MODEL = (
    "Beacon received while not connected (option b; connected deferred). Review 41 corrections included. "
    "RX path: libpp ppRxPkt calls the station RX callback (ic_register_rx_cb -> pTxRx+936) with (esf, "
    "lb rx_ctrl[0] = the RSSI sign-extended, 0) (+0xfc..0x106); sta_rx_cb -> sta_input(g_ic+16, esf, rssi, 0) "
    "-> sta_recv_mgmt(.., a3 = rssi) (sta_input +0x56e..0x57c). sta_recv_mgmt calls libmesh only when "
    "ieee80211_parse_beacon returns 0 (+0x284) and scan_parse_beacon does not return -1 (+0x2b2). The builder "
    "makes only frames that pass both by construction (an under-approximation): exactly one SSID IE of 1..32 "
    "non-zero-led bytes (not hidden), one rates IE of 1..15 bytes (with extended rates, rates + extended <= 15), "
    "a channel in 1..13 (an under-approximation: retail also receives on 14, review 48 C1) allowed by the scan config, a DS IE (if any) equal to that "
    "channel, no CSA (37), RSN (48), HT (45/61) or WPA vendor IE, no privacy bit, and no vendor IE whose handling "
    "depends on unmodelled NVS (50:6f:9a:29 is_rsne_override_oui, 50:6f:9a:2b). The mesh-SSID override "
    "(is_esp_mesh_ssid storing ie+7 at params+36) makes parse_beacon check ie[8] as the SSID length: that gate "
    "depends on libmesh's classifier, so it is computed after the walk, and a failing frame is dropped there "
    "(classifier calls made, no scan entry, no esp_mesh_parse_beacon). Vendor IEs (221) in retail order "
    "(+0x252..0x33e, then +0x33e/+0x368): 00:50:f2:01 (len > 3) taken; is_rsne_override_oui; 50:6f:9a:2b; "
    "00:50:f2:02 with ie[6] in {0,1} (len > 5) taken (WMM); 00:50:f2:04 taken (WPS); 50:6f:9a:1c taken; then, "
    "only when g_ic+680 != 0 (LR mode), 18:fe:34:07 (len > 3) taken; then, with g_ic+116 set (mesh on), "
    "check_vnd_ie(ie, frame+10), a non-zero result skipping the IE, and else the classifiers in order "
    "(CLASSIFIERS). IE walk: used while more than one byte remains and len + 1 < remaining (+0x10a, +0x14e). "
    "The call (+0x41e..0x48a; g_ic+116 set, not connected): esp_mesh_parse_beacon(0, frame+10, 0, rssi, "
    "{params+84, +104}, {params+88, +92, +96, +100}); rssi is -128..127, sign-extended. Review 42: params+36 is "
    "written in walk order (ssid_writer: the first SSID IE, then each mesh-SSID classification; the last writer "
    "wins), and only an override's length byte (ie[8]) is checked against 1..32; outside a scan the RX channel is "
    "the home channel, which is not tracked, so no channel or DS IE is generated there; WAPI (68) is not "
    "generated. beacon() raises ValueError for a frame the builder does not generate, sometimes after libmesh's "
    "classifiers already ran on the Wi-Fi task: the chain is then discarded, never continued or stored. crc32_le "
    "(ROM) is not modelled: it is a stub returning 0, so esp_mesh_check_vnd_ie accepts a generated unencrypted mesh "
    "IE exactly when its 4-byte CRC trailer is 0; a generated IE stands for a retail IE whose trailer is correct.")
CLASSIFIERS = ((76, 84, 0), (84, 36, 7), (88, 88, 0), (92, 92, 0), (96, 96, 0), (100, 100, 0), (80, 104, 0),
               (104, 108, 0))   # the last: is_esp_mesh_ps -> params+108 (ieee80211_parse_beacon +0x408)
OUI_WPA, OUI_WMM, OUI_WPS = bytes([0x00, 0x50, 0xF2, 0x01]), bytes([0x00, 0x50, 0xF2, 0x02]), bytes([0x00, 0x50, 0xF2, 0x04])
OUI_RSNE_OVERRIDE, OUI_NVS_2B, OUI_1C = bytes([0x50, 0x6F, 0x9A, 0x29]), bytes([0x50, 0x6F, 0x9A, 0x2B]), bytes([0x50, 0x6F, 0x9A, 0x1C])
OUI_ESP_T7 = bytes([0x18, 0xFE, 0x34, 0x07])


def vendor_prefilter(body, lr_mode):
    """True when net80211 takes this vendor IE before the mesh dispatch (BEACON_MODEL, retail order)."""
    n, oui = len(body), bytes(body[0:4])
    if n > 3 and oui == OUI_WPA:
        return True
    if n > 3 and oui in (OUI_RSNE_OVERRIDE, OUI_NVS_2B):
        raise ValueError("vendor IE gated on unmodelled NVS (BEACON_MODEL: not generated)")
    if n > 3:
        if n > 5 and oui == OUI_WMM and body[4] in (0, 1):
            return True
        if oui in (OUI_WPS, OUI_1C):
            return True
        if lr_mode and oui == OUI_ESP_T7:
            return True
    return False


def ssid_writer(ies, overrides):
    """Review 42 B1: the index of the IE whose bytes params+36 holds after ieee80211_parse_beacon's walk.
    The first SSID IE writes it (.L171 +0x1e2..0x1ee, a flag at 4(sp)); an IE is_esp_mesh_ssid classifies
    (OVERRIDES: their indexes) overwrites it with ie+7 (+0x3b0..0x3bc). The last writer wins."""
    writer, seen_ssid = None, False
    for k, (eid, _) in enumerate(ies):
        if eid == 0 and not seen_ssid:
            writer, seen_ssid = k, True
        elif k in overrides:
            writer = k
    return writer


def ssid_dropped(n):
    """parse_beacon drops the frame when params+36's length byte is above 32 (.L206 +0x50a..0x512)."""
    return n > 32


def ssid_hidden(ssid):
    """scan_check_hidden: length 0 or all zero bytes. Hidden SSIDs are not generated (BEACON_MODEL)."""
    return not ssid or not any(ssid)


def override_ssid(read, ie, ie_end):
    """The SSID parse_beacon reads through a mesh-SSID override (is_esp_mesh_ssid stores ie+7): its length
    at ie+8 and its bytes from ie+9. READ(addr, n) reads memory. Raises ValueError when the length byte or
    the bytes lie past the IE (not generated)."""
    if ie + 9 > ie_end:
        raise ValueError("mesh-SSID override length outside its IE (BEACON_MODEL: not generated)")
    n = read(ie + 8, 1)[0]
    if ie + 9 + n > ie_end:
        raise ValueError("mesh-SSID override bytes outside its IE (BEACON_MODEL: not generated)")
    return n, bytes(read(ie + 9, n))


def check_beacon_shape(chain, ies, channel, capability):
    """The builder's restrictions (BEACON_MODEL). Raises ValueError for a frame the harness does not build.
    CHANNEL is None outside a scan (review 42 B2: the RX channel is then the home channel, not tracked)."""
    if capability & 0x0010:
        raise ValueError("privacy bit (BEACON_MODEL: not generated)")
    if not chain.scan["active"] and channel is not None:
        raise ValueError("a channel outside a scan (the home channel is not tracked; BEACON_MODEL)")
    if channel is not None and not 1 <= channel <= 13:
        raise ValueError("channel outside 1..13 (beacons on 14 are not generated: an under-approximation)")
    ids = [i for i, _ in ies]
    ssid = [b for i, b in ies if i == 0]
    rates = [b for i, b in ies if i == 1]
    ext = [b for i, b in ies if i == 50]
    if len(ssid) != 1 or not 1 <= len(ssid[0]) <= 32 or ssid[0][0] == 0:
        raise ValueError("exactly one non-hidden SSID IE of 1..32 bytes")
    if len(rates) != 1 or not 1 <= len(rates[0]) <= 15 or (ext and len(rates[0]) + len(ext[0]) > 15) or len(ext) > 1:
        raise ValueError("one rates IE of 1..15 bytes; rates + extended rates <= 15")
    if any(i in (37, 48, 45, 61, 68) for i in ids):
        raise ValueError("CSA/RSN/HT/WAPI IE (BEACON_MODEL: not generated)")
    for i, b in ies:
        if i == 3 and channel is None:
            raise ValueError("DS IE outside a scan (the home channel is not tracked; BEACON_MODEL)")
        if i == 3 and (len(b) != 1 or b[0] != channel):
            raise ValueError("DS IE must equal the RX channel")
        if i == 221 and len(b) > 3 and bytes(b[0:4]) == OUI_WPA:
            raise ValueError("WPA vendor IE (BEACON_MODEL: not generated)")
    sc = chain.scan
    if sc["active"]:
        cfg = sc["config"]
        if cfg["channel"] and channel != cfg["channel"]:
            raise ValueError("beacon off the scan's channel")
        if not cfg["channel"] and cfg["bitmap"] and not (cfg["bitmap"] >> channel) & 1:
            raise ValueError("beacon off the scan's channel bitmap")


def beacon(chain, transmitter, ies, rssi, channel=None, capability=0x0001):
    """Deliver one beacon (BEACON_MODEL) on the Wi-Fi task. IES: [(element id, bytes)]. Returns a dict of
    what happened. Raises ValueError for a frame outside the builder's restrictions."""
    import struct
    if not -128 <= rssi <= 127:
        raise ValueError("rssi is an int8")
    if not chain.scan["active"]:
        if channel is not None:
            raise ValueError("a channel outside a scan (the home channel is not tracked; BEACON_MODEL)")
    elif channel is None:
        channel = chain.scan["config"]["channel"] or 6
    for eid, body in ies:
        if not (0 <= eid <= 255 and len(body) <= 255):
            raise ValueError("malformed IE: the harness only builds well-formed frames")
    check_beacon_shape(chain, ies, channel, capability)
    word = lambda a, n=4: int.from_bytes(bytes(chain.mu.mem_read(a, n)), "little")
    g_ic = chain.img.symbols["g_ic"]
    lr_mode = bool(word(g_ic + 680))
    taken = [i == 221 and vendor_prefilter(b, lr_mode) for i, b in ies]   # may raise (NVS-gated)
    frame = bytearray(b"\x80\x00\x00\x00" + b"\xff" * 6 + bytes(transmitter) + bytes(transmitter) + b"\x00\x00")
    frame += bytes(8) + struct.pack("<HH", 100, capability)          # timestamp, interval, capability
    offsets = []
    for eid, body in ies:
        offsets.append(len(frame))
        frame += bytes([eid, len(body)]) + bytes(body)
    buf = chain.alloc(len(frame), internal=True)
    chain.mu.mem_write(buf, bytes(frame))
    chain.models["beacon_rx"] += 1
    table = chain.img.symbols["esp_mesh_quick_funcs"]
    out = {"mesh_on": bool(word(g_ic + 116)), "classified": [], "parse_beacon": None, "dropped": None}
    params = {84: 0, 104: 0, 88: 0, 92: 0, 96: 0, 100: 0, 36: 0, 108: 0}
    if out["mesh_on"]:
        for (eid, body), off, tk in zip(ies, offsets, taken):
            if eid != 221 or tk:
                continue
            ie = buf + off
            r, outcome = chain.call(word(table + 8), (ie, buf + 10), caller=chain.wifi)
            if outcome != "app":
                out["stopped"] = outcome
                return out
            if r:
                continue
            for slot, field, plus in CLASSIFIERS:
                r, outcome = chain.call(word(table + slot), (ie,), caller=chain.wifi)
                if outcome != "app":
                    out["stopped"] = outcome
                    return out
                if r:
                    params[field] = ie + plus
                    out["classified"].append((off, slot))
                    break
    # the SSID parse_beacon checks is params+36's, written in walk order (ssid_writer)
    overrides = {offsets.index(off) for off, slot in out["classified"] if slot == 84}
    k = ssid_writer(ies, overrides)
    if k in overrides:
        ie = buf + offsets[k]
        slen, ssid = override_ssid(chain.mu.mem_read, ie, ie + 2 + len(ies[k][1]))
    else:
        slen, ssid = len(ies[k][1]), bytes(ies[k][1])
    if ssid_dropped(slen):
        out["dropped"] = "parse_beacon: SSID length above 32"
        return out
    if ssid_hidden(ssid):
        raise ValueError("hidden SSID after the walk (scan_check_hidden; BEACON_MODEL: not generated)")
    if chain.scan["active"]:
        scan_entry(chain, buf, len(frame), transmitter, ssid, params, rssi, channel)
    if not out["mesh_on"]:
        return out                                     # sta_recv_mgmt makes no libmesh call
    a4, a5 = chain.alloc(8, internal=True), chain.alloc(16, internal=True)
    chain.mu.mem_write(a4, struct.pack("<II", params[84], params[104]))
    chain.mu.mem_write(a5, struct.pack("<IIII", params[88], params[92], params[96], params[100]))
    r, outcome = chain.call(word(table + 0), (0, buf + 10, 0, rssi, a4, a5), caller=chain.wifi)
    out["parse_beacon"] = (r, outcome)
    return out


SCAN_MODEL = (
    "Scan list (getter-boundary models; review 41 corrections included). libmesh's esp_wifi_scan_start starts a "
    "scan with its wifi_scan_config_t (esp_wifi_types_generic.h: ssid* @0, bssid* @4, channel @8, show_hidden @9, "
    "channel_bitmap.ghz_2_channels @32): the list and scannum are cleared (scan_start_handler -> clear_bss_queue); "
    "the sorted array, its count and cursor are kept (they belong to the sort APIs only); the scan id is the "
    "per-start counter (esp_wifi_scan_start .LANCHOR25: 0 first, +1 per start, wrapping at 128). A beacon passing "
    "BEACON_MODEL's gates during the scan adds an entry, as scan_add_ssid does: bssid, ssid from params+36, "
    "primary channel, second 0, rssi, authmode 0; inserted by signed RSSI, strongest first, keeping arrival order "
    "among equal RSSIs (+0x16c..0x20e); scannum + 1. +52 = a 62-byte copy from params+84 when mesh is on, params+84 "
    "is set and (params+108 set) == (g_mesh_init_ps_type != 0); +56 = a 13-byte copy from params+104 when the +52 "
    "copy was made and params+104 is set. Allocation failure (alloc_fail): no entry. Under-approximations: beacons "
    "only on the config's channel (or a bitmap channel when it is 0); with an SSID or BSSID filter, only exactly "
    "matching beacons are generated; one entry per BSSID per scan; no hidden SSIDs; authmode open and second 0 "
    "(no RSN/WPA/HT/privacy is generated); the copied IE bytes lie inside the frame; an allocation failure loses "
    "the whole entry (the 62/13-byte partial copies are not modelled). Not modelled, so the chain ends: a scan "
    "start while a scan is active (review 42 S2) and a non-zero max_scan_ap_num (+41, which evicts in retail; "
    "libmesh writes 0).")


def scan_entry(chain, buf, flen, bssid, ssid, params, rssi, channel):
    bssid = bytes(bssid)
    cfg = chain.scan["config"]
    if cfg["ssid"] is not None and ssid != cfg["ssid"]:
        raise ValueError("beacon not matching the scan's SSID filter (SCAN_MODEL: not generated)")
    if cfg["bssid"] is not None and bssid != cfg["bssid"]:
        raise ValueError("beacon not matching the scan's BSSID filter (SCAN_MODEL: not generated)")
    if any(e["bssid"] == bssid for e in chain.scan["aps"]):
        raise ValueError("one entry per BSSID per scan (SCAN_MODEL)")
    if chain.alloc_fail:
        return
    word = lambda a, n=4: int.from_bytes(bytes(chain.mu.mem_read(a, n)), "little")
    ps_type = word(chain.img.symbols["g_mesh_init_ps_type"])
    e = {"bssid": bssid, "ssid": ssid[:32], "primary": channel, "second": 0, "rssi": rssi & 0xFF,
         "authmode": 0, "ie52": None, "ie56": None}
    if params[84] and (bool(params[108]) == bool(ps_type)):
        if params[84] + 62 > buf + flen or (params[104] and params[104] + 13 > buf + flen):
            raise ValueError("copied IE bytes must lie inside the frame (SCAN_MODEL)")
        e["ie52"] = bytes(chain.mu.mem_read(params[84], 62))
        if params[104]:
            e["ie56"] = bytes(chain.mu.mem_read(params[104], 13))
    signed = lambda v: v - 256 if v > 127 else v
    aps = chain.scan["aps"]
    pos = next((i for i, x in enumerate(aps) if signed(x["rssi"]) < signed(e["rssi"])), len(aps))
    aps.insert(pos, e)
    chain.scan["scannum"] += 1
    chain.models["scan_list"] += 1


def _sizes(sel, e):
    a = 58 if sel in (1, 9) else 62 if sel in (16, 24) else 0
    n = a if (a and e["ie52"]) else 0
    if sel in (8, 9, 24) and e["ie56"] and (sel == 8 or n):
        n += 13
    return n


def _fill(chain, sel, e, rec, ie):
    if rec:
        r = bytearray(92)
        r[0:6] = e["bssid"]
        r[6:6 + len(e["ssid"])] = e["ssid"]
        r[39] = e["primary"] & 0xFF
        r[40:44] = e["second"].to_bytes(4, "little")
        r[44] = e["rssi"]
        r[48:52] = e["authmode"].to_bytes(4, "little")
        chain.mu.mem_write(rec, bytes(r))
    if ie:
        first = 58 if sel in (1, 9) else 62 if sel in (16, 24) else 0
        at = 0
        if first and e["ie52"]:
            chain.mu.mem_write(ie, e["ie52"][:first])
            at = first
        if sel in (8, 9, 24) and e["ie56"] and (sel == 8 or at):
            chain.mu.mem_write(ie + at, e["ie56"])


def _wifi_err(chain):
    if not chain.wifi_state["inited"]:
        return 0x3001
    if not chain.wifi_state["started"]:
        return 0x3002
    return None


def _key(chain, e):
    if not e["ie52"]:
        return 0
    topo = int.from_bytes(bytes(chain.mu.mem_read(chain.img.symbols["g_mesh_topology"], 4)), "little")
    return e["ie52"][15] if not topo else int.from_bytes(e["ie52"][60:62], "little")


def g_get_ap_num(chain, a):
    err = _wifi_err(chain)                          # +0x10 (0x3001), +0x1c (0x3002)
    if err:
        return err
    if not a[0]:
        return 258                                  # +0x20..0x24
    chain.mu.mem_write(a[0], (chain.scan["scannum"] & 0xFFFF).to_bytes(2, "little"))   # scan_get_apnum: scannum
    return 0


def g_get_cur_ap_info(chain, a):
    err = _wifi_err(chain)
    if err:
        return err
    if a[1]:
        chain.mu.mem_write(a[1], bytes(4))
    if not chain.scan["aps"]:
        return 0xFFFFFFFF
    if a[1]:
        chain.mu.mem_write(a[1], _sizes(a[0], chain.scan["aps"][0]).to_bytes(4, "little"))
    return 0


def g_get_cur_ap_record(chain, a):
    err = _wifi_err(chain)
    if err:
        return err
    if not chain.scan["aps"]:
        return 0xFFFFFFFF
    e = chain.scan["aps"].pop(0)                    # frees the entry; scannum is not decremented
    _fill(chain, a[0], e, a[1], a[2])
    return 0


def g_sort_ap_records(chain, a):
    n = chain.scan["scannum"]
    if not n:
        return 0
    aps = chain.scan["aps"]
    if n != len(aps):
        # the array is sized by scannum and filled from the list; a mismatch path is not modelled
        chain.fault = "unmodelled: esp_wifi_scan_sort_ap_records with scannum != list length"
        chain.mu.emu_stop()
        return None
    if chain.alloc_fail:
        return 257                                  # the old array is kept
    arr = []
    for e in aps:                      # insertion sort, descending by key, stable
        k = _key(chain, e)
        pos = next((i for i, x in enumerate(arr) if _key(chain, x) < k), len(arr))
        arr.insert(pos, e)
    chain.scan.update(aps=[], sorted=arr, cursor=0)
    return 0


def g_sort_get_cur_ap_record(chain, a):
    err = _wifi_err(chain)
    if err:
        return err
    if not a[1]:
        return 258
    arr = chain.scan["sorted"]
    if not arr:
        return 0xFFFFFFFF
    e = arr[chain.scan["cursor"]]
    _fill(chain, a[0], e, a[1], a[2])
    chain.scan["cursor"] += 1
    if chain.scan["cursor"] >= len(arr):
        chain.scan.update(sorted=None, cursor=0)
    return 0                                       # +0x15a..0x166: unlock, then li a0,0


def g_sort_get_cur_ap_info(chain, a):
    err = _wifi_err(chain)
    if err:
        return err
    if not a[1]:
        return 258
    chain.mu.mem_write(a[1], bytes(4))              # +0x44: *out = 0 before either -1 path
    arr = chain.scan["sorted"]
    if not arr:
        return 0xFFFFFFFF
    chain.mu.mem_write(a[1], _sizes(a[0], arr[chain.scan["cursor"]]).to_bytes(4, "little"))
    return 0


def read_scan_config(chain, p):
    """wifi_scan_config_t (esp_wifi_types_generic.h): ssid* @0, bssid* @4, channel @8, show_hidden @9,
    channel_bitmap.ghz_2_channels @32. NULL: the defaults (all channels, no filter)."""
    if not p:
        return {"ssid": None, "bssid": None, "channel": 0, "show_hidden": False, "bitmap": 0, "max_ap": 0}
    word = lambda a, n=4: int.from_bytes(bytes(chain.mu.mem_read(a, n)), "little")
    sp, bp = word(p), word(p + 4)
    ssid = bytes(chain.mu.mem_read(sp, 33)).split(b"\0")[0] if sp else None
    return {"ssid": ssid, "bssid": bytes(chain.mu.mem_read(bp, 6)) if bp else None, "channel": word(p + 8, 1),
            "show_hidden": bool(word(p + 9, 1)), "bitmap": word(p + 32, 2), "max_ap": word(p + 41, 1)}


def g_scan_start(chain, a):
    err = _wifi_err(chain)
    if err:
        return err
    sc = chain.scan
    if sc["active"]:
        # review 42 S2: retail takes a scan id, zeroes scannum (ieee80211_sta_scan +0x22..0x26) and
        # cancels the running scan in cnx_sta_scan_cmd (+0x72), or returns 0x3006 while connecting;
        # the list is cleared later by scan_start_handler. That window is not modelled.
        chain.fault = "unmodelled: esp_wifi_scan_start while a scan is active"
        chain.mu.emu_stop()
        return None
    cfg = read_scan_config(chain, a[0])
    if cfg["max_ap"]:
        # review 42 S1: a non-zero max_scan_ap_num makes scan_add_ssid evict the weakest entry
        # (+0x190..0x1d2); libmesh writes 0 (mesh_nwk_task_main +0x70c)
        chain.fault = "unmodelled: esp_wifi_scan_start with max_scan_ap_num != 0"
        chain.mu.emu_stop()
        return None
    sc["scan_id"] = sc["starts"] % 128               # the id is taken first (+0x42..0x74)
    sc["starts"] += 1
    if chain.alloc_fail:
        return 257                                   # review 48 S5: the 68-/24-byte malloc (+0xd2/+0x166) fails
    # review 48 C1: ieee80211_regdomain_check_channel = chm_check_channel_is_valid (1..14, the 2.4 GHz band bit)
    # && chan_in_range: regdomain max/min_chan are 14/1 under policy AUTO (g_wifi_nvs+1036 = 0), the first-boot
    # default ("01", schan 1, nchan 11, AUTO: wifi_nvs_validate_country)
    if cfg["channel"] and not 1 <= cfg["channel"] <= 14:
        return 258                                   # review 44 S4: +0x78..0xb0
    sc.update(active=True, aps=[], scannum=0, config=cfg)
    return 0


def _dispatching(chain):
    """The loop is inside an event's dispatch (it holds the loop mutex, esp_event.c 695-777)."""
    ev = chain.event_task
    return chain.running is ev or bool(ev.pending) or ev.context is not None


def _registration_guard(chain, what):
    # review 42 E4: register takes the loop mutex (876) and unregister waits for it (953-974); from a
    # handler, unregister marks the node and posts a cleanup event. Neither is modelled mid-dispatch.
    if _dispatching(chain):
        where = "inside a handler" if chain.running is chain.event_task else "while the loop dispatches"
        chain.fault = f"unmodelled: esp_event_handler_{what} {where}"
        chain.mu.emu_stop()
        return True
    return False


ESP_ERR_INVALID_ARG = 0x102


def g_event_register(chain, a):
    # esp_event.h: registering the same handler to the same event again overwrites its argument and
    # keeps its position in the list
    if _registration_guard(chain, "register"):
        return None
    if a[0] == 0 and a[1] & 0xFFFFFFFF != 0xFFFFFFFF:
        return ESP_ERR_INVALID_ARG                  # esp_event.c 862-866: ANY_BASE needs ESP_EVENT_ANY_ID
    for k, h in enumerate(chain.handlers):
        if (h["base"], h["id"], h["handler"]) == (a[0], a[1] & 0xFFFFFFFF, a[2]):
            if k != len(chain.handlers) - 1:
                # review 44: retail de-duplicates only within the handler list it adds to (186-195); after a
                # later registration made a new loop or base node, it adds a duplicate. Not modelled.
                chain.fault = "unmodelled: esp_event_handler_register of a handler registered before others"
                chain.mu.emu_stop()
                return None
            h["arg"] = a[3]
            return 0
    chain.handlers.append({"base": a[0], "id": a[1] & 0xFFFFFFFF, "handler": a[2], "arg": a[3]})
    return 0


def g_event_unregister(chain, a):
    if _registration_guard(chain, "unregister"):
        return None
    if a[0] == 0 and a[1] & 0xFFFFFFFF != 0xFFFFFFFF:
        return ESP_ERR_INVALID_ARG                  # esp_event.c 937-940 (review 48 latent)
    if not any((h["base"], h["id"], h["handler"]) == (a[0], a[1] & 0xFFFFFFFF, a[2]) for h in chain.handlers):
        return ESP_ERR_NOT_FOUND                    # loop_remove_handler finds nothing (391-405)
    chain.handlers[:] = [h for h in chain.handlers if (h["base"], h["id"], h["handler"]) != (a[0], a[1] & 0xFFFFFFFF, a[2])]
    return 0


GETTER_MODELS = (
    "libnet80211 ieee80211_api.o scan getters, modelled at their boundary from the retail code (see "
    "evidence/c3-snowball-08 README, P2): get_ap_num, get_cur_ap_info, get_cur_ap_record (pops), "
    "sort_ap_records (descending by mesh-IE key, stable), sort_get_cur_ap_record (advances; returns 0), "
    "sort_get_cur_ap_info (peeks). 0x3001/0x3002 follow the Wi-Fi state (a step choice).")
MODELS.update({
    "esp_wifi_scan_get_ap_num": (GETTER_MODELS, g_get_ap_num),
    "esp_wifi_scan_get_cur_ap_info": (GETTER_MODELS, g_get_cur_ap_info),
    "esp_wifi_scan_get_cur_ap_record": (GETTER_MODELS, g_get_cur_ap_record),
    "esp_wifi_scan_sort_ap_records": (GETTER_MODELS, g_sort_ap_records),
    "esp_wifi_scan_sort_get_cur_ap_record": (GETTER_MODELS, g_sort_get_cur_ap_record),
    "esp_wifi_scan_sort_get_cur_ap_info": (GETTER_MODELS, g_sort_get_cur_ap_info),
    "esp_wifi_scan_start": (SCAN_MODEL + " esp_wifi_scan_start starts that scan.", g_scan_start),
    "esp_event_handler_register": ("ESP-IDF esp_event.h: register (base, id, handler, arg) on the default loop; the "
                                   "same handler for the same event again overwrites its argument and keeps its "
                                   "position; dispatch is the event step", g_event_register),
    "esp_event_handler_unregister": ("ESP-IDF esp_event.h: unregister (base, id, handler)", g_event_unregister),
    "wifi_mesh_event_post": ("EVENT_LOOP_MODEL: libnet80211 wifi_mesh_event_post = OSI _event_post(WIFI_MESH_EVENT, id, "
                             "data, len, portMAX_DELAY)", lambda h, a: g_mesh_event_post(h, a)),
})
EVENT_TASK_PRIO = 20   # esp_task.h ESP_TASKD_EVENT_PRIO = configMAX_PRIORITIES (25) - 5; default_event_loop.c
EVENT_QUEUE_SIZE = 32  # esp_system Kconfig ESP_SYSTEM_EVENT_QUEUE_SIZE default 32 (default_event_loop.c .queue_size)
ESP_ERR_TIMEOUT = 0x107
ESP_ERR_NO_MEM = 0x101
ESP_ERR_NOT_FOUND = 0x105
EVENT_LOOP_MODEL = (
    "The default event loop (ESP-IDF v6.1.1 esp_event, default_event_loop.c): a bounded queue of EVENT_QUEUE_SIZE "
    "posts, each holding a copy of its data. esp_event_post with room queues and returns ESP_OK; with the queue full "
    "it returns ESP_ERR_TIMEOUT after a zero timeout and otherwise blocks the poster until the loop takes an event "
    "(OSI _event_post = esp_adapter esp_event_post_wrapper, portMAX_DELAY for OSI_FUNCS_TIME_BLOCKING). A post from "
    "the loop task itself uses timeout 0 (esp_event.c 1071-1075). Taking an event readies a poster blocked on the "
    "full queue, which runs first when it outranks the loop task (xQueueReceive). The loop task (EVENT_TASK_PRIO) "
    "takes events in post order and runs every handler registered for (ANY_BASE), (base, ESP_EVENT_ANY_ID) or "
    "(base, id) in registration order (878-907, 289-292, 695-757). Events posted by a synchronous ioctl model are "
    "posted as ppTask (priority 23) would: the event task runs before a caller below 20 resumes. libnet80211 "
    "wifi_mesh_event_post(id, data, len) posts (WIFI_MESH_EVENT, id) with portMAX_DELAY; ESP-IDF "
    "esp_mesh_send_event_internal posts (MESH_EVENT, id) with timeout 0. Not modelled, so the chain ends: register "
    "or unregister while the loop dispatches or from inside a handler (the loop mutex, 876 and 953-974). "
    "Under-approximations: ESP_ERR_NO_MEM from the data copy (1036-1042) and from register; ESP_ERR_INVALID_STATE "
    "before the default loop exists.")


def post_event(chain, base, eid, data, size, timeout):
    """esp_event_post on the default loop (EVENT_LOOP_MODEL), called from a hook inside the running task."""
    if chain.running is not None and chain.running.nested:
        chain.fault = f"unmodelled: the nested {chain.running.nested[-1][0]} handler posted an event (VND_MESH)"
        chain.mu.emu_stop()
        return None
    if base == 0 or eid & 0xFFFFFFFF == 0xFFFFFFFF:
        return chain.set_a0(ESP_ERR_INVALID_ARG)   # esp_event.c 1004-1006
    if data and size and chain.alloc_fail:
        return chain.set_a0(ESP_ERR_NO_MEM)        # review 48 S5: esp_event_calloc of the data copy (1036-1042)
    if chain.running is chain.event_task:
        timeout = 0                                # esp_event_post_to (1071-1075): the loop's own task
    item = (base, eid & 0xFFFFFFFF, bytes(chain.mu.mem_read(data, size)) if data and size else b"")
    chain.models["event_loop"] += 1
    if len(chain.evq) < EVENT_QUEUE_SIZE:
        chain.evq.append(item)
        ev = chain.event_task
        if ev.state == "blocked" and ev.waiting is None:
            chain.sched.make_ready(ev)
            if chain.sched.preempts(ev, chain.running):
                return chain._yield_to(0)
        return chain.set_a0(0)
    if timeout == 0:
        return chain.set_a0(ESP_ERR_TIMEOUT)
    return chain._block(("evq", None, item), timeout, timeout_result=ESP_ERR_TIMEOUT)


WIFI_STATE_MODEL = (
    "Wi-Fi interface state and its events (libnet80211). Initial state: initialised and started in STA mode, the "
    "order of ESP-IDF's mesh examples (esp_wifi_init, esp_wifi_start, then the mesh calls); a model choice. "
    "esp_wifi_set_mode -> wifi_set_mode_process: an invalid mode is 258; the same mode changes nothing; when started "
    "(g_ic+489 == 2), wifi_stop_old_mode cancels any scan (scan_cancel) and stops the interfaces the new mode drops, "
    "STA (_do_wifi_stop(1): STA_STOP) before AP (_do_wifi_stop(2): AP_STOP), then the interfaces it adds start, "
    "STA (_do_wifi_start(1): STA_START) before AP (_do_wifi_start(2): AP_START); not started, only the mode is "
    "recorded. A mode change during an active scan ends the chain as unmodelled until scan_cancel's posts are "
    "checked. The events go on the default loop (EVENT_LOOP_MODEL) with no data, posted as ppTask would (the event "
    "task runs before a lower-priority caller resumes). Mode 4 (NAN) returns 258 here where retail accepts it; "
    "libmesh passes only 1 and 3. Not posted: HOME_CHANNEL_CHANGE (43), which wifi_softap_start posts through "
    "chm_set_home_channel (+0x27e) before AP_START in the same ppTask run, so the two are dispatched back to back; "
    "libmesh's mesh_wifi_event_cb records every event id (+0x46) and reads it back only for id 5 (+0x6e), so the "
    "order libmesh can observe is unchanged (review 42 W4). An AP stop has no stations to disconnect first, "
    "because AP_STA_MODEL never joins one.")
WIFI_EVENT_IDS = {"STA_START": 2, "STA_STOP": 3, "AP_START": 12, "AP_STOP": 13}


def _post_wifi_event(chain, name):
    base = int.from_bytes(bytes(chain.mu.mem_read(chain.img.symbols["WIFI_EVENT"], 4)), "little")
    if len(chain.evq) >= EVENT_QUEUE_SIZE:
        chain.fault = f"unmodelled: {name} posted on a full event queue from a model"
        chain.mu.emu_stop()
        return False
    chain.evq.append((base, WIFI_EVENT_IDS[name], b""))
    ev = chain.event_task
    if ev.state == "blocked" and ev.waiting is None:
        chain.sched.make_ready(ev)
    chain.events.append(("wifi_event", name))
    return True


def _model_posted(chain, result):
    """The end of a synchronous ioctl model that posted events (review 42 E3): in retail the handler runs
    on ppTask (priority 23), posts, gives the caller's semaphore and blocks, so the event task (20) runs
    before a caller below 20 resumes. Returns the result, or None after yielding with it."""
    ev = chain.event_task
    if ev.state == "ready" and chain.sched.preempts(ev, chain.running):
        chain._yield_to(result)
        return None
    return result


def g_set_mode(chain, a):
    st = chain.wifi_state
    chain.events.append(("set_mode", a[0] & 0xFF, st["mode"], chain.img.where(chain._ra())))
    if not st["inited"]:
        return 0x3001
    new = a[0] & 0xFF
    if new > 3:
        return 258
    old = st["mode"]
    if new == old:
        return 0
    if st["started"]:
        if chain.scan["active"]:
            chain.fault = "unmodelled: Wi-Fi mode change during an active scan (scan_cancel)"
            chain.mu.emu_stop()
            return None
        for bit, name in ((1, "STA_STOP"), (2, "AP_STOP")):
            if (old & bit) and not (new & bit):
                _post_wifi_event(chain, name)
        for bit, name in ((1, "STA_START"), (2, "AP_START")):
            if (new & bit) and not (old & bit):
                _post_wifi_event(chain, name)
    st["mode"] = new
    return _model_posted(chain, 0)


def g_get_mode(chain, a):
    # esp_wifi_get_mode: 0x3001 (+0x10); NULL -> 258 (+0x12..0x16); *mode = the stored mode (+0x20..0x2c)
    if not chain.wifi_state["inited"]:
        return 0x3001
    if not a[0]:
        return 258
    chain.mu.mem_write(a[0], chain.wifi_state["mode"].to_bytes(4, "little"))
    return 0


def g_scan_stop(chain, a):
    # esp_wifi_scan_stop: 0x3001 (+0xc), 0x3002 (g_ic+489 <= 1, +0x18); then an ioctl to
    # wifi_scan_stop_process, which depends on connection state the harness does not hold
    err = _wifi_err(chain)
    if err:
        return err
    chain.fault = "unmodelled: esp_wifi_scan_stop (wifi_scan_stop_process)"
    chain.mu.emu_stop()
    return None


def g_set_country(chain, a):
    # review 48 C1: country and policy changes alter the channel range the chm and scan models use; not modelled
    chain.fault = "unmodelled: esp_wifi_set_country (country/policy change)"
    chain.mu.emu_stop()
    return None


MODELS["esp_wifi_set_country"] = ("esp_wifi_set_country: country and policy changes are not modelled (review 48 C1); "
                                  "the chain ends", g_set_country)
MODELS["esp_wifi_set_mode"] = (WIFI_STATE_MODEL, g_set_mode)
MODELS["esp_wifi_get_mode"] = ("WIFI_STATE_MODEL: esp_wifi_get_mode returns 0x3001 before init, 258 for NULL, and "
                               "otherwise writes the stored mode", g_get_mode)
MODELS["esp_wifi_scan_stop"] = ("esp_wifi_scan_stop: 0x3001 before init, 0x3002 before start; otherwise its handler "
                                "(wifi_scan_stop_process) is not modelled and the chain ends", g_scan_stop)


def wifi_init(chain):
    """App step: esp_wifi_init (public API). It creates the Wi-Fi global lock (DATA_MODELS)."""
    st = chain.wifi_state
    if st["inited"]:
        return 0
    st["inited"] = True
    if "g_wifi_global_lock" in chain.img.symbols:
        h = chain.new_handle()
        chain.sems[h] = {"max": 1, "count": 1, "mutex": True, "owner": None, "recursive": True, "depth": 0}
        chain.mu.mem_write(chain.img.symbols["g_wifi_global_lock"], h.to_bytes(4, "little"))
        chain.models["g_wifi_global_lock"] += 1
    return 0


def wifi_start(chain):
    """App step: esp_wifi_start (public API) -> _do_wifi_start: STA_START for the STA bit, then AP_START
    for the AP bit (WIFI_STATE_MODEL). Not initialised: 0x3001."""
    st = chain.wifi_state
    if not st["inited"]:
        return 0x3001
    if st["started"]:
        return 0
    st["started"] = True
    for bit, name in ((1, "STA_START"), (2, "AP_START")):
        if st["mode"] & bit:
            _post_wifi_event(chain, name)
    return 0


def wifi_stop(chain):
    """App step: esp_wifi_stop (public API) -> _do_wifi_stop: STA_STOP, then AP_STOP. A connected
    station's STA_DISCONNECTED (wifi_station_stop) is not modelled yet: with a connection it is unmodelled."""
    st = chain.wifi_state
    if not st["inited"]:
        return 0x3001
    if not st["started"]:
        return 0
    if chain.scan["active"]:
        chain.fault = "unmodelled: esp_wifi_stop during an active scan"
        return None
    st["started"] = False
    for bit, name in ((1, "STA_STOP"), (2, "AP_STOP")):
        if st["mode"] & bit:
            _post_wifi_event(chain, name)
    return 0


DISCONNECT_REASON_MODEL = (
    "WIFI_EVENT_STA_DISCONNECTED for a peer-chosen code (P4; coordinator 2026-12-19, option 1; corrected after review "
    "44). net80211 passes a received deauthentication or disassociation reason (sta_recv_mgmt +0x836, states 5 and "
    "2..3) and a failed association response's non-zero status (sta_recv_assoc +0x202, state 3) to "
    "ieee80211_sta_new_state as (code << 8 | subtype). The outcome is read from mesh_disconnect_reasons.json, "
    "generated by reason_sweep.py, which runs that function alone, with mesh on as in every libmesh chain, over every "
    "16-bit code in every context: root (g_mesh_is_root), next_ap (further AP candidates, g_cnxMgr+0xfde), send "
    "(ieee80211_send_mgmt's result) and pending (a deferred event already waiting). Only the code's low byte "
    "matters. An outcome is the events posted now in order (a pending event first), an event deferred when "
    "ieee80211_send_mgmt returns 0 (the deauthentication was queued; posted later by the TX-done callback "
    "ieee80211_sta_tx_disconnect_cb, wifi_station_stop or the next new_state(INIT)) and posted at once when it fails "
    "(returns 1, +0x9c), and whether "
    "new_state went to the next AP candidate (no event). The rig's assumptions and its robustness knobs are stated "
    "with the table.")
DISCONNECT_FRAMES = {"disassoc": (2, 3, 5), "deauth": (2, 3, 5), "assoc_resp": (3,)}
DISCONNECT_CONTEXT = ("next_ap", "pending", "root", "send")
_REASONS = {}


def _decode_outcome(text):
    head, _, rest = text.partition("|")
    posts = [] if head == "-" else [p if p == "stale" else int(p) for p in head.split("+")]
    flags = rest.split("|") if rest else []
    deferred = next((int(f[1:]) for f in flags if f.startswith("d")), None)
    return {"posts": posts, "deferred": deferred, "next_ap": "next_ap" in flags}


def disconnect_outcome(context, old_state, frame, code, mesh_on=True, bss_node=True):
    """DISCONNECT_REASON_MODEL: {"posts": [...], "deferred": reason or None, "next_ap": bool} for CONTEXT, a dict
    of DISCONNECT_CONTEXT flags (0/1). Raises ValueError for a case net80211 does not pass to new_state, and for a
    state the table does not cover (review 48): mesh off (g_ic+116 = 0) or no BSS node (sta+228 NULL: codes 0 and
    39 then post at once whatever send returns). The caller passes MESH_ON and BSS_NODE from its state.
    For P4: a deferred event's fields are snapshots taken at new_state time (ssid g_wifi_nvs+8, ssid_len
    g_wifi_nvs+4, bssid sta+156, rssi node+164 or -128 with no node), not values read when it is posted."""
    if not mesh_on:
        raise ValueError("the disconnect table is swept with mesh on; mesh off is not modelled")
    if not bss_node:
        raise ValueError("the disconnect table assumes a BSS node (sta+228 non-NULL); no node is not modelled")
    if old_state not in DISCONNECT_FRAMES.get(frame, ()):
        raise ValueError(f"net80211 does not pass a {frame} code in station state {old_state}")
    if not 0 <= code <= 0xFFFF or (frame == "assoc_resp" and code == 0):
        raise ValueError(f"code {code:#x} out of range for {frame}")
    if set(context) != set(DISCONNECT_CONTEXT) or any(v not in (0, 1) for v in context.values()):
        raise ValueError(f"context needs {DISCONNECT_CONTEXT}, each 0 or 1")
    if not _REASONS:
        _REASONS.update(json.loads((HERE / "mesh_disconnect_reasons.json").read_text()))
    key = ",".join(f"{k}={context[k]}" for k in sorted(context))
    row = _REASONS["rows"][_REASONS["index"][key][str(old_state)][frame]]
    return _decode_outcome(row[code & 0xFF])


AP_STA_MODEL = (
    "A peer station joining or leaving the AP interface. libnet80211 posts WIFI_EVENT_AP_STACONNECTED (14) from "
    "cnx_node_join (+0x1a6..0x1c6, 8 bytes {mac, aid, is_mesh_child}) and AP_STADISCONNECTED (15) from "
    "cnx_node_leave (+0x14c..0x1b2, 10 bytes {.., uint16 reason}). aid, is_mesh_child, the station table and the "
    "station limit come from association, which P4 models; until then an AP station event ends the chain as "
    "unmodelled (review 42 2.3) and posts nothing. So no station is ever joined, and an AP stop has no "
    "AP_STADISCONNECTED to post first (wifi_softap_stop +0x15a..0x1a6, review 42 W1).")


def ap_sta_event(chain, connected, mac, aid, is_mesh_child, reason=0):
    """AP_STA_MODEL: not modelled before P4; the chain ends ("fault") and nothing is posted."""
    chain.fault = "unmodelled: AP station join/leave (association state, P4)"
    return "fault"


def g_mesh_send_event(chain, a):
    """esp_mesh_send_event_internal(id, data, size) (ESP-IDF esp_wifi/src/mesh_event.c:22):
    esp_event_post(MESH_EVENT, id, data, size, 0). MESH_EVENT is defined there (ESP_EVENT_DEFINE_BASE),
    a distinct non-NULL base; no handler is registered for it in a mesh-only chain."""
    base = getattr(chain, "mesh_event_base", None)
    if base is None:
        base = chain.alloc(len("MESH_EVENT") + 1, internal=True)
        chain.mu.mem_write(base, b"MESH_EVENT\0")
        chain.mesh_event_base = base
    post_event(chain, base, a[0], a[1], a[2], 0)
    return None


MODELS["esp_mesh_send_event_internal"] = ("EVENT_LOOP_MODEL: ESP-IDF mesh_event.c esp_mesh_send_event_internal = "
                                          "esp_event_post(MESH_EVENT, id, data, size, 0)", g_mesh_send_event)


def g_mesh_event_post(chain, a):
    base = int.from_bytes(bytes(chain.mu.mem_read(chain.img.symbols["WIFI_MESH_EVENT"], 4)), "little")
    post_event(chain, base, a[0], a[1], a[2], PORT_MAX_DELAY)
    return None   # post_event set a0 (or switched tasks)


def scan_done_data(chain, status):
    """wifi_event_sta_scan_done_t as scan_done posts it (+0x24a..0x266): {u32 status, u8 number = scannum,
    u8 scan_id = this scan's id} (review 41)."""
    import struct
    return struct.pack("<IBB", status, chain.scan["scannum"] & 0xFF, chain.scan["scan_id"] & 0xFF)


def scan_done(chain, status=0):
    """WIFI_EVENT_SCAN_DONE (id 1) for the scan libmesh started: the scan ends and the default event loop
    (its own task, EVENT_TASK_PRIO) runs every handler registered for (WIFI_EVENT, 1 or ESP_EVENT_ANY_ID)
    with wifi_event_sta_scan_done_t {status, number, scan_id} (esp_wifi_types_generic.h)."""
    import struct
    if not chain.scan["active"]:
        raise ValueError("scan done without an active scan")
    chain.scan["active"] = False
    chain.models["scan_done_event"] += 1
    base = int.from_bytes(bytes(chain.mu.mem_read(chain.img.symbols["WIFI_EVENT"], 4)), "little")
    data = chain.alloc(8, internal=True)
    chain.mu.mem_write(data, scan_done_data(chain, status))
    # net80211 posts it from its own task (the Wi-Fi task): a post on the default loop. This post is
    # made from outside emulation and so bypasses the queue bound; until it is routed through a
    # Wi-Fi-task post, it is allowed only on an empty queue (coordinator 2026-12-19), else unmodelled.
    if chain.evq:
        chain.fault = f"unmodelled: scan_done posted with {len(chain.evq)} event(s) queued (bound bypass)"
        return [], "fault"
    n0 = len(chain.events)
    chain.evq.append((base, 1, bytes(chain.mu.mem_read(data, 8))))
    chain.sched.make_ready(chain.event_task) if chain.event_task.state == "blocked" else None
    outcome = chain.quiesce()
    return [e for e in chain.events[n0:] if e[0] == "event"], outcome


def mesh_cfg(chain):
    """An ordinary mesh_cfg_t (esp_mesh.h; mip_t packed): channel 0, allow_channel_switch 1,
    mesh_id 2..7, router 8 (ssid 32, ssid_len 1, bssid 6, password 64, allow_router_switch 1),
    mesh_ap 112 (password 64, max_connection 1, nonmesh_max_connection 1), crypto_funcs 180."""
    cfg = bytearray(184)
    cfg[0] = 6
    cfg[2:8] = bytes([0x02, 0x11, 0x22, 0x33, 0x44, 0x55])
    cfg[8:14], cfg[40] = b"router", 6
    cfg[112:120], cfg[176], cfg[177] = b"12345678", 6, 0
    crypto = chain.alloc(16, internal=True)   # a stand-in for g_wifi_default_mesh_crypto_funcs (later phase: modelled)
    cfg[180:184] = crypto.to_bytes(4, "little")
    p = chain.alloc(len(cfg), internal=True)
    chain.mu.mem_write(p, bytes(cfg))
    return p


def smoke(work):
    img = Image(work)
    c = Chain(img)
    out = {}
    for fn, args in (("esp_mesh_init", ()), ("esp_mesh_set_config", (mesh_cfg(c),)), ("esp_mesh_start", ())):
        result, outcome = c.call(fn, args)
        out[fn] = {"result": result, "outcome": outcome, "fault": c.fault}
        if c.fault:
            break
    out["quiesce"] = c.quiesce()
    # a plain beacon that passes retail's drop gates: an SSID, Supported Rates, and an Espressif type-7 vendor IE
    # (which reaches check_vnd_ie: g_ic+680, LR mode, is 0)
    out["beacon"] = beacon(c, bytes([0x02, 0, 0, 0, 0, 0x01]), [(0, b"other"), (1, bytes([0x82, 0x84, 0x8B, 0x96])),
                                                                (221, bytes([0x18, 0xFE, 0x34, 0x07, 1, 2, 3, 4]))], -60)
    out["fault_after_beacon"] = c.fault
    out["quiesce_after_beacon"] = c.quiesce()
    out["scan_entries"] = len(c.scan["aps"])
    out["handlers"] = [(h["base"], h["id"], img.where(h["handler"])) for h in c.handlers]
    out["scan_done"] = scan_done(c)
    out["fault_after_scan_done"] = c.fault
    out["quiesce_after_scan_done"] = c.quiesce()
    out["tasks"] = [(t.name, t.prio, t.state, t.waiting[0] if t.waiting else None) for t in c.sched.tasks]
    out["events"] = c.events[:60]
    out["models"] = dict(c.models)
    out["outside_calls"] = dict(c.calls)
    out["unresolved_data"] = [d for d in img.data if d not in img.data_init and d != "g_osi_funcs_p"]
    # outside data libmesh names whose initial value holds a pointer (a relocation): each needs a model
    out["relocated_data"] = sorted(d for d in img.data if d in img.data_relocated)
    out["guards"] = sorted(c.guards)
    # the guard in action: a read through g_wifi_nvs's guard pointer ends as unmodelled, not as NULL
    probe = Chain(img)
    if "g_wifi_nvs" in probe.guards:
        stub = probe.alloc(8)
        # lw a0,0(a0); ret  -- a two-instruction reader, called with g_wifi_nvs's value
        probe.mu.mem_write(stub, (0x00052503).to_bytes(4, "little") + (0x00008067).to_bytes(4, "little"))
        nvs = int.from_bytes(bytes(probe.mu.mem_read(img.symbols["g_wifi_nvs"], 4)), "little")
        probe.call(stub, (nvs,))
        out["guard_probe"] = probe.fault
    # the event loop's bound: a 33rd portMAX_DELAY post blocks the poster until the loop takes an event
    q = Chain(img)
    q.evq = [(0x1234, 7, b"")] * EVENT_QUEUE_SIZE          # a full queue of events nobody handles
    q.sched.make_ready(q.event_task)
    slot = int.from_bytes(bytes(q.mu.mem_read(img.symbols["g_osi_table"] + 4 * img.slots.index("_event_post"), 4)), "little")
    code = q.alloc(24, internal=True)       # addi sp,-16; sw ra,12(sp); jalr t0; lw ra,12(sp); addi sp,16; ret
    for k, w in enumerate((0xFF010113, 0x00112623, 0x000280E7, 0x00C12083, 0x01010113, 0x00008067)):
        q.mu.mem_write(code + 4 * k, w.to_bytes(4, "little"))
    from unicorn.riscv_const import UC_RISCV_REG_T0
    q.mu.reg_write(UC_RISCV_REG_T0, slot)
    # posted from the Wi-Fi task (23), which outranks the loop task (20): it finds the queue full
    q_result, q_outcome = q.call(code, (0x1234, 7, 0, 0, PORT_MAX_DELAY), caller=q.wifi)
    q_left_at_return = len(q.evq)
    q_quiesce = q.quiesce()
    # the scan_done bypass guard: a non-empty queue ends the chain as unmodelled
    g = Chain(img)
    g.scan["active"] = True
    g.evq = [(0x1234, 7, b"")]
    out["scan_done_guard"] = (scan_done(g)[1], g.fault)
    # another legal order: esp_mesh_init and set_config before esp_wifi_start (Wi-Fi inited, not started)
    alt = Chain(img, wifi={"inited": True, "started": False, "mode": 0})
    alt_out = {}
    for fn, args in (("esp_mesh_init", ()), ("esp_mesh_set_config", (mesh_cfg(alt),)), ("esp_mesh_start", ())):
        r, outcome = alt.call(fn, args)
        alt_out[fn] = (r, outcome, alt.fault)
        if alt.fault:
            break
    alt_out["wifi_start"] = wifi_start(alt)
    alt_out["quiesce"] = alt.quiesce()
    alt_out["fault"] = alt.fault
    out["alt_order"] = alt_out
    # AP_STA events (AP_STA_MODEL): not modelled before P4's association; with the AP up and libmesh's
    # handler registered, a station join still ends the chain and posts nothing
    ap = Chain(img, wifi={"inited": True, "started": True, "mode": 3})
    ap.handlers.append({"base": int.from_bytes(bytes(ap.mu.mem_read(img.symbols["WIFI_EVENT"], 4)), "little"),
                        "id": 0xFFFFFFFF, "handler": img.symbols["mesh_wifi_event_cb"], "arg": 0})
    n0 = len(ap.events)
    out["ap_sta_up"] = (ap_sta_event(ap, True, bytes([2, 0, 0, 0, 0, 9]), 1, True), ap.fault,
                        [e for e in ap.events[n0:] if e[0] == "event"], len(ap.evq))
    # review 48 M4: a poster below the loop task (the app, 1) finds the queue full while the loop task waits on
    # something else (a stand-in for a handler's wait) and blocks; the loop then drains the queue (waking the app,
    # which it outranks), blocks on the empty queue, and the app's retry queues its item and readies the loop,
    # which outranks the app and takes the item before the post returns
    q2 = Chain(img)
    q2.evq = [(0x1234, 7, b"")] * EVENT_QUEUE_SIZE
    q2.event_task.state, q2.event_task.waiting = "blocked", ("probe", None, None)
    code2 = q2.alloc(24, internal=True)
    for k, w in enumerate((0xFF010113, 0x00112623, 0x000280E7, 0x00C12083, 0x01010113, 0x00008067)):
        q2.mu.mem_write(code2 + 4 * k, w.to_bytes(4, "little"))
    q2.mu.reg_write(UC_RISCV_REG_T0, slot)
    o2_first = q2.call(code2, (0x1234, 8, 0, 0, PORT_MAX_DELAY), caller=q2.app)[1]
    blocked_first = any(e[:3] == ("block", "app", "evq") for e in q2.events)
    q2.event_task.waiting = None
    q2.sched.make_ready(q2.event_task)
    q2.app.state = "blocked"                   # call() marks its caller blocked on return; it still waits on evq
    o2 = q2.run()
    r2 = q2.app_result
    kinds = [e[0] for e in q2.events]
    out["queue_probe_low"] = {"first": o2_first, "blocked_first": blocked_first, "result": r2, "outcome": o2, "left_at_return": len(q2.evq), "fault": q2.fault,
                              "taken": kinds.count("event"),
                              # the loop takes the app's item before the app's post returns
                              "taken_before_return": max(i for i, k in enumerate(kinds) if k == "event")
                              < kinds.index("returned")}
    # review 48 M7, M8, M10, M11: the mesh-SSID override through beacon(), during MNWK's scan
    o = Chain(img)
    for fn, args in (("esp_mesh_init", ()), ("esp_mesh_set_config", (mesh_cfg(o),)), ("esp_mesh_start", ())):
        o.call(fn, args)
    o.quiesce()
    rates = (1, bytes([0x82, 0x84, 0x8B, 0x96]))

    def ovr(ssid, past=False):
        # esp_mesh_check_vnd_ie: unencrypted (ie[6] bit 0 = 0), length > 9, and a CRC trailer (the IE's last 4
        # bytes) equal to crc32_le over ie+7..: crc32_le is a stub returning 0 here, so the trailer is 0 (BEACON_MODEL)
        n = len(ssid) + 4 + 1 if past else len(ssid)       # PAST: the length byte reaches one byte beyond the IE
        return (221, bytes([0x18, 0xFE, 0x34, 0x06, 0x00, 0x00, n]) + ssid + bytes(4))
    probe = {"scan_active": o.scan["active"]}
    for k, (label, ies) in enumerate((("override_wins", [(0, b"plain"), rates, ovr(b"meshnet")]),
                                      ("hidden_override", [(0, b"plain"), rates, ovr(bytes(4))]),
                                      ("override_past_ie", [(0, b"plain"), rates, ovr(b"abc", past=True)]),
                                      ("override_too_long", [(0, b"short"), rates, ovr(b"x" * 33)]))):
        try:
            r = beacon(o, bytes([0x02, 0, 0, 0, 0x7E, k + 1]), ies, -50)
            entry = next((e for e in o.scan["aps"] if e["bssid"][-1] == k + 1), None)
            probe[label] = {"dropped": r.get("dropped"), "classified": len(r["classified"]),
                            "ssid": entry["ssid"].decode("latin1") if entry else None}
        except ValueError as exc:
            probe[label] = {"refused": str(exc)}
    probe["fault"] = o.fault
    out["override_probe"] = probe
    out["queue_probe"] = {"result": q_result, "outcome": q_outcome, "blocked": any(e[:3] == ("block", "wifi", "evq") for e in q.events),
                          "left_at_return": q_left_at_return, "quiesce": q_quiesce, "left": len(q.evq), "fault": q.fault}
    word = lambda sym, n=4: int.from_bytes(bytes(c.mu.mem_read(img.symbols[sym], n)), "little")
    out["globals"] = {"g_mesh_is_started": word("g_mesh_is_started", 1), "g_mesh_is_root": word("g_mesh_is_root", 1),
                      "esp_mesh_appie_set": bool(word("esp_mesh_appie")), "g_log_level": word("g_log_level")}
    return out


def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=("smoke",))
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as work:
        print(json.dumps(smoke(work), indent=1, default=str))


if __name__ == "__main__":
    main()
