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
SENTINEL = 0x8000           # return address of a step's call: reaching it ends the call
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
TRAMPOLINE = 0x8010           # return address of a modelled nested call into real code
WIFI_TASK_PRIO = 23           # libpp pp_create_task: configMAX_PRIORITIES (25) - 2

# ---- models of outside functions: (citation, fn(harness, args) -> result) -------------------------
# A function with no model returns 0. Every model used by a chain is recorded with it.
MODELS = {
    "chm_check_channel_is_valid": (
        "ESP-IDF esp_wifi_types.h / esp_wifi_set_country: the default country (CN, channels 1-13); "
        "a non-zero result means the channel is valid",
        lambda h, a: 1 if 1 <= a[0] <= 13 else 0),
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
        return f"{best[0]}+{best[1]:#x}" if best else hex(pc)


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


class Chain:
    """One harness run: image + OS model + scheduler + steps."""

    def __init__(self, image):
        from unicorn import Uc, UC_ARCH_RISCV, UC_MODE_RISCV32, UC_HOOK_CODE, UC_HOOK_MEM_INVALID
        self.img = image
        self.mu = Uc(UC_ARCH_RISCV, UC_MODE_RISCV32)
        self.mu.mem_map(0, 0x1000000)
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
        self.scan = {"active": False, "aps": [], "sorted": None, "cursor": 0, "channel": 6}
        self.wifi_state = {"inited": True, "started": True}   # stopping Wi-Fi is a step choice
        self.handlers = []
        # g_wifi_global_lock (C3 ROM data, esp32c3.rom.ld): the Wi-Fi global mutex libnet80211 locks
        # around its API. Its writer is not in the pinned archives (ROM or Wi-Fi init); after
        # esp_wifi_init it holds a valid mutex, which is this model (a pre-init variant leaves it 0).
        if "g_wifi_global_lock" in image.symbols:
            h = self.new_handle()
            self.sems[h] = {"max": 1, "count": 1, "mutex": True, "owner": None, "recursive": True, "depth": 0}
            self.mu.mem_write(image.symbols["g_wifi_global_lock"], h.to_bytes(4, "little"))
            self.models["g_wifi_global_lock"] += 1
        # Event bases: ESP_EVENT_DEFINE_BASE(X) makes X a const char * pointing at the string "X" (esp_event_base.h).
        # NULL is ESP_EVENT_ANY_BASE, so an unresolved base must not stay 0 (DATA_MODELS "event bases").
        for base in ("WIFI_EVENT", "WIFI_MESH_EVENT", "IP_EVENT"):
            if base in image.symbols:
                p = self.alloc(len(base) + 1)
                self.mu.mem_write(p, base.encode() + b"\0")
                self.mu.mem_write(image.symbols[base], p.to_bytes(4, "little"))
                self.models["event bases"] += 1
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
        self.event_task = ev
        self.sched.add(ev)
        ev.state = "blocked"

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
            self.set_a0(model[1](self, [self.reg(i) for i in range(8)]) if model else 0)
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
        if not all(a[:nargs]):
            self.fault = f"unmodelled: {name} with a NULL argument"
            self.mu.emu_stop()
            return
        self.running.nested.append((name, self._ra()))   # per task: a nested call may block and switch
        for i, v in enumerate(argmap(a)):
            self.mu.reg_write(UC_RISCV_REG_A0 + i, v)
        self.mu.reg_write(UC_RISCV_REG_RA, TRAMPOLINE)
        self.mu.reg_write(UC_RISCV_REG_PC, self.img.symbols[target])

    def _nested_return(self):
        from unicorn.riscv_const import UC_RISCV_REG_RA, UC_RISCV_REG_PC
        name, ra = self.running.nested.pop()
        self.events.append(("nested", name, self.reg(0)))
        # the handler's result is the call's result (init: then esf_buf_setup_for_mesh, a stub)
        self.mu.reg_write(UC_RISCV_REG_RA, ra)
        self.mu.reg_write(UC_RISCV_REG_PC, ra)

    # ---- memory
    def alloc(self, n):
        if self.alloc_fail:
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
        t = self.running
        t.waiting = waiting
        t.state = "blocked"
        t.wake_value = None
        self.events.append(("block", t.name, waiting[0], self.img.where(self._ra())))
        self._save_and_switch(t)

    def _wake(self, task, result, own_result):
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
        t.state = "done" if t is not self.caller else "ready"
        if t is self.caller:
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
        ready. Returns 'app', 'idle', 'fault' or 'budget'."""
        from unicorn import UcError
        from unicorn.riscv_const import UC_RISCV_REG_A0, UC_RISCV_REG_PC
        while True:
            t = self.sched.pick()
            if t is None:
                return "idle"
            if t is self.caller and self.app_returned:
                return "app"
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
    "Beacon received while not connected (coordinator 2026-12-19, option b; connected deferred). libnet80211 "
    "ieee80211_parse_beacon walks the IEs after the 36-byte header and fixed fields: an IE is used only while "
    "more than one byte remains and len + 1 < remaining (+0x10a, +0x14e; otherwise the walk stops). For a "
    "vendor IE (221): bytes 2..5 = 18 fe 34 07 is recorded as Espressif type 7 and skipped (+0x368..0x3ae); "
    "otherwise, with g_ic+116 set (mesh on: ieee80211_mesh_quick_init stores it), esp_mesh_quick_funcs+8 "
    "check_vnd_ie(ie, frame+10) runs, a non-zero result skips the IE (+0x344..0x352), and else the classifiers "
    "run in order, the first match storing its field: +76 assoc -> +84, +84 ssid -> +36 (ie+7), +88 announce, "
    "+92 yield, +96 fixed, +100 gone -> +88..+100, +80 ext_assoc -> +104 (+0x354..0x406). sta_recv_mgmt then, "
    "with g_ic+116 set and ieee80211_sta_is_connected() 0 (+0x41e..0x438), calls esp_mesh_quick_funcs+0 "
    "(a0 0, a1 frame+10 (params+0, the transmitter address), a2 0, a3 the frame's RSSI (sta_recv_mgmt's a3), "
    "a4 {params+84, params+104}, a5 {params+88, +92, +96, +100}) (+0x462..0x48a). The harness builds only "
    "well-formed frames (every IE inside the frame), so the walk never stops early; IEs the walk would not "
    "reach are never generated, and fields their classifiers would fill stay 0.")
CLASSIFIERS = ((76, 84, 0), (84, 36, 7), (88, 88, 0), (92, 92, 0), (96, 96, 0), (100, 100, 0), (80, 104, 0),
               (104, 108, 0))   # the last: is_esp_mesh_ps -> params+108 (ieee80211_parse_beacon +0x408)


def beacon(chain, transmitter, ies, rssi):
    """Deliver one beacon (BEACON_MODEL) on the Wi-Fi task. IES: [(element id, bytes)], each at most
    255 bytes. Returns a dict of what happened (calls made through esp_mesh_quick_funcs)."""
    import struct
    for eid, body in ies:
        if not (0 <= eid <= 255 and len(body) <= 255):
            raise ValueError("malformed IE: the harness only builds well-formed frames")
    frame = bytearray(b"\x80\x00\x00\x00" + b"\xff" * 6 + bytes(transmitter) + bytes(transmitter) + b"\x00\x00")
    frame += bytes(8) + struct.pack("<HH", 100, 0x0001)          # timestamp, interval, capability
    offsets = []
    for eid, body in ies:
        offsets.append(len(frame))
        frame += bytes([eid, len(body)]) + bytes(body)
    buf = chain.alloc(len(frame))
    chain.mu.mem_write(buf, bytes(frame))
    chain.models["beacon_rx"] += 1
    g_ic = chain.img.symbols["g_ic"]
    word = lambda a: int.from_bytes(bytes(chain.mu.mem_read(a, 4)), "little")
    table = chain.img.symbols["esp_mesh_quick_funcs"]
    out = {"mesh_on": bool(word(g_ic + 116)), "classified": [], "parse_beacon": None}
    if not out["mesh_on"]:
        return out                                     # net80211 makes no libmesh call
    params = {84: 0, 104: 0, 88: 0, 92: 0, 96: 0, 100: 0, 36: 0}
    for (eid, body), off in zip(ies, offsets):
        if eid != 221:
            continue
        ie = buf + off
        if len(body) > 3 and bytes(body[0:4]) == bytes([0x18, 0xFE, 0x34, 0x07]):
            continue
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
    if chain.scan["active"]:
        scan_entry(chain, buf, len(frame), transmitter, ies, params, rssi)
    a4, a5 = chain.alloc(8), chain.alloc(16)
    chain.mu.mem_write(a4, struct.pack("<II", params[84], params[104]))
    chain.mu.mem_write(a5, struct.pack("<IIII", params[88], params[92], params[96], params[100]))
    r, outcome = chain.call(word(table + 0), (0, buf + 10, 0, rssi, a4, a5), caller=chain.wifi)
    out["parse_beacon"] = (r, outcome)
    return out


SCAN_MODEL = (
    "Scan list (getter-boundary models; coordinator 2026-12-19). A beacon delivered while the scan libmesh started "
    "(esp_wifi_scan_start) is active adds one AP entry, as libnet80211 scan_add_ssid does: bssid, ssid, primary "
    "channel, second, rssi, authmode; +52 = a 62-byte copy from params+84 (mesh assoc IE) when mesh is on, "
    "params+84 is set and (params+108 set) == (g_mesh_init_ps_type != 0); +56 = a 13-byte copy from params+104 "
    "when the +52 copy was made and params+104 is set. Under-approximations (fewer cases, never out of domain): one "
    "entry per BSSID per scan (repeats are not generated); primary = the step's channel, second 0, authmode open "
    "(no RSN/WPA/HT IEs are generated); the copied bytes must lie inside the frame. Getters: see GETTER_MODELS.")


def scan_entry(chain, buf, flen, bssid, ies, params, rssi):
    bssid = bytes(bssid)
    if any(e["bssid"] == bssid for e in chain.scan["aps"]):
        raise ValueError("one entry per BSSID per scan (SCAN_MODEL)")
    ssid = next((bytes(b) for i, b in ies if i == 0), b"")[:32]
    word = lambda a, n=4: int.from_bytes(bytes(chain.mu.mem_read(a, n)), "little")
    ps_type = word(chain.img.symbols["g_mesh_init_ps_type"])
    e = {"bssid": bssid, "ssid": ssid, "primary": chain.scan["channel"], "second": 0, "rssi": rssi & 0xFF,
         "authmode": 0, "ie52": None, "ie56": None}
    if params[84] and (bool(params[108]) == bool(ps_type)):
        if params[84] + 62 > buf + flen or (params[104] and params[104] + 13 > buf + flen):
            raise ValueError("copied IE bytes must lie inside the frame (SCAN_MODEL)")
        e["ie52"] = bytes(chain.mu.mem_read(params[84], 62))
        if params[104]:
            e["ie56"] = bytes(chain.mu.mem_read(params[104], 13))
    chain.scan["aps"].append(e)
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
    err = _wifi_err(chain)
    if err:
        return err
    if a[0]:
        chain.mu.mem_write(a[0], len(chain.scan["aps"]).to_bytes(2, "little"))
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
    e = chain.scan["aps"].pop(0)
    _fill(chain, a[0], e, a[1], a[2])
    return 0


def g_sort_ap_records(chain, a):
    aps = chain.scan["aps"]
    if not aps:
        return 0
    if chain.alloc_fail:
        return 257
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
    return 1    # the OSI mutex_unlock result (esp_adapter.c: xSemaphoreGiveRecursive -> pdTRUE)


def g_sort_get_cur_ap_info(chain, a):
    err = _wifi_err(chain)
    if err:
        return err
    if not a[1]:
        return 258
    arr = chain.scan["sorted"]
    if not arr:
        return 0xFFFFFFFF
    chain.mu.mem_write(a[1], _sizes(a[0], arr[chain.scan["cursor"]]).to_bytes(4, "little"))
    return 0


def g_scan_start(chain, a):
    err = _wifi_err(chain)
    if err:
        return err
    chain.scan.update(active=True, aps=[], sorted=None, cursor=0)
    return 0


def g_event_register(chain, a):
    # esp_event.h: registering the same handler to the same event again overwrites its argument and
    # keeps its position in the list
    for h in chain.handlers:
        if (h["base"], h["id"], h["handler"]) == (a[0], a[1] & 0xFFFFFFFF, a[2]):
            h["arg"] = a[3]
            return 0
    chain.handlers.append({"base": a[0], "id": a[1] & 0xFFFFFFFF, "handler": a[2], "arg": a[3]})
    return 0


def g_event_unregister(chain, a):
    chain.handlers[:] = [h for h in chain.handlers if (h["base"], h["id"], h["handler"]) != (a[0], a[1] & 0xFFFFFFFF, a[2])]
    return 0


GETTER_MODELS = (
    "libnet80211 ieee80211_api.o scan getters, modelled at their boundary from the retail code (see "
    "evidence/c3-snowball-08 README, P2): get_ap_num, get_cur_ap_info, get_cur_ap_record (pops), "
    "sort_ap_records (descending by mesh-IE key, stable), sort_get_cur_ap_record (advances; returns pdTRUE), "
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
})
EVENT_TASK_PRIO = 20   # esp_task.h ESP_TASKD_EVENT_PRIO = configMAX_PRIORITIES (25) - 5; default_event_loop.c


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
    data = chain.alloc(8)
    chain.mu.mem_write(data, struct.pack("<IBB", status, len(chain.scan["aps"]) & 0xFF, 0))
    ran = []
    for h in chain.handlers:
        if h["base"] == base and h["id"] in (1, 0xFFFFFFFF):
            r, outcome = chain.call(h["handler"], (h["arg"], base, 1, data), caller=chain.event_task)
            ran.append((chain.img.where(h["handler"]), outcome))
    return ran


def mesh_cfg(chain):
    """An ordinary mesh_cfg_t (esp_mesh.h; mip_t packed): channel 0, allow_channel_switch 1,
    mesh_id 2..7, router 8 (ssid 32, ssid_len 1, bssid 6, password 64, allow_router_switch 1),
    mesh_ap 112 (password 64, max_connection 1, nonmesh_max_connection 1), crypto_funcs 180."""
    cfg = bytearray(184)
    cfg[0] = 6
    cfg[2:8] = bytes([0x02, 0x11, 0x22, 0x33, 0x44, 0x55])
    cfg[8:14], cfg[40] = b"router", 6
    cfg[112:120], cfg[176], cfg[177] = b"12345678", 6, 0
    crypto = chain.alloc(16)   # a stand-in for g_wifi_default_mesh_crypto_funcs (later phase: modelled)
    cfg[180:184] = crypto.to_bytes(4, "little")
    p = chain.alloc(len(cfg))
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
    # a plain beacon from another device: an SSID IE, a non-mesh vendor IE and an Espressif type-7 IE
    out["beacon"] = beacon(c, bytes([0x02, 0, 0, 0, 0, 0x01]), [(0, b"other"), (221, bytes([0x00, 0x50, 0xF2, 0x02, 0, 1])),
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
