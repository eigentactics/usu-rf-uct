# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""libcoexist.a pilot (2026-12-04): FP-free bodies, smallest first.

Layout facts recovered from the S3 disassembly (offsets in bytes):
  coex_schm_env (64 bytes, coexist_scheme.o .data): +0 scheme pointer, +4 phase index (u8), +6/+8/+10
      status words (u16: bt, ble, wifi), +12 interval (u32), +16 mutex handle, +20 callback 1, +52 callback 0,
      +56 (u16), +58 flexible period (u8), +60 (u16).
  scheme: +0 phase count (u8), +1 period (u8), +2 phases, 4 bytes each.
  coex_env (16 bytes, coexist_core.o .dram1.1): +0 mutex handle, +4 status.
  coex_pti_tab (43 bytes), g_coex_param (5 words), the 42-byte event-to-timer table .rodata.CSWTCH$26.
  g_coa_funcs_p (ROM data) points to the OS adapter table: +0x04 yield from ISR, +0x10 take from ISR
      (handle, int *woken), +0x18 take (handle, ticks), +0x1c give (handle), +0x20 in-ISR query.
  Coexistence timers: register 0x600350a8 + 8 * index (control) and +4 (target); 0x60035000 is the timer.

Smoke sources under ../candidates/ are COORDINATOR-AUTHORED (Claude, written from the S3 disassembly
to exercise the harness); they are not worker submissions.
"""
import itertools

from . import fn, ptr, u8, u16, u32
from ..layout import HERE

ARCHIVE = "libcoexist.a"
TABLES = {"g_coa_funcs_p": dict(slots=32, prefix="coa_slot")}
DATA_SIZES = {"g_coa_funcs_p": 16}
CALLEES = {
    "coex_core_timer_idx_get": "i", "coex_hw_timer_disable": "i", "coex_hw_timer_enable": "i", "coex_hw_timer_set": "iiiii",
    "coex_schm_status_bitmap_get": "", "coex_core_status_get": "", "coex_schm_lock": "", "coex_schm_unlock": "",
    "coex_schm_status_bit_set": "ii", "coex_schm_status_bit_clear": "ii",
    "coa_slot_0x4": "", "coa_slot_0x10": "ip4", "coa_slot_0x18": "ii", "coa_slot_0x1c": "i", "coa_slot_0x20": "",
}
# What the stubbed callees really return.  A case that answers with anything else is beyond the domain.
DOMAIN_LIMITS = {
    "lock_result": "coex_schm_lock and coex_core_lock return 0, -1 or 0x103; their retail bodies return nothing else.",
    "loop_allowed_boolean": "coex_schm_is_loop_allowed returns 0 or 1; its retail body ends in extui a2, a2, 0, 1.",
    "timer_index": "coex_core_timer_idx_get returns 0..255: a byte of its table, or 255.",
    "status_bitmap": "coex_schm_status_bitmap_get returns 0..31: five flag bits.",
    "adapter_boolean": "The OS adapter's in-ISR query and its semaphore take and give calls (task and ISR forms) return 0 or 1, "
                       "as ESP-IDF v6.1.1 components/esp_coex/esp32s3/esp_coex_adapter.c implements them (read from that source, not measured).",
}
_LOCK, _BOOL = ("lock_result", (0, 0xFFFFFFFF, 0x103)), ("adapter_boolean", (0, 1))
RETURN_DOMAINS = {
    "coex_schm_lock": _LOCK, "coex_core_lock": _LOCK, "coex_schm_is_loop_allowed": ("loop_allowed_boolean", (0, 1)),
    "coex_core_timer_idx_get": ("timer_index", range(256)), "coex_schm_status_bitmap_get": ("status_bitmap", range(32)),
    "coa_slot_0x10": _BOOL, "coa_slot_0x14": _BOOL, "coa_slot_0x18": _BOOL, "coa_slot_0x1c": _BOOL, "coa_slot_0x20": _BOOL,
}
SMOKE = HERE / "candidates"
TIMER0 = 0x600350A8
DECL_SCHM = ("extern uint8_t coex_schm_env[64];   /* layout: see the offsets used in the disassembly */\n"
             "extern int coex_schm_lock(void);    /* 0 on success */\n"
             "extern int coex_schm_unlock(void);")
DECL_COA = "extern void **g_coa_funcs_p;   /* OS adapter table: g_coa_funcs_p[offset / 4] is a function pointer */"


def version_cases():
    out = [dict(args=(0,), note="NULL: the error return")]
    out += [dict(args=(ptr(0x40 + i),), seed=i) for i in range(4)]
    return out


def timer_idx_cases():
    events = list(range(0, 46)) + [0xFF, 0x100, 0x101, 0x12A, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF]
    return [dict(args=(event,)) for event in events]


def pti_get_cases():
    table = bytes((7 * i + 3) & 0xFF for i in range(43))
    out = [dict(args=(5, 0), note="NULL out pointer")]
    for event in (0, 1, 2, 20, 41, 42):
        out.append(dict(args=(event, ptr(0x80))))
        out.append(dict(args=(event, ptr(0x91)), memory={"coex_pti_tab": table}, seed=event + 3))
    return out


def pti_set_cases():
    pairs = [(0, 0), (42, 15), (43, 0), (42, 16), (5, 0x10F), (5, 0x110), (0xFFFFFFFF, 1), (10, 7), (42, 0), (1, 15),
             (41, 0xFF), (44, 3), (0x80000000, 0), (20, 0x100), (0, 16), (42, 0x1F)]
    return [dict(args=pair, seed=i) for i, pair in enumerate(pairs)]


def duration_cases():
    words = b"".join(u32(0x11110000 * (i + 1) + 0x101 * i) for i in range(5))
    out = [dict(args=(4, 0), note="NULL out pointer"), dict(args=(77, 0))]
    for event in (4, 7, 9, 39, 40, 0, 3, 5, 6, 8, 10, 38, 41, 0x104, 0xFFFFFFFF, 0x80000004):
        out.append(dict(args=(event, ptr(0x60)), memory={"g_coex_param": words}))
    out += [dict(args=(event, ptr(0x64)), seed=9) for event in (4, 7, 9, 39, 40)]     # the retail defaults
    return out


def status_fields(e6, e8, e10, e56, e60):
    return {"coex_schm_env+6": u16(e6), "coex_schm_env+8": u16(e8), "coex_schm_env+10": u16(e10),
            "coex_schm_env+56": u16(e56), "coex_schm_env+60": u16(e60)}


def loop_allowed_cases():
    out = []
    for bits in itertools.product((0, 1), repeat=5):
        values = [bit * value for bit, value in zip(bits, (0x0100, 0x8000, 0x0001, 0x0200, 0x0040))]
        out.append(dict(memory=status_fields(*values)))
    out.append(dict(memory=status_fields(1, 1, 1, 1, 1)))
    out.append(dict(memory=status_fields(0xFFFF, 0, 0, 0, 0)))
    return out


def timer_set_cases():
    out = []
    rows = [(0, 0, 0, 0, 0), (1, 1, 5, 100, 0x123456), (2, 0x100, 0xF, 0xFFFFFFFF, 0xFF123456), (3, 0xFF, 0x1F, 7, 0xFFFFFF),
            (0x103, 0, 0x105, 0x80000000, 1), (0, 2, 0xF0, 1, 0x1000000), (1, 0, 8, 0x1234, 0xABCDEF), (5, 1, 3, 9, 0x00FF00)]
    for i, row in enumerate(rows):
        for fill in (None, 0, 0xFFFFFFFF):
            case = dict(args=row, reads={0x60035000: ("TICK", 0x1000 * (i + 1), 7)}, seed=i)
            if fill is not None:
                case["mmio"] = fill
            out.append(case)
    return out


def timer_bit_cases():
    out = []
    for i, index in enumerate((0, 1, 2, 3, 5, 0xFF, 0x103)):
        out.append(dict(args=(index,), seed=i))
        out.append(dict(args=(index,), mmio=0))
        out.append(dict(args=(index,), mmio=0xFFFFFFFF))
    return out


def mmio_cases(*argument_rows):
    out = []
    for i, row in enumerate(argument_rows or ((),)):
        out += [dict(args=row, seed=i), dict(args=row, mmio=0), dict(args=row, mmio=0xFFFFFFFF), dict(args=row, mmio=0xA5A5C3C3)]
    return out


def clr_pti_cases():
    out = mmio_cases()
    # A register need not read back what was written: here every read returns its own word, so each
    # of the four read-modify-write steps is seen on its own (kills the -16 -> -32 mask mutant, which
    # a memory-backed register hides because the previous step already cleared bit 4).
    out.append(dict(reads={0x60035120: [0xFFFFFFFF]}, note="the register reads all-ones whatever was written"))
    out.append(dict(reads={0x60035120: [0x12345678, 0xFFFFFFFF, 0x0F0F0F0F, 0xFFFF0FF0, 0x55555555]}))
    return out


def release_cases():
    out = []
    for i, index in enumerate((255, 0, 3, 5, 0x1FF, 0xFFFFFFFF, 0x100FF)):
        out.append(dict(args=(0x1000 * (i + 1) | 0x80, 20 + i), returns={"coex_core_timer_idx_get": index}))
    out.append(dict(args=(9, 1)))
    return out


# coexist_core.o .dram1.2: the initial contents of coex_pti_tab (a test compares this with the pinned member)
RETAIL_PTI = bytes((14, 10, 12, 12, 14, 1, 1, 1, 1, 10, 4, 3, 2, 1, 1, 1, 8, 10, 8, 8, 10, 8, 10, 8, 8, 10, 10, 10, 10, 8, 8, 8, 8, 3, 3, 3,
                    15, 14, 8, 14, 14, 15, 15))


def request_cases():
    table = bytes((11 * i + 5) & 0xFF for i in range(43))
    out = []
    for i, index in enumerate((255, 0, 3, 5, 0x1FF, 0xFFFFFFFF)):
        for event in (0, 7, 42):
            out.append(dict(args=(0x100 * i + 0x1F0 + event, event, 0x1000 + i, 0xA0000000 | event),
                            returns={"coex_core_timer_idx_get": index}, memory={"coex_pti_tab": table}))
    out.append(dict(args=(1, 2, 3, 4)))
    # Round 9: a second value for each table byte the body loads after coex_core_timer_idx_get.  RETAIL_PTI is the
    # table the firmware starts with; every byte is 0..15, the only values coex_core_pti_set stores (it refuses 16
    # and above at 0xd).
    for i, event in enumerate((0, 7, 42)):
        out.append(dict(args=(0x7F0 + event, event, 0x2000 + i, 0xB0000000 | event),
                        returns={"coex_core_timer_idx_get": 3}, memory={"coex_pti_tab": RETAIL_PTI},
                        note="the table the retail image starts with"))
    return out


def status_get_cases():
    out = []
    for mask, bitmap in ((0xFF, 0xFF), (0, 1), (0x0F, 0xF0), (0x0F, 0x0F), (0x1FF, 0x100), (0, 0), (0xFE, 1), (0x1, 0x1F),
                         (0x100, 0x1), (0xFFFFFF00, 0x80), (0x55, 0xAA), (0xAA, 0xAA)):
        out.append(dict(args=(mask,), returns={"coex_schm_status_bitmap_get": bitmap, "coex_core_status_get": 0xC0DE0000 | mask}))
    out.append(dict(args=(3,)))
    # every flag bit against masks that do and do not cover it (the bitmap has five bits)
    for bitmap in (0x10, 0x08, 0x1F, 0x01, 0x00, 0x15):
        for mask in (0x00, 0x10, 0xEF, 0x1F, 0xFF, 0x0F, 0x110, 0xE0):
            out.append(dict(args=(mask,), returns={"coex_schm_status_bitmap_get": bitmap, "coex_core_status_get": 0xA000 | bitmap << 4 | mask & 0xF}))
    return out


def lock_cases(slot):
    out = [dict(memory={"coex_schm_env+16": u32(0)}, note="no mutex yet")]
    for i, result in enumerate((1, 0, 2, 0xFFFFFFFF, 0x101)):
        out.append(dict(memory={"coex_schm_env+16": u32(0x3FC00100 + 4 * i)}, returns={slot: result}))
    out.append(dict(memory={"coex_schm_env+16": u32(0x1)}))
    return out


def scheme(count, period, phases=6):
    return u8(count) + u8(period) + bytes((0x10 + i) & 0xFF for i in range(4 * phases))


def period_cases():
    out = []
    for lock in (0, 1, 5, 0xFFFFFFFF):
        out.append(dict(returns={"coex_schm_lock": lock}, memory={"coex_schm_env": u32(0)}))
        for period in (0, 1, 0x7F, 0xFF):
            out.append(dict(returns={"coex_schm_lock": lock}, memory={"coex_schm_env": ptr(0x100), 0x100: scheme(3, period)}))
    return out


def phase_cases():
    out = []
    for lock in (0, 0xFFFFFFFF, 0x103, 1):
        out.append(dict(returns={"coex_schm_lock": lock}, memory={"coex_schm_env": u32(0), "coex_schm_env+4": u8(0)}))
        for count, index in ((3, 0), (3, 2), (3, 3), (3, 4), (0, 0), (1, 0), (1, 1), (255, 254), (255, 255), (4, 0x80)):
            out.append(dict(returns={"coex_schm_lock": lock},
                            memory={"coex_schm_env": ptr(0x100), "coex_schm_env+4": u8(index), 0x100: scheme(count, 9)}))
    out.append(dict(returns={"coex_schm_lock": 0}, calls={"coex_schm_unlock": [("POKE", "coex_schm_env+4", u8(0))]},
                    memory={"coex_schm_env": ptr(0x100), "coex_schm_env+4": u8(1), 0x100: scheme(3, 9)},
                    note="another task changes the phase index as soon as the lock is released"))
    return out


def phase_by_idx_cases():
    out = []
    for lock in (0, 0xFFFFFFFF, 0x103):
        out.append(dict(args=(1,), returns={"coex_schm_lock": lock}, memory={"coex_schm_env": u32(0)}))
        for count, index in ((3, 0), (3, 2), (3, 3), (3, 4), (0, 0), (1, 1), (255, 254), (255, 255), (255, 256),
                             (3, 0xFFFFFFFF), (3, 0x80000000), (200, 0x7FFFFFFF)):
            out.append(dict(args=(index,), returns={"coex_schm_lock": lock},
                            memory={"coex_schm_env": ptr(0x200), 0x200: scheme(count, 4)}))
    return out


def schm_status_cases():
    out = []
    for lock in (0, 1, 0xFFFFFFFF):
        for which in (0, 1, 2, 3, 4, 0x100, 0xFFFFFFFF, 0x80000001):
            out.append(dict(args=(which,), returns={"coex_schm_lock": lock}, memory=status_fields(0x1111, 0x2222, 0x3333, 0x4444, 0x5555)))
    out.append(dict(args=(0,), returns={"coex_schm_lock": 0}))
    out.append(dict(args=(1,), returns={"coex_schm_lock": 0}, memory=status_fields(1, 2, 3, 4, 5),
                    calls={"coex_schm_unlock": [("POKE", "coex_schm_env+8", u16(0x7777))]},
                    note="another task changes the status word as soon as the lock is released"))
    # Round 9: the other two status words with a second value as well (the hole sweep counts 16-bit fields one by one)
    out += [dict(args=(which,), returns={"coex_schm_lock": 0}, memory=status_fields(1, 2, 3, 4, 5)) for which in (0, 2)]
    return out


def interval_set_cases():
    out = []
    for lock in (0, 1, 0xFFFFFFFF, 0x100):
        for value in (0, 1, 0x12345678, 0xFFFFFFFF):
            out.append(dict(args=(value,), returns={"coex_schm_lock": lock}))
    return out


def locked_getter_cases():
    out = []
    for i, lock in enumerate((0, 1, 0xFFFFFFFF, 0x100, 0)):
        out.append(dict(returns={"coex_schm_lock": lock}, seed=i))
        out.append(dict(returns={"coex_schm_lock": lock}, memory={"coex_schm_env+4": u8(0xA0 + i), "coex_schm_env+12": u32(0xFEED0000 + i)}))
    return out


def lpclk_cases():
    return [dict(memory={"bss_s_set_lpclk_source_cb": u32(0)}), dict(memory={"bss_s_set_lpclk_source_cb": fn("cb_0")}),
            dict(memory={"bss_s_set_lpclk_source_cb": fn("cb_3")}, returns={"cb_3": 7})]


def dbg_output_cases():
    out = [dict(args=(1, 2), memory={"dram1_2": u32(0)})]
    for i, pair in enumerate(((0, 0), (5, 9), (0xFFFFFFFF, 0x80000000))):
        out.append(dict(args=pair, memory={"dram1_2": fn("cb_1")}, seed=i))
    return out


def txline_cases():
    return [dict(args=(value,), seed=i) for i, value in enumerate((0, 1, 0x100, 0xFF, 0x101, 0x80, 0xFFFFFF00, 2))]


def core_lock_cases():
    out = [dict(memory={"coex_env": u32(0)}, note="no mutex yet")]
    handle = {"coex_env": u32(0x3FC00200)}
    for result in (1, 0, 2, 0xFFFFFFFF):
        out.append(dict(memory=handle, returns={"coa_slot_0x20": 0, "coa_slot_0x18": result}, note="task context: blocking take"))
        out.append(dict(memory=handle, returns={"coa_slot_0x20": 1, "coa_slot_0x10": result}, note="ISR: take, nothing woken"))
        out.append(dict(memory=handle, returns={"coa_slot_0x20": 5, "coa_slot_0x10": result, "coa_slot_0x4": 0x77},
                        calls={"coa_slot_0x10": [("OUT", 1, 4, 0, [1])]}, note="ISR: take wakes a task, so yield"))
    out.append(dict(memory=handle, returns={"coa_slot_0x20": 1, "coa_slot_0x10": 1},
                    calls={"coa_slot_0x10": [("OUT", 1, 4, 0, [0x100])]}))
    # A callee replaces the adapter table while the body is inside it: the body reloads g_coa_funcs_p
    # after the in-ISR query, so the take must go through the new table (kills the mutant that
    # stores the stale table pointer back instead of reloading it).
    table = {0x300 + 0x04: fn("cb_4"), 0x300 + 0x10: fn("cb_5"), 0x300 + 0x18: fn("cb_6")}
    swap = [("POKE", "g_coa_funcs_p", ptr(0x300))]
    out.append(dict(memory={**handle, **table}, returns={"coa_slot_0x20": 0, "cb_6": 1}, calls={"coa_slot_0x20": swap},
                    note="the in-ISR query swaps the adapter table; task context"))
    out.append(dict(memory={**handle, **table}, returns={"coa_slot_0x20": 1, "cb_5": 1, "cb_4": 3},
                    calls={"coa_slot_0x20": swap, "cb_5": [("OUT", 1, 4, 0, [1])]},
                    note="the in-ISR query swaps the adapter table; ISR context with a woken task"))
    for in_isr in (0, 1):
        out.append(dict(memory=handle, returns={"coa_slot_0x20": in_isr, "coa_slot_0x18": 1, "coa_slot_0x10": 1},
                        calls={"coa_slot_0x20": [("POKE", "coex_env", u32(0x3FC00A00))]},
                        note="the handle changes during the in-ISR query: retail takes the handle it reads afterwards"))
    # Round 9: a second value for every slot of the replacement table the body loads after a call (another adapter
    # function; the body calls whatever the slot holds), so a callee can change the slot as well as the table pointer.
    second = {0x300 + 0x04: fn("cb_14"), 0x300 + 0x10: fn("cb_15"), 0x300 + 0x18: fn("cb_16")}
    out.append(dict(memory={**handle, **second}, returns={"coa_slot_0x20": 0, "cb_16": 1}, calls={"coa_slot_0x20": swap},
                    note="the table swap in task context, with other functions in the new table"))
    out.append(dict(memory={**handle, **second}, returns={"coa_slot_0x20": 1, "cb_15": 1, "cb_14": 3},
                    calls={"coa_slot_0x20": swap, "cb_15": [("OUT", 1, 4, 0, [1])]},
                    note="the table swap in ISR context with a woken task, with other functions in the new table"))
    return out


TARGETS = {
    "coex_version_get_value": dict(
        member="coexist_api.o", ret="int", params="uint8_t *version", cases=version_cases, smoke=SMOKE / "coex_version_get_value.c",
        contract="version is NULL or points to three writable bytes."),
    "coex_core_timer_idx_get": dict(
        member="coexist_core.o", ret="uint32_t", params="uint32_t event", cases=timer_idx_cases,
        smoke=SMOKE / "coex_core_timer_idx_get.c", contract="Any event value.",
        declarations="extern const uint8_t rodata_CSWTCH_26[42];   /* the retail event-to-timer table */"),
    "coex_core_pti_get": dict(
        member="coexist_core.o", ret="int", params="uint32_t event, uint8_t *pti", cases=pti_get_cases,
        smoke=SMOKE / "coex_core_pti_get.c", contract="event < 43; pti is NULL or writable.",
        declarations="extern uint8_t coex_pti_tab[43];"),
    "coex_core_pti_set": dict(
        survivors={
            0xd: dict(mutant="37280c", cls="equivalent",   # bltu a8, a3 -> blt a8, a3
                       argument='a8 is the constant 15 (movi.n just before) and a3 was replaced by extui a3, a3, 0, 8 on the only path to this branch, so 0 <= a3 <= 255. Both operands are non-negative as signed 32-bit values, where bltu and blt are the same predicate, for every value of the argument registers.'),
        },
        member="coexist_core.o", ret="int", params="uint32_t event, uint8_t pti", cases=pti_set_cases,
        smoke=SMOKE / "coex_core_pti_set.c", contract="Any arguments.", declarations="extern uint8_t coex_pti_tab[43];"),
    "coex_core_event_duration_get": dict(
        survivors={
            0xd: dict(mutant="272808", cls="equivalent",   # bltu a8, a2 -> blt a8, a2
                       argument='Reached with a8 = 9 and a2 != 9. For a2 <= 0x7fffffff bltu and blt agree. For a2 >= 0x80000000 retail branches to the 39/40 comparisons, a2 equals neither, and it jumps to the default arm; the mutant falls through to the 4/7 comparisons, a2 equals neither, and it jumps to the same default arm. That arm overwrites a2 and a8, the only registers the two paths left different, stores 0 through a3 and returns -1: no register or memory state differs for any input.'),
        },
        member="coexist_core.o", ret="int", params="uint32_t event, uint32_t *duration", cases=duration_cases,
        smoke=SMOKE / "coex_core_event_duration_get.c", contract="duration is NULL or writable.",
        declarations="extern uint32_t g_coex_param[5];"),
    "coex_schm_is_loop_allowed": dict(
        survivors={
            0x2e: dict(mutant="1c12", cls="equivalent",   # movi.n a2, 1 -> movi.n a2, 17
                       argument='a2 = 1 (retail) or 17 (mutant) is read only by the final extui a2, a2, 0, 1; on the other path movi.n a2, 0 overwrites it first. Bit 0 of 1 and of 17 is 1.'),
            0x30: dict(mutant="e62801", cls="equivalent",   # bgeui a8, 2 -> bgei a8, 2
                       argument='a8 is a count: moveqz leaves 0 or 1, extui keeps 8 bits, then at most three addi +1 each followed by extui 8 bits, so 0 <= a8 <= 4 for every memory content. bgeui a8, 2 and bgei a8, 2 are the same predicate on non-negative values.'),
            0x33: dict(mutant="1c02", cls="equivalent",   # movi.n a2, 0 -> movi.n a2, 16
                       argument='a2 = 0 (retail) or 16 (mutant) is read only by the final extui a2, a2, 0, 1; bit 0 of both is 0.'),
        },
        member="coexist_scheme.o", ret="uint32_t", params="void", cases=loop_allowed_cases,
        smoke=SMOKE / "coex_schm_is_loop_allowed.c", contract="Any coex_schm_env contents.",
        declarations="extern uint8_t coex_schm_env[64];"),
    "coex_schm_status_bitmap_get": dict(
        survivors={
            0x22: dict(mutant="20bb30", cls="equivalent",   # or a11, a11, a2 -> xor a11, a11, a2
                       argument='a11 = (movnez: 0 or 1) << 2 is 0 or 4; a2 = (movnez: 0 or 1) + itself is 0 or 2. No bit in common for any memory content, so or and xor give the same a11.'),
            0x25: dict(mutant="3d09", cls="equivalent",   # mov.n a2, a9 -> mov.n a3, a9
                       argument="Retail zeroes a2 here; the mutant writes the zero to a3 and leaves a2 = 0 or 2 (twice the ble flag, from the add.n). The next movnez sets a2 = 1 when the bt word is non-zero, as in retail; otherwise a2 keeps 0 or 2 where retail has 0, and the following or a2, a2, a11 absorbs it because a11 already holds that same bit 1 (it was or-ed in at 0x22). a3 is never read in this body and is not a result register of a function returning uint32_t (it is the caller's a11, which no call preserves)."),
            0x2d: dict(mutant="b02230", cls="equivalent",   # or a2, a2, a11 -> xor a2, a2, a11
                       argument='a2 is 0 or 1 (movnez) and a11 holds only bits 1 and 2: no bit in common, so or and xor agree.'),
            0x3e: dict(mutant="b02230", cls="equivalent",   # or a2, a2, a11 -> xor a2, a2, a11
                       argument='a2 holds only bits 0..2 and a11 = (movnez: 0 or 1) << 3 only bit 3: no bit in common.'),
            0x44: dict(mutant="802230", cls="equivalent",   # or a2, a2, a8 -> xor a2, a2, a8
                       argument='a2 holds only bits 0..3 and a8 = (moveqz: 0 or 1) << 4 only bit 4: no bit in common.'),
        },
        member="coexist_scheme.o", ret="uint32_t", params="void", cases=loop_allowed_cases,
        contract="Any coex_schm_env contents.", declarations="extern uint8_t coex_schm_env[64];"),
    "coex_core_status_get": dict(
        member="coexist_core.o", ret="uint32_t", params="void",
        # the last case gives the four words different values: the status word is the second one, not a neighbour
        cases=lambda: [dict(seed=i) for i in range(4)] + [dict(seed=4, memory={"coex_env": u32(0x11110001) + u32(0x22220002)
                                                                              + u32(0x33330003) + u32(0x44440004)})],
        contract="Any coex_env contents.", declarations="extern uint32_t coex_env[4];"),
    "coex_hw_timer_set": dict(
        survivors={
            0x1b: dict(mutant="1c1a", cls="equivalent",   # movi.n a10, 1 -> movi.n a10, 17
                       argument='a10 is read only by the next instruction, slli a10, a10, 30. 1 << 30 and 17 << 30 are both 0x40000000 in 32 bits. a10 is a constant; no input is involved.'),
            0x49: dict(mutant="904430", cls="equivalent",   # or a4, a4, a9 -> xor a4, a4, a9
                       argument='a4 = (pti << 24) & 0x0f000000 has only bits 27:24; a9 = (register word) & 0xf0ffffff has those bits clear whatever the register read returned. No bit in common, so or and xor agree.'),
            0x64: dict(mutant="604430", cls="equivalent",   # or a4, a4, a6 -> xor a4, a4, a6
                       argument='a4 = (register word) & 0xff000000 and a6 = duration & 0x00ffffff: no bit in common for any argument or register value.'),
        },
        member="coexist_hw.o", ret="void", params="uint32_t index, uint32_t mode, uint32_t pti, uint32_t delay, uint32_t duration",
        cases=timer_set_cases, smoke=SMOKE / "coex_hw_timer_set.c",
        contract="index selects a timer register pair inside the peripheral window (0x600350a8 + 8 * index)."),
    "coex_hw_timer_enable": dict(smoke=SMOKE / "coex_hw_timer_enable.c", 
        survivors={
            0x13: dict(mutant="6cf9", cls="equivalent",   # movi.n a9, -1 -> movi.n a9, -17
                       argument='a9 is read only by the next instruction, slli a9, a9, 31, which keeps bit 0 of a9. -1 and -17 both have bit 0 set, giving 0x80000000. A constant; no input is involved.'),
        },
        member="coexist_hw.o", ret="void", params="uint8_t index", cases=timer_bit_cases,
                                 contract="As coex_hw_timer_set."),
    "coex_hw_timer_disable": dict(smoke=SMOKE / "coex_hw_timer_disable.c", member="coexist_hw.o", ret="void", params="uint8_t index", cases=timer_bit_cases,
                                  contract="As coex_hw_timer_set."),
    "coex_hw_timer_force": dict(smoke=SMOKE / "coex_hw_timer_force.c", 
        survivors={
            0x13: dict(mutant="1c19", cls="equivalent",   # movi.n a9, 1 -> movi.n a9, 17
                       argument='a9 is read only by the next instruction, slli a9, a9, 28. 1 << 28 and 17 << 28 are both 0x10000000 in 32 bits. A constant; no input is involved.'),
        },
        member="coexist_hw.o", ret="void", params="uint8_t index", cases=timer_bit_cases,
                                contract="As coex_hw_timer_set."),
    "coex_hw_timer_unforce": dict(smoke=SMOKE / "coex_hw_timer_unforce.c", member="coexist_hw.o", ret="void", params="uint8_t index", cases=timer_bit_cases,
                                  contract="As coex_hw_timer_set."),
    "hal_set_extern_coex_gpio": dict(
        survivors={
            0x13: dict(mutant="208830", cls="equivalent",   # or a8, a8, a2 -> xor a8, a8, a2
                       argument='a8 = (register word) & -8 has bits 2:0 clear whatever was read; a2 = extui a2, a2, 0, 3 has only bits 2:0. No bit in common, so or and xor agree.'),
        },
        member="hal_external_coexist.o", ret="void", params="uint32_t value",
        cases=lambda: mmio_cases((0,), (5,), (7,), (8,), (0xFFFFFFFF,), (0x12,)), contract="Any value."),
    "hal_coex_set_wait_time": dict(
        survivors={
            0x14: dict(mutant="208830", cls="equivalent",   # or a8, a8, a2 -> xor a8, a8, a2
                       argument='a8 = extui(register word, 0, 16) has only bits 15:0 and a2 = a2 << 16 only bits 31:16: no bit in common for any argument or register value.'),
            0x27: dict(mutant="308830", cls="equivalent",   # or a8, a8, a3 -> xor a8, a8, a3
                       argument='a8 = extui(register word, 0, 16) has only bits 15:0 and a3 = a3 << 16 only bits 31:16: no bit in common for any argument or register value.'),
        },
        member="hal_external_coexist.o", ret="void", params="uint32_t first, uint32_t second",
        cases=lambda: mmio_cases((0, 0), (1, 2), (0xFFFF, 0x1234), (0x10001, 0xFFFFFFFF), (0x8000, 0x7FFF)), contract="Any values."),
    "hal_enable_extern_coex": dict(member="hal_external_coexist.o", ret="void", params="void", cases=mmio_cases, contract="None."),
    "hal_disable_extern_coex": dict(member="hal_external_coexist.o", ret="void", params="void", cases=mmio_cases, contract="None."),
    "hal_clr_extern_pti": dict(
        member="hal_external_coexist.o", ret="void", params="void", cases=clr_pti_cases, contract="None."),
    "coex_core_release": dict(
        member="coexist_core.o", ret="int", params="uint32_t unused, uint32_t event", cases=release_cases,
        smoke=SMOKE / "coex_core_release.c", contract="Any arguments.",
        declarations="extern uint32_t coex_core_timer_idx_get(uint32_t event);\nextern void coex_hw_timer_disable(uint32_t index);"),
    "coex_core_request": dict(
        member="coexist_core.o", ret="int", params="uint32_t mode, uint32_t event, uint32_t delay, uint32_t duration",
        cases=request_cases, smoke=SMOKE / "coex_core_request.c", contract="event < 43.",
        declarations="extern uint8_t coex_pti_tab[43];\nextern uint32_t coex_core_timer_idx_get(uint32_t event);\n"
                     "extern void coex_hw_timer_set(uint32_t index, uint32_t mode, uint32_t pti, uint32_t delay, uint32_t duration);\n"
                     "extern void coex_hw_timer_enable(uint32_t index);"),
    "coex_status_get": dict(
        member="coexist_api.o", ret="uint32_t", params="uint8_t mask", cases=status_get_cases,
        smoke=SMOKE / "coex_status_get.c", contract="Any mask.",
        declarations="extern uint32_t coex_schm_status_bitmap_get(void);\nextern uint32_t coex_core_status_get(void);"),
    "coex_schm_lock": dict(
        member="coexist_scheme.o", ret="int", params="void", cases=lambda: lock_cases("coa_slot_0x18"),
        smoke=SMOKE / "coex_schm_lock.c", contract="coex_schm_env+16 is NULL or a mutex handle.",
        declarations="extern uint8_t coex_schm_env[64];\n" + DECL_COA),
    "coex_schm_unlock": dict(
        member="coexist_scheme.o", ret="int", params="void", cases=lambda: lock_cases("coa_slot_0x1c"),
        contract="coex_schm_env+16 is NULL or a mutex handle.", declarations="extern uint8_t coex_schm_env[64];\n" + DECL_COA),
    "coex_schm_curr_period_get": dict(
        member="coexist_scheme.o", ret="uint32_t", params="void", cases=period_cases,
        contract="coex_schm_env+0 is NULL or points to a scheme.", declarations=DECL_SCHM),
    "coex_schm_curr_phase_get": dict(
        survivors={
            0x20: dict(mutant="972801", cls="equivalent",   # bltu a8, a9 -> blt a8, a9
                       argument='a8 and a9 are both results of l8ui, so 0..255: non-negative as signed values, where bltu and blt are the same predicate.'),
        },
        member="coexist_scheme.o", ret="const uint8_t *", params="void", cases=phase_cases, smoke=SMOKE / "coex_schm_curr_phase_get.c",
        contract="coex_schm_env+0 is NULL or points to a scheme.", declarations=DECL_SCHM),
    "coex_schm_get_phase_by_idx": dict(
        survivors={
            0x21: dict(mutant="a03a30", cls="equivalent",   # or a3, a10, a10 -> xor a3, a10, a10
                       argument='Reached only when the earlier bne a10, a3 fell through with a3 = 0, so a10 = 0, and nothing writes a10 in between. or a3, a10, a10 gives a10 = 0; xor a3, a10, a10 gives 0 for any a10.'),
        },
        member="coexist_scheme.o", ret="const uint8_t *", params="int index", cases=phase_by_idx_cases,
        contract="coex_schm_env+0 is NULL or points to a scheme; any index.", declarations=DECL_SCHM),
    "coex_schm_status_get": dict(
        member="coexist_scheme.o", ret="uint32_t", params="uint32_t which", cases=schm_status_cases,
        smoke=SMOKE / "coex_schm_status_get.c", contract="Any selector.", declarations=DECL_SCHM),
    "coex_schm_interval_set": dict(
        survivors={
            0xb: dict(mutant="a02a30", cls="equivalent",   # or a2, a10, a10 -> xor a2, a10, a10
                       argument='If a10 != 0 the following bnez.n a10 branches to movi.n a2, -1, which overwrites a2 before any read. If a10 = 0, a10 | a10 and a10 ^ a10 are both 0. So a2 is the same wherever it is read.'),
        },
        member="coexist_scheme.o", ret="int", params="uint32_t interval", cases=interval_set_cases,
        contract="Any interval.", declarations=DECL_SCHM),
    "coex_schm_interval_get": dict(
        member="coexist_scheme.o", ret="uint32_t", params="void", cases=locked_getter_cases, contract="None.", declarations=DECL_SCHM),
    "coex_schm_curr_phase_idx_get": dict(
        member="coexist_scheme.o", ret="uint32_t", params="void", cases=locked_getter_cases, contract="None.", declarations=DECL_SCHM),
    "coex_update_lpclk_interval": dict(
        member="coexist_api.o", ret="void", params="void", cases=lpclk_cases, smoke=SMOKE / "coex_update_lpclk_interval.c",
        callees={"cb_0": "", "cb_3": ""}, contract="The registered callback is NULL or callable.",
        declarations="extern void (*bss_s_set_lpclk_source_cb)(void);   /* retail static s_set_lpclk_source_cb */"),
    "coex_dbg_output": dict(
        member="coexist_dbg.o", ret="void", params="uint32_t first, uint32_t second", cases=dbg_output_cases,
        c3_names={"s_coex_gpio_debug_cb": "dram1_2"},
        callees={"cb_1": "ii"}, contract="The registered callback is NULL or callable.",
        declarations="extern void (*dram1_2)(uint32_t, uint32_t);   /* retail static callback pointer */"),
    "esp_coex_external_set_txline": dict(
        member="external_coex.o", ret="void", params="uint32_t enable", cases=txline_cases,
        smoke=SMOKE / "esp_coex_external_set_txline.c", contract="Any value; only its low 8 bits are tested.",
        declarations="extern int coex_schm_status_bit_set(uint32_t type, uint32_t status);\n"
                     "extern int coex_schm_status_bit_clear(uint32_t type, uint32_t status);"),
    "coex_core_lock": dict(
        member="coexist_core.o", ret="int", params="void", cases=core_lock_cases, smoke=SMOKE / "coex_core_lock.c",
        callees={"cb_4": "", "cb_5": "ip4", "cb_6": "ii", "cb_14": "", "cb_15": "ip4", "cb_16": "ii"},
        contract="coex_env+0 is NULL or a mutex handle.", declarations="extern uint32_t coex_env[4];\n" + DECL_COA),
}

# Wrong-C mutants of the smoke sources: label -> (old, new).  Each must be rejected by a hidden check.
MUTANTS = {
    "coex_version_get_value": {
        "major version 3": ("version[0] = 2;", "version[0] = 3;"),
        "third byte not written": ("    version[2] = 0;\n", ""),
        "NULL check dropped to a success return": ("return 0x102;", "return 0;")},
    "coex_core_timer_idx_get": {
        "bound 42 for 41": ("event - 1 > 41", "event - 1 > 42"),
        "index not rebased": ("rodata_CSWTCH_26[event - 1]", "rodata_CSWTCH_26[event]"),
        "signed range check": ("if (event - 1 > 41)", "if ((int32_t)event - 1 > 41)")},
    "coex_core_pti_get": {
        "error code 0x103": ("return 0x102;", "return 0x103;"),
        "reads the next entry": ("coex_pti_tab[event]", "coex_pti_tab[event + 1]"),
        "32-bit store": ("*pti = coex_pti_tab[event];", "*(uint32_t *)pti = coex_pti_tab[event];")},
    "coex_core_pti_set": {
        "event bound 43": ("event > 42", "event > 43"),
        "pti bound 16": ("pti > 15", "pti > 16"),
        "pti tested before truncation": ("uint8_t pti)", "uint32_t pti)"),
        "returns success on a bad event": ("return 0x102;", "return 0;")},
    "coex_core_event_duration_get": {
        "events 39 and 40 swapped": (("case 39: slot = 3;", "case 39: slot = 4;"), ("case 40: slot = 4;", "case 40: slot = 3;")),
        "no zero store on an unknown event": ("        *duration = 0;\n", ""),
        "event 8 for 9": ("case 9:", "case 8:"),
        "NULL check after the store": ("    if (duration == 0)\n        return -1;\n", "")},
    "coex_schm_is_loop_allowed": {
        "threshold 1": ("count >= 2", "count >= 1"),
        "16-bit read at +8": ("*(const uint32_t *)(coex_schm_env + 8)", "*(const uint16_t *)(coex_schm_env + 8)"),
        "field 58 for 56": ("coex_schm_env + 56", "coex_schm_env + 58")},
    "coex_hw_timer_set": {
        "mode tested before truncation": ("(uint8_t)mode == 0", "mode == 0"),
        "one read for two fields": ("    value = REG(control);\n    REG(control) = (value & 0xff000000u)", "    REG(control) = (value & 0xff000000u)"),
        "target written before the control word": (("    REG(control) = (value & 0xff000000u) | (duration & 0x00ffffffu);\n", ""),
                                                   ("    REG(control + 4) = REG(0x60035000) + delay;\n",
                                                    "    REG(control + 4) = REG(0x60035000) + delay;\n    REG(control) = (value & 0xff000000u) | (duration & 0x00ffffffu);\n")),
        "pti field 5 bits": ("0x0f000000u)", "0x1f000000u)"),
        "bit 29 for bit 30": ("1u << 30", "1u << 29")},
    "coex_core_release": {
        "disable before the index check": ("    if (index == 255)\n        return 0x102;\n    coex_hw_timer_disable(index);",
                                           "    coex_hw_timer_disable(index);\n    if (index == 255)\n        return 0x102;"),
        "8-bit index compare": ("if (index == 255)", "if ((uint8_t)index == 255)"),
        "looks up the first argument": ("coex_core_timer_idx_get(event)", "coex_core_timer_idx_get(unused)")},
    "coex_core_request": {
        "enable before set": (("    coex_hw_timer_enable(index);\n", ""),
                              ("    coex_hw_timer_set(", "    coex_hw_timer_enable(index);\n    coex_hw_timer_set(")),
        "mode not truncated": ("(uint8_t)mode", "mode"),
        "delay and duration swapped": ("delay, duration);", "duration, delay);"),
        "pti of the timer index": ("coex_pti_tab[event]", "coex_pti_tab[index]")},
    "coex_status_get": {
        "mask not inverted": ("~(uint32_t)mask & bitmap", "(uint32_t)mask & bitmap"),
        "core status read first": (("    uint32_t bitmap = coex_schm_status_bitmap_get();\n", "    uint32_t status = coex_core_status_get();\n    uint32_t bitmap = coex_schm_status_bitmap_get();\n"),
                                   ("return coex_core_status_get();", "return status;")),
        "returns the bitmap": ("return coex_core_status_get();", "coex_core_status_get();\n    return bitmap;")},
    "coex_schm_lock": {
        "timeout 0": ("(mutex, 0xffffffffu)", "(mutex, 0)"),
        "slot 0x1c": ("g_coa_funcs_p[0x18 / 4]", "g_coa_funcs_p[0x1c / 4]"),
        "nonzero means success": ("== 1 ? 0 : -1", "!= 0 ? 0 : -1"),
        "error code 0x102": ("return 0x103;", "return 0x102;")},
    "coex_schm_curr_phase_get": {
        "index <= count": ("index < scheme[0]", "index <= scheme[0]"),
        "no unlock when there is no scheme": ("    if (scheme != 0 && ", "    if (scheme == 0)\n        return 0;\n    if ("),
        "phase size 2": ("scheme + 2 + 4 * index", "scheme + 2 + 2 * index"),
        "unlock before the read": (("    const uint8_t *scheme = *(const uint8_t *const *)coex_schm_env;\n", "    coex_schm_unlock();\n    const uint8_t *scheme = *(const uint8_t *const *)coex_schm_env;\n"),
                                   ("    coex_schm_unlock();\n    return phase;", "    return phase;"))},
    "coex_schm_status_get": {
        "selector 2 reads +8": ("case 2: value = *(const uint16_t *)(coex_schm_env + 10);", "case 2: value = *(const uint16_t *)(coex_schm_env + 8);"),
        "byte-wide read": ("case 0: value = *(const uint16_t *)(coex_schm_env + 6);", "case 0: value = *(const uint8_t *)(coex_schm_env + 6);"),
        "lock result ignored": ("    if (coex_schm_lock() != 0)\n        return 0;\n", "    coex_schm_lock();\n")},
    "coex_update_lpclk_interval": {
        "calls a NULL callback": ("    if (callback != 0)\n        callback();", "    callback();"),
        "calls twice": ("        callback();", "        { callback(); callback(); }")},
    "esp_coex_external_set_txline": {
        "set and clear swapped": (("coex_schm_status_bit_set(3, 2);", "coex_schm_status_bit_clear(3, 2);"),
                                  ("else\n        coex_schm_status_bit_clear(3, 2);", "else\n        coex_schm_status_bit_set(3, 2);")),
        "status 1": ("coex_schm_status_bit_set(3, 2)", "coex_schm_status_bit_set(3, 1)"),
        "enable not truncated to 8 bits": ("(uint8_t)enable", "enable")},
    "coex_core_lock": {
        "yield without a woken task": ("        if (woken)\n            yield_from_isr();", "        yield_from_isr();"),
        "ISR path blocks": ("take_from_isr((void *)coex_env[0], &woken)", "take((void *)coex_env[0], 0xffffffffu)"),
        "woken not initialised": ("int woken = 0;", "int woken;"),
        "task and ISR paths swapped": ("    if (in_isr()) {", "    if (!in_isr()) {"),
        "mutex handle not read again after the ISR query": (("take_from_isr((void *)coex_env[0], &woken)", "take_from_isr(mutex, &woken)"),
                                                            ("take((void *)coex_env[0], 0xffffffffu)", "take(mutex, 0xffffffffu)")),
        "keeps the result below the stack pointer": (
            "        if (woken)\n            yield_from_isr();",
            "        if (woken) {\n"
            "            __asm__ volatile(\"addi a14, a1, -8\\n s32i %0, a14, 0\" :: \"r\"(result) : \"a14\", \"memory\");\n"
            "            yield_from_isr();\n"
            "            __asm__ volatile(\"addi a14, a1, -8\\n l32i %0, a14, 0\" : \"=r\"(result) :: \"a14\", \"memory\");\n"
            "        }")},
}

# Class (c) of the survivor review: mutants that survived an earlier fixture and are now killed by a case.
CLOSED_GAPS = [
    dict(function="coex_core_lock", offset="0x1c", mutant="l32i.n a2, a4, 0 -> s32i.n a2, a4, 0",
         survived="pilot-coexist-01 called it equivalent 'unless a callee replaces g_coa_funcs_p, which no case models'",
         killed_by="two cases whose in-ISR query stub replaces g_coa_funcs_p with a second table (POKE): retail reloads the pointer "
                   "and calls through the new table, the mutant stores the stale pointer back"),
    dict(function="hal_clr_extern_pti", offset="0x3b", mutant="movi.n a10, -16 -> movi.n a10, -32",
         survived="pilot-coexist-01 called it equivalent because 'bits 7:4 were cleared by the preceding and'; that holds only for a "
                  "register that reads back what was written",
         killed_by="two cases whose register returns its own word on every read (MMIO sequences 0xffffffff and mixed words), so the "
                   "fourth read has bit 4 set"),
    dict(function="coex_core_release", offset="0x3", mutant="or a10, a3, a3 -> or a10, a3, a2",
         survived="appeared when timer indices above 255 were labelled beyond the domain: the in-domain cases passed a first argument "
                  "whose bits were a subset of the second's",
         killed_by="first arguments with bits the event argument lacks (0x1080, 0x2080, ...)"),
    dict(function="coex_status_get", offset="0xc", mutant="movi.n a8, -1 -> movi.n a8, -17",
         survived="appeared when bitmaps above 31 were labelled beyond the domain: no in-domain case had flag bit 4 set with mask bit 4 clear",
         killed_by="48 in-domain bitmap and mask combinations, among them bitmap 0x10 with masks 0x00 and 0xef"),
]
