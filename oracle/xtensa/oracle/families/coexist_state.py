# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""libcoexist.a: the stateful bodies (locks, reference counts, registration, external coexistence,
the scheme state machine).  Layout notes are in coexist.py; further offsets recovered here:
  coex_schm_env: +24/+25 wifi channel bytes, +28 wifi channel-change callback, +32 timer handle.
  coex_env: +12 start callback.  .bss.coex_enabled_ref: the enable reference count (u8).
  OS adapter table (g_coa_funcs_p): +0x08 create (1, 1), +0x0c delete (handle), +0x14 give from ISR (handle, int *woken),
  +0x24 allocate (size), +0x28 free (pointer), +0x2c a tick for log lines, +0x34 and +0x38 take the timer at
  coex_schm_env+32, +0x3c takes (timer, function, 0), +0x40 takes (timer, time, 0), +0x44 takes (event, 33, flag).
  The registered table itself has version 2 at +0 and magic 0xdeadbeaf at +76.  (Roles read off the arguments.)
"""
from . import fn, ptr, u8, u16, u32
from . import coexist
from ..layout import HERE

SMOKE = HERE / "candidates"

ARCHIVE = "libcoexist.a"
TABLES = coexist.TABLES
DATA_SIZES = coexist.DATA_SIZES
DOMAIN_LIMITS = coexist.DOMAIN_LIMITS
RETURN_DOMAINS = coexist.RETURN_DOMAINS
UNLOCK = "coex_core_unlock$isra$0"
CALLEES = dict(coexist.CALLEES, **{
    "coex_core_lock": "", UNLOCK: "", "coex_core_pre_init": "", "coexist_printf": "f", "puts": "s", "strlen": "s", "strncmp": "ssi",
    "coex_core_disable": "", "coex_core_enable": "", "hal_clr_extern_pti": "", "hal_disable_extern_coex": "",
    "coa_slot_0x14": "ip4", "coa_slot_0x28": "i",
})
LOCKS = (0, 1, 0xFFFFFFFF, 0x103)
DECL_CORE = ("extern uint32_t coex_env[4];\nextern int coex_core_lock(void);                /* retail static function; 0 on success */\n"
             "extern void coex_core_unlock_isra_0(void);       /* retail static function coex_core_unlock$isra$0 */")
HANDLE = {"coex_env": u32(0x3FC00200)}
ALT = {0x300 + 0x04: fn("cb_4"), 0x300 + 0x10: fn("cb_5"), 0x300 + 0x14: fn("cb_5"), 0x300 + 0x18: fn("cb_6"), 0x300 + 0x1C: fn("cb_6")}
SWAP = [("POKE", "g_coa_funcs_p", ptr(0x300))]
# Round 9: a second value for every slot of a replacement table that a body loads after a call (another adapter
# function; the bodies call whatever the slot holds).  With two values in the cases, augment.py's hole sweep can have
# the callee change the slot itself.
ALT2 = {0x300 + 0x04: fn("cb_14"), 0x300 + 0x10: fn("cb_15"), 0x300 + 0x14: fn("cb_15"), 0x300 + 0x18: fn("cb_16"), 0x300 + 0x1C: fn("cb_16")}


def pre_init_cases():
    out = [dict(seed=i, returns={"coex_core_pre_init": value}) for i, value in enumerate((0, 0x102, 0xFFFFFFFF))]
    out.append(dict(memory={0x40: b"v9.9-test\0", "libcoexist_reversion_git": ptr(0x40)}, returns={"coexist_printf": 3}))
    return out


def locked_store_cases(values, lock="coex_schm_lock"):
    out = []
    for i, held in enumerate(LOCKS):
        for value in values:
            out.append(dict(args=(value,), returns={lock: held}, seed=i))
    return out


def stop_cases():
    return [dict(seed=i) for i in range(3)] + [dict(returns={"coex_schm_status_bit_clear": [1, 2]})]


def rom_data_cases():
    return [dict(memory={"bss_s_coex_rom_data_init": u8(flag)}, seed=i) for i, flag in enumerate((0, 1, 0xFF, 2, 0))]


def disable_cases():
    out = []
    for i, held in enumerate(LOCKS):
        for count in (0, 1, 2, 3, 0xFF, 0x80):
            out.append(dict(returns={"coex_core_lock": held}, memory={"bss_coex_enabled_ref": u8(count)}, seed=i))
    # the status word is cleared only when the count drops to 1: start from a non-zero status so the
    # store (and its absence for every other count) shows
    for count in (2, 1, 3, 0):
        out.append(dict(returns={"coex_core_lock": 0}, memory={"bss_coex_enabled_ref": u8(count), "coex_env+4": u32(0x1001)}))
    return out


def enable_cases():
    out = []
    for i, held in enumerate(LOCKS):
        for count in (0, 1, 2, 0xFE, 0xFF):
            for callback in (u32(0), fn("cb_0")):
                out.append(dict(returns={"coex_core_lock": held}, seed=i,
                                memory={"bss_coex_enabled_ref": u8(count), "coex_env+12": callback}))
    out.append(dict(returns={"coex_core_lock": 0}, memory={"bss_coex_enabled_ref": u8(1), "coex_env+12": fn("cb_0")},
                    calls={UNLOCK: [("POKE", "coex_env+12", fn("cb_3"))]},
                    note="the start callback is replaced as soon as the lock is released: retail reads it after the unlock"))
    return out


def channel_set_cases():
    out = []
    for i, held in enumerate(LOCKS):
        for primary, secondary in ((1, 0), (13, 2), (0x10B, 0x201), (0xFFFFFFFF, 0x80000000)):
            for callback in (u32(0), fn("cb_2")):
                out.append(dict(args=(primary, secondary), returns={"coex_schm_lock": held}, memory={"coex_schm_env+28": callback}, seed=i))
    out.append(dict(args=(6, 1), returns={"coex_schm_lock": 0}, memory={"coex_schm_env+28": fn("cb_2")},
                    calls={"coex_schm_unlock": [("POKE", "coex_schm_env+28", fn("cb_7"))]},
                    note="the callback is replaced as soon as the lock is released: retail read it under the lock"))
    return out


def md5_cases(symbol):
    out = [dict(args=(0,), note="NULL md5: nothing to compare")]
    for i, (length, order) in enumerate(((7, 0), (7, 1), (0, 0), (32, 0xFFFFFFFF), (5, 0x80000000))):
        out.append(dict(args=(ptr(0x40),), memory={0x40: b"abcdef0\0"}, returns={"strlen": length, "strncmp": order}, seed=i))
    out.append(dict(args=(ptr(0x60),), memory={0x60: b"idf-md5\0", 0x80: b"lib-md5\0", symbol: ptr(0x80)},
                    returns={"strlen": 7, "strncmp": 9}))
    return out


def unlock_cases():
    out = [dict(memory={"coex_env": u32(0)}, note="no mutex yet")]
    for give in (1, 0, 0xFFFFFFFF):
        out.append(dict(memory=HANDLE, returns={"coa_slot_0x20": 0, "coa_slot_0x1c": give}, note="task context: give"))
        out.append(dict(memory=HANDLE, returns={"coa_slot_0x20": 1, "coa_slot_0x14": give}, note="ISR: give, nothing woken"))
        out.append(dict(memory=HANDLE, returns={"coa_slot_0x20": 7, "coa_slot_0x14": give},
                        calls={"coa_slot_0x14": [("OUT", 1, 4, 0, [1])]}, note="ISR: give wakes a task, so yield"))
    out.append(dict(memory=HANDLE, returns={"coa_slot_0x20": 1}, calls={"coa_slot_0x14": [("OUT", 1, 4, 0, [0x10000])]}))
    # callees that replace the adapter table: the body reloads g_coa_funcs_p after each call
    out.append(dict(memory={**HANDLE, **ALT}, returns={"coa_slot_0x20": 0}, calls={"coa_slot_0x20": SWAP}))
    out.append(dict(memory={**HANDLE, **ALT}, returns={"coa_slot_0x20": 1}, calls={"coa_slot_0x20": SWAP, "cb_5": [("OUT", 1, 4, 0, [1])]}))
    out.append(dict(memory={**HANDLE, **ALT}, returns={"coa_slot_0x20": 1},
                    calls={"coa_slot_0x14": [("OUT", 1, 4, 0, [1]), ("POKE", "g_coa_funcs_p", ptr(0x300))]}))
    # the mutex handle is read again after the in-ISR query
    for in_isr in (0, 1):
        out.append(dict(memory=HANDLE, returns={"coa_slot_0x20": in_isr}, calls={"coa_slot_0x20": [("POKE", "coex_env", u32(0x3FC00A00))]},
                        note="the handle changes during the in-ISR query: retail gives the handle it reads afterwards"))
    out.append(dict(memory={**HANDLE, **ALT2}, returns={"coa_slot_0x20": 0}, calls={"coa_slot_0x20": SWAP},
                    note="the table swap in task context, with other functions in the new table"))
    out.append(dict(memory={**HANDLE, **ALT2}, returns={"coa_slot_0x20": 1}, calls={"coa_slot_0x20": SWAP, "cb_15": [("OUT", 1, 4, 0, [1])]},
                    note="the table swap in ISR context with a woken task, with other functions in the new table"))
    return out


def register_cases():
    good = u32(2) + bytes(72) + u32(0xDEADBEAF)
    out = [dict(args=(ptr(0x400),), memory={0x400: good}, note="a table is already registered"),
           dict(args=(0,), memory={"g_coa_funcs_p": u32(0)}, note="NULL table"),
           dict(args=(ptr(0x400),), memory={"g_coa_funcs_p": u32(0), 0x400: good}),
           dict(args=(0,), note="registered already, NULL argument")]
    for version in (0, 1, 3, 0x102, 0xFFFFFFFF):
        out.append(dict(args=(ptr(0x400),), memory={"g_coa_funcs_p": u32(0), 0x400: u32(version) + bytes(72) + u32(0xDEADBEAF)}))
    for magic in (0, 0xDEADBEEF, 0xDEADBEAE, 0x5EADBEAF):
        out.append(dict(args=(ptr(0x404),), memory={"g_coa_funcs_p": u32(0), 0x404: u32(2) + bytes(72) + u32(magic)}))
    return out


def register_callback_cases():
    out = []
    for i, held in enumerate(LOCKS):
        for kind in (0, 1, 2, 0x100, 0xFFFFFFFF, 0x80000001):
            out.append(dict(args=(kind, 0x40380000 + 0x111 * i + kind % 7), returns={"coex_schm_lock": held}, seed=i))
    return out


def funcs_deinit_cases():
    return [dict(memory={"coexist_funcs": u32(value)}, seed=i) for i, value in enumerate((0, 0x3FC01000, 1, 0xFFFFFFFF))]


WIDE = 'The loaded value is read only by the addi.n that follows and then extui a8, a8, 0, 8, which keeps bits 7:0: the extra high byte a 16-bit load brings in is discarded for every memory content. The wider load reads one more byte of DRAM and has no other effect on silicon. (The variable is at an even address in this link; at an odd one the 16-bit load would be an unaligned DRAM access, which silicon serves from the bytes at the address but which this oracle records, so the reviewer may prefer to call this a property of the link address rather than of the code.)'
def phase_idx_set_cases():
    out = []
    for held in (0, 0xFFFFFFFF, 0x103):
        out.append(dict(args=(1,), returns={"coex_schm_lock": held}, memory={"coex_schm_env": u32(0), "coex_schm_env+20": fn("cb_2")}))
    rows = [(3, 0, 0), (3, 2, 0), (3, 3, 0), (3, 4, 0), (3, 3, 64), (3, 2, 64), (0, 0, 64), (0, 0, 0), (1, 1, 64), (255, 254, 64),
            (255, 255, 64), (255, 255, 65), (3, 0xFFFFFFFF, 0), (3, 0x80000000, 64), (3, 0x103, 0), (200, 0x7FFFFFFF, 0), (3, 3, 0x40 | 0x100)]
    for i, (count, index, status) in enumerate(rows):
        for callback in (u32(0), fn("cb_2")):
            out.append(dict(args=(index,), returns={"coex_schm_lock": 0}, seed=i,
                            memory={"coex_schm_env": ptr(0x100), 0x100: coexist.scheme(count, 5), "coex_schm_env+4": u8(0x77),
                                    "coex_schm_env+6": u16(status), "coex_schm_env+20": callback}))
    out.append(dict(args=(1,), returns={"coex_schm_lock": 0}, calls={"coex_schm_unlock": [("POKE", "coex_schm_env+20", fn("cb_7"))]},
                    memory={"coex_schm_env": ptr(0x100), 0x100: coexist.scheme(3, 5), "coex_schm_env+6": u16(0), "coex_schm_env+20": fn("cb_2")},
                    note="the callback is replaced as soon as the lock is released: retail read it under the lock"))
    return out


def schm_init_cases():
    alt = {0x300 + 0x2C: fn("cb_8"), 0x300 + 0x3C: fn("cb_9")}
    out = [dict(memory={"coex_schm_env+16": u32(0x3FC00300)}, seed=1, note="the mutex exists already"),
           dict(memory={"coex_schm_env+16": u32(0)}, returns={"coa_slot_0x8": 0x3FC00400}, note="the mutex is created"),
           dict(memory={"coex_schm_env+16": u32(0)}, returns={"coa_slot_0x8": 0, "coa_slot_0x2c": 1234}, note="mutex creation fails"),
           dict(memory={"coex_schm_env+16": u32(1)}, returns={"coa_slot_0x3c": 5}, seed=2),
           dict(memory={"coex_schm_env+16": u32(0), **alt}, returns={"coa_slot_0x8": 0x3FC00400}, calls={"coa_slot_0x8": SWAP},
                note="mutex creation swaps the adapter table: the timer is set up through the new one"),
           dict(memory={"coex_schm_env+16": u32(0), **alt}, returns={"coa_slot_0x8": 0, "cb_8": 77}, calls={"coa_slot_0x8": SWAP})]
    second = {0x300 + 0x2C: fn("cb_18"), 0x300 + 0x3C: fn("cb_19")}             # round 9: see ALT2
    out.append(dict(memory={"coex_schm_env+16": u32(0), **second}, returns={"coa_slot_0x8": 0x3FC00400}, calls={"coa_slot_0x8": SWAP},
                    note="mutex creation swaps the adapter table, with other functions in the new table"))
    out.append(dict(memory={"coex_schm_env+16": u32(0), **second}, returns={"coa_slot_0x8": 0, "cb_18": 78}, calls={"coa_slot_0x8": SWAP},
                    note="mutex creation fails and swaps the adapter table, with another tick function in the new table"))
    return out


def set_extern_cases():
    values = (0, 1, 2, 0x101, 0xFFFFFFFF)
    return [dict(args=(0x5A + i, a, b), seed=i) for i, (a, b) in enumerate((a, b) for a in values for b in values)]


def matrix_config_cases():
    alt = {0x300 + 0x2C: fn("cb_8")}
    out = []
    for i, event in enumerate((0, 1, 2, 0x100, 0xFFFFFFFF, 0x80000000)):
        for result in (0, 1, 0x102):
            out.append(dict(args=(event,), returns={"coa_slot_0x44": result, "coa_slot_0x2c": 4321 + i}, seed=i))
    out += [dict(args=(event,), returns={"coa_slot_0x44": 0}, mmio=fill) for event in (0, 1) for fill in (0, 0xFFFFFFFF, 0xFFFFFFF8)]
    out.append(dict(args=(1,), memory=alt, returns={"coa_slot_0x44": 9, "cb_8": 55}, calls={"coa_slot_0x44": SWAP},
                    note="the GPIO setup call swaps the adapter table: the tick for the log comes from the new one"))
    out.append(dict(args=(1,), memory={0x300 + 0x2C: fn("cb_18")}, returns={"coa_slot_0x44": 9, "cb_18": 56}, calls={"coa_slot_0x44": SWAP},
                    note="the same swap with another tick function in the new table (round 9: see ALT2)"))
    return out


def channel_get_cases():
    out = [dict(args=(0, 0)), dict(args=(0, ptr(0x44))), dict(args=(ptr(0x40), 0), returns={"coa_slot_0x2c": 99})]
    for i, held in enumerate(LOCKS):
        out.append(dict(args=(ptr(0x40), ptr(0x45)), returns={"coex_schm_lock": held}, seed=i))
        out.append(dict(args=(ptr(0x51), ptr(0x50)), returns={"coex_schm_lock": held},
                        memory={"coex_schm_env+24": u8(0xA0 + i), "coex_schm_env+25": u8(0x0B + i)}))
    out.append(dict(args=(ptr(0x40), ptr(0x44)), returns={"coex_schm_lock": 0},
                    memory={"coex_schm_env+24": u8(6), "coex_schm_env+25": u8(1)},
                    calls={"coex_schm_unlock": [("POKE", "coex_schm_env+24", u16(0x0B0B))]},
                    note="the channel changes as soon as the lock is released: retail read it under the lock"))
    return out


def core_pre_init_cases():
    alt = {0x300 + 0x2C: fn("cb_8"), 0x300 + 0x0C: fn("cb_9")}
    have, none = {"coex_env": u32(0x3FC00200)}, {"coex_env": u32(0)}
    out = [dict(memory=none, returns={"coa_slot_0x8": 0, "coa_slot_0x2c": 11}, note="mutex creation fails")]
    for memory, extra in ((have, {}), (none, {"coa_slot_0x8": 0x3FC00500})):
        out.append(dict(memory=memory, returns={**extra, "coex_schm_init": 257, "coa_slot_0x2c": 22}, note="scheme init fails"))
        for held in (0, 1, 0xFFFFFFFF):
            for result in (0, 257):
                out.append(dict(memory=memory, returns={**extra, "coex_schm_init": 0, "coex_core_lock": held, "coex_rom_osi_funcs_init": result}))
    out.append(dict(memory={**none, **alt}, returns={"coa_slot_0x8": 0, "cb_8": 33}, calls={"coa_slot_0x8": SWAP}))
    out.append(dict(memory={**have, **alt}, returns={"coex_schm_init": 1, "cb_8": 44}, calls={"coex_schm_init": SWAP},
                    note="scheme init swaps the adapter table: the log tick and the mutex delete go through the new one"))
    out.append(dict(memory={**have, **alt}, returns={"coex_schm_init": 1, "coa_slot_0x2c": 5}, calls={"coa_slot_0x2c": SWAP}))
    second = {0x300 + 0x2C: fn("cb_18"), 0x300 + 0x0C: fn("cb_19")}             # round 9: see ALT2
    out.append(dict(memory={**none, **second}, returns={"coa_slot_0x8": 0, "cb_18": 34}, calls={"coa_slot_0x8": SWAP},
                    note="mutex creation fails and swaps the adapter table, with another tick function in the new table"))
    out.append(dict(memory={**have, **second}, returns={"coex_schm_init": 1, "cb_18": 45}, calls={"coex_schm_init": SWAP},
                    note="scheme init swaps the adapter table, with other functions in the new table"))
    out.append(dict(memory={**have, **second}, returns={"coex_schm_init": 1, "coa_slot_0x2c": 6}, calls={"coa_slot_0x2c": SWAP},
                    note="the log tick swaps the adapter table, with another delete function in the new table"))
    return out


def osi_init_cases():
    alt = {0x300 + 0x2C: fn("cb_8")}
    text = {0x40: b"rom-1.2\0"}
    out = [dict(memory={**text, "coexist_funcs": u32(0x3FC01000)}, returns={"esp_coex_rom_version_get": ptr(0x40)}, note="already set up"),
           dict(memory={**text, "coexist_funcs": u32(0)}, returns={"esp_coex_rom_version_get": ptr(0x40), "coa_slot_0x24": ptr(0x500)}),
           dict(memory={**text, "coexist_funcs": u32(0)}, returns={"esp_coex_rom_version_get": ptr(0x40), "coa_slot_0x24": ptr(0x504)}, seed=5),
           dict(memory={**text, "coexist_funcs": u32(0)}, returns={"esp_coex_rom_version_get": ptr(0x40), "coa_slot_0x24": 0, "coa_slot_0x2c": 8}),
           dict(memory={**text, **alt, "coexist_funcs": u32(0)}, calls={"coa_slot_0x24": SWAP},
                returns={"esp_coex_rom_version_get": ptr(0x40), "coa_slot_0x24": 0, "cb_8": 9}),
           dict(memory={**text, "coexist_funcs": u32(0)}, returns={"esp_coex_rom_version_get": ptr(0x40), "coa_slot_0x24": ptr(0x500)},
                calls={"coex_rom_data_init": [("POKE", "coexist_funcs", u32(0x3FC02000))]},
                note="coexist_funcs is read after coex_rom_data_init returns")]
    out.append(dict(memory={**text, 0x300 + 0x2C: fn("cb_18"), "coexist_funcs": u32(0)}, calls={"coa_slot_0x24": SWAP},
                    returns={"esp_coex_rom_version_get": ptr(0x40), "coa_slot_0x24": 0, "cb_18": 10},
                    note="the allocation fails and swaps the adapter table, with another tick function in the new table (round 9: see ALT2)"))
    return out


def extern_pti_cases():
    rows = [(0, 0, 0, 0, 0, 0), (1, 2, 3, 4, 5, 6), (0xF, 0xF, 0xF, 0xF, 0xF, 0xF), (0x10, 0x10, 0x10, 0x10, 0x10, 0x10),
            (0xFFFFFFFF,) * 6, (0x123, 0x456, 0x789, 0xABC, 0xDEF, 0x135), (0xA5, 0x5A, 0xC3, 0x3C, 0x96, 0x69), (0x80, 0x40, 0x20, 0x18, 0x14, 0x12)]
    out = []
    for i, row in enumerate(rows):
        out += [dict(args=row, seed=i), dict(args=row, mmio=0), dict(args=row, mmio=0xFFFFFFFF)]
        out.append(dict(args=row, reads={0x60035120: [0xFFFFFFFF]}, note="the register reads all-ones whatever was written"))
        out.append(dict(args=row, reads={0x60035120: [0x11111111 * (k + 1 + i) & 0xFFFFFFFF for k in range(6)]}))
    return out


FIELDS = {"coex_schm_env+6": u16(0x00F1), "coex_schm_env+8": u16(0x0F02), "coex_schm_env+10": u16(0xF004),
          "coex_schm_env+56": u16(0x0FF8), "coex_schm_env+60": u16(0x8010)}
STATUS = (0x0001, 0x0002, 0x0004, 0x0008, 0x0010, 0x00F0, 0x0F00, 0xF000, 0xFFFF, 0, 0x10000, 0x1FFFF, 0x8000)


def bit_clear_cases():
    out = [dict(args=(0, 1), returns={"coex_schm_lock": held}, memory=FIELDS) for held in (0x103, 0xFFFFFFFF)]
    for kind in (0, 1, 2, 3, 4, 5, 6, 0xFFFFFFFF, 0x80000000):
        for i, status in enumerate(STATUS):
            out.append(dict(args=(kind, status), returns={"coex_schm_lock": 0}, memory=FIELDS, seed=i))
    ones = {key: u16(0xFFFF) for key in FIELDS}             # every bit of every field set, so each cleared bit shows
    for kind in range(5):
        out += [dict(args=(kind, status), returns={"coex_schm_lock": 0}, memory=ones) for status in (0x0001, 0x8000, 0x00EF, 0xFF00)]
    return out


def bit_set_cases():
    out = [dict(args=(0, 1), returns={"coex_schm_lock": held}, memory=FIELDS) for held in (0x103, 0xFFFFFFFF)]
    for kind in (0, 1, 2, 3, 4, 5, 0xFFFFFFFF):
        for i, status in enumerate(STATUS):
            out.append(dict(args=(kind, status), returns={"coex_schm_lock": 0, "coex_schm_is_loop_allowed": [i & 1, (i >> 1) & 1]},
                            memory=FIELDS, seed=i))
    # the phase restart: needs a change, loops not allowed before and allowed after, and a bt status of 1, 2 or 64
    for bt in (1, 2, 64, 0, 3, 63, 65, 0x101, 0x40 | 0x8000):
        for before, after in ((0, 1), (0, 0), (1, 1), (1, 0)):
            for kind, status in ((1, 0x0010), (2, 0x0001), (1, 0x0002)):
                out.append(dict(args=(kind, status), memory={**FIELDS, "coex_schm_env+6": u16(bt)},
                                returns={"coex_schm_lock": 0, "coex_schm_is_loop_allowed": [before, after]}))
    out.append(dict(args=(0, 0x40), memory={**FIELDS, "coex_schm_env+6": u16(0)},
                    returns={"coex_schm_lock": 0, "coex_schm_is_loop_allowed": [0, 1]}, note="setting bt status 64 itself restarts the phase"))
    out.append(dict(args=(1, 0x0010), memory={**FIELDS, "coex_schm_env+6": u16(3)},
                    returns={"coex_schm_lock": 0, "coex_schm_is_loop_allowed": [0, 1]},
                    calls={"coex_schm_unlock": [("POKE", "coex_schm_env+6", u16(1))]},
                    note="the bt status changes as soon as the lock is released: retail reads it after the unlock"))
    for bt in (0x8001, 0x8002, 0x8000):
        out.append(dict(args=(1, 0x0010), memory={**FIELDS, "coex_schm_env+6": u16(bt)},
                        returns={"coex_schm_lock": 0, "coex_schm_is_loop_allowed": [0, 1]},
                        note="bt status minus 1 is compared as 16 bits: 0x8001 and 0x8002 are not 1 and 2"))
    # Round 9: a second and a third value for the status fields the body loads after coex_schm_is_loop_allowed (+8, +10,
    # +60, +56; the other cases hold FIELDS there).  All clear is the .bss state before any status is set; all set is
    # what this body leaves after it has OR-ed in every bit (0x37, 0x4b, 0x5f, 0x73, 0x87 store field | status).
    for value in (0, 0xFFFF):
        memory = {key: u16(value) for key in FIELDS}
        for kind in (1, 2, 3, 4):
            for status in (0x0001, 0x8000):
                out.append(dict(args=(kind, status), returns={"coex_schm_lock": 0, "coex_schm_is_loop_allowed": [0, 0]}, memory=memory,
                                note="every status field clear" if not value else "every status field all ones"))
    return out


def api_bit_cases(callee):
    out = [dict(args=(0, 8), returns={"coa_slot_0x2c": 100})]
    rows = [(1, s) for s in (8, 16, 32, 0, 1, 24, 40, 64, 0x108, 0x10, 0xFFFFFFFF, 9, 33)]
    rows += [(2, s) for s in (16, 32, 0, 48, 1, 0x110, 17, 0x30, 0xFFFFFFFF, 0x80000010)]
    rows += [(4, s) for s in (1, 0, 2, 0x101, 0xFFFFFFFF)]
    rows += [(k, s) for k in (3, 5, 0x100, 0xFFFFFFFF, 0x80000001) for s in (0, 1, 0x1234)]
    for i, (kind, status) in enumerate(rows):
        out.append(dict(args=(kind, status), returns={"coa_slot_0x2c": 200 + i, callee: i}, seed=i))
    return out


def scheme_bytes(count, period, phases):
    return u8(count) + u8(period) + b"".join(bytes(phase) for phase in phases)


PHASES = ((3, 0, 0, 0), (5, 1, 0, 0), (7, 0, 1, 0), (9, 0, 0, 1), (11, 1, 1, 1), (2, 0, 0, 0))


def change_phase_cases():
    def case(restart, count=4, index=0, bt=0, allowed=(1, 1), held=0, interval=10, period=3, phases=PHASES, cb0=fn("cb_2"),
             cb1=fn("cb_7"), null=False, **more):
        memory = {"coex_schm_env": u32(0) if null else ptr(0x100), 0x100: scheme_bytes(count, period, phases), "coex_schm_env+4": u8(index),
                  "coex_schm_env+6": u16(bt), "coex_schm_env+12": u32(interval), "coex_schm_env+52": cb0, "coex_schm_env+20": cb1}
        return dict(args=(restart,), memory=memory, returns={"coex_schm_lock": held, "coex_schm_is_loop_allowed": list(allowed)}, **more)
    out = [case(0, held=0x103), case(1, held=0xFFFFFFFF), case(0, null=True), case(1, null=True)]
    for restart in (0, 1, 2, 0x100, 0xFFFFFFFF):
        for count, index in ((4, 0), (4, 1), (4, 2), (4, 3), (4, 4), (1, 0), (2, 0), (2, 1), (6, 4), (6, 5), (4, 0xFF), (0, 0)):
            out.append(case(restart, count, index, bt=1 if (count + index) & 1 else 64))
    for bt in (0, 1, 2, 3, 63, 64, 65, 0x101, 0x8040, 0xFFFF):
        for allowed in ((1, 1), (0, 0), (1, 0), (0, 1)):
            out.append(case(0, 4, 3, bt=bt, allowed=allowed))                 # at the last phase: wrap or stop
            out.append(case(0, 2, 0, bt=bt, allowed=allowed))                 # stepping onto the last phase
            out.append(case(1, 1, 0, bt=bt, allowed=allowed))                 # restart of a one-phase scheme
    for interval, period in ((0, 3), (1, 0), (0xFFFFFFFF, 0xFF), (0x10000, 0x80), (7, 1)):
        out.append(case(0, 4, 0, interval=interval, period=period))
    for cb0, cb1 in ((u32(0), u32(0)), (fn("cb_2"), u32(0)), (u32(0), fn("cb_7")), (fn("cb_7"), fn("cb_2"))):
        for index in range(5):
            out.append(case(0, 6, index, cb0=cb0, cb1=cb1))
        out.append(case(0, 4, 3, bt=0, cb0=cb0, cb1=cb1))                     # refused: no callback at all
    phases = ((1, 0, 0, 0), (1, 2, 0, 0), (1, 0, 0x80, 0), (1, 0, 0, 0xFF), (1, 0xFF, 0xFF, 0xFF))
    for index in range(5):
        out.append(case(1 if index == 4 else 0, 5, (index - 1) % 5, phases=phases))
    out.append(case(0, 4, 0, calls={"coa_slot_0x34": [("POKE", "coex_schm_env+4", u8(2))]},
                    note="the phase index is read again after the timer is disarmed"))
    out.append(case(0, 130, 127, phases=((1, 0, 0, 0),) * 130, note="stepping to phase 128: the stored index keeps bit 7"))
    out.append(case(0, 4, 0, calls={"coa_slot_0x34": [("POKE", "coex_schm_env+4", u8(255))]},
                    note="the index read after the timer is disarmed is 255: plus 1 it wraps to phase 0 as a byte"))
    other = {0x180: scheme_bytes(4, 3, ((1, 1, 1, 1),) * 6)}
    out.append(case(0, 4, 0, calls={"coa_slot_0x40": [("POKE", "coex_schm_env+4", u8(3))]},
                    note="the phase index is read again after the timer is armed"))
    for index in (0, 1, 2):
        extra = case(0, 4, index, calls={"coa_slot_0x40": [("POKE", "coex_schm_env", ptr(0x180))]},
                     note="the scheme is read again after the timer is armed")
        extra["memory"].update(other)
        out.append(extra)
    out.append(case(0, 4, 0, calls={"coex_schm_unlock": [("POKE", "coex_schm_env+52", u32(0))]}, note="the callbacks were read under the lock"))
    # Round 9.  (a) A second value for every phase byte the body loads after a call.  A phase is (duration, a, b, c):
    # the callback at +52 is called if a is not zero (0xbb), the one at +20 if b is not zero (0xc3) or, b being zero,
    # if c is not (0xc8).  So 0 and non-zero are the values the code tells apart, c is loaded only when b is zero, and
    # what b or c does shows only when the other is zero.  The flags are loaded after one of three calls, depending
    # on how the body gets there; each phase is stepped onto in each way with all three flags clear, and with the
    # timer armed also as (1, 0, 1) and (0, 1, 0).  A duration is a factor of the timer value (0xa0): any byte.
    def onto(way, phase, flags, **more):
        phases = tuple((20 + i,) + flags if i == phase else row for i, row in enumerate(PHASES)) + ((1, 0, 0, 0),)
        start = dict(restart=1, index=phase) if phase == 0 else dict(restart=0, index=phase - 1)
        if way == "armed":                              # not the last phase: the flags are read after coa_slot_0x40
            return case(count=7, bt=64, phases=phases, note=f"onto phase {phase} with flags {flags}, timer armed", **start, **more)
        if way == "status":                             # the last phase and a bt status that allows no loop: after coa_slot_0x34
            return case(count=phase + 1, bt=0, phases=phases, note=f"onto the last phase {phase} with flags {flags}, no loop for this status",
                        **start, **more)
        return case(count=phase + 1, bt=64, allowed=(0, 0), phases=phases,                 # the loop is refused: after the second question
                    note=f"onto the last phase {phase} with flags {flags}, loop refused", **start, **more)
    for phase in range(6):
        out += [onto(way, phase, (0, 0, 0)) for way in ("armed", "status", "refused")]
        out += [onto("armed", phase, flags) for flags in ((1, 0, 1), (0, 1, 0))]
    for flags in ((0, 0, 0), (1, 0, 1), (0, 1, 0)):
        for index in (0, 1):
            extra = case(0, 4, index, calls={"coa_slot_0x40": [("POKE", "coex_schm_env", ptr(0x180))]},
                         note=f"the scheme is read again after the timer is armed: a second scheme with flags {flags}")
            extra["memory"].update({0x180: scheme_bytes(4, 3, ((2,) + flags,) * 6)})
            out.append(extra)
    for row in ((5, 1, 0, 1), (5, 0, 1, 0)):
        out.append(case(0, 130, 127, phases=((1, 0, 0, 0),) * 128 + (row, (1, 0, 0, 0)), note=f"stepping to phase 128, which is {row}"))
    # (c) Both coex_schm_is_loop_allowed calls are made only when the first returns non-zero on a one-phase scheme;
    # every such case answered 1 and 1.  Here the first call allows the loop and the second refuses it, so the phase
    # restarts and the timer stays unarmed: a body that decides the second question with the first answer arms it.
    for bt in (1, 2, 64):
        out.append(case(0, 1, 0, bt=bt, allowed=(1, 0), note="loop allowed at the first question and refused at the second"))
    # (d) The scheme pointer is read once under the lock and kept in a register for the count (0x6f), the period (0x8d)
    # and the duration (0x98), while coex_schm_env+0 itself is loaded again at 0xae for the flags.  Here the pointer
    # changes while the timer is disarmed: retail arms the timer from the old scheme and reads the flags of the new one.
    for index in (0, 1):
        extra = case(0, 4, index, calls={"coa_slot_0x34": [("POKE", "coex_schm_env", ptr(0x180))]},
                     note="the scheme pointer changes while the timer is disarmed: count, period and duration come from the old scheme")
        extra["memory"].update({0x180: scheme_bytes(6, 7, ((13, 1, 0, 1), (17, 0, 1, 1), (19, 1, 1, 0), (23, 0, 0, 0), (29, 1, 1, 1), (31, 0, 1, 0)))})
        out.append(extra)
    return out


def status_states():
    """The pool for coex_schm_status_change: its five status words over the bit patterns its decision
    tree tests (wifi +6: bits 0..2; +56: bits 0, 1; ble +8: bits 1, 3, 4, 5; bt +10: bits 0..7;
    +60: zero, one, more), plus words with other bits set."""
    wifi = (0, 1, 2, 4, 3, 5, 6, 7, 8, 0xFFF8, 0xFFFF)
    external = (0, 1, 2, 3, 0xFFFC)
    ble = tuple(b1 << 1 | b3 << 3 | b4 << 4 | b5 << 5 for b5 in (0, 1) for b4 in (0, 1) for b3 in (0, 1) for b1 in (0, 1)) + (
        0x40, 0x01, 0x04, 0xFFC5, 0xFFFF)
    bt = (0,) + tuple(1 << bit for bit in range(8)) + tuple(1 << a | 1 << b for a in range(8) for b in range(a)) + (
        0xFF, 0x100, 0x8000, 0xFF00, 0xFFFF, 0x7F, 0xF7)
    other = (0, 1, 2, 0xFFFF)
    for e in external:
        for w in wifi:
            for l in ble:
                for o in other:
                    for t in bt:
                        yield dict(memory={"coex_schm_env+6": u16(w), "coex_schm_env+8": u16(l), "coex_schm_env+10": u16(t),
                                           "coex_schm_env+56": u16(e), "coex_schm_env+60": u16(o)})


def status_change_cases():
    from .. import case_search
    return case_search.load("coex_schm_status_change")


SEARCH = {"coex_schm_status_change": status_states}
TARGETS = {
    "coex_pre_init": dict(
        member="coexist_api.o", ret="int", params="void", cases=pre_init_cases, contract="libcoexist_reversion_git points to a string.",
        declarations="extern const char *libcoexist_reversion_git;\nextern int coexist_printf(const char *format, ...);\n"
                     "extern int coex_core_pre_init(void);"),
    "coex_schm_flexible_period_set": dict(
        member="coexist_scheme.o", ret="int", params="uint8_t period", contract="Any value.", declarations=coexist.DECL_SCHM,
        cases=lambda: locked_store_cases((0, 1, 0x80, 0xFF, 0x1FF, 0xFFFFFF00))),
    "coex_register_wifi_channel_change_callback": dict(
        member="coexist_scheme.o", ret="int", params="void (*callback)(uint8_t, uint8_t)", contract="Any pointer.",
        declarations=coexist.DECL_SCHM, cases=lambda: locked_store_cases((0, 0x40380123, 0xFFFFFFFF))),
    "coex_core_register_start_cb": dict(
        member="coexist_core.o", ret="int", params="void (*callback)(void)", contract="Any pointer.", declarations=DECL_CORE,
        cases=lambda: locked_store_cases((0, 0x40380123, 0xFFFFFFFF), "coex_core_lock")),
    "ic_stop_extern_coex": dict(
        member="external_coex.o", ret="void", params="void", cases=stop_cases, contract="None.",
        smoke=SMOKE / "ic_stop_extern_coex.c",
        declarations="extern int coex_schm_status_bit_clear(uint32_t type, uint32_t status);\nextern void coex_core_disable(void);\n"
                     "extern void hal_clr_extern_pti(void);\nextern void hal_disable_extern_coex(void);"),
    "coex_rom_data_init": dict(
        member="coexist_param.o", ret="void", params="void", cases=rom_data_cases, contract="None.",
        smoke=SMOKE / "coex_rom_data_init.c",
        declarations="extern uint8_t bss_s_coex_rom_data_init;   /* retail static flag */\n"
                     "extern void *coex_env_ptr, *coex_schm_env_ptr, *coex_pti_tab_ptr, *g_coex_param_ptr;   /* ROM data */\n"
                     "extern uint32_t coex_env[4];\nextern uint8_t coex_schm_env[64], coex_pti_tab[43];\nextern uint32_t g_coex_param[5];"),
    "coex_core_disable": dict(
        member="coexist_core.o", ret="int", params="void", cases=disable_cases, contract="None.",
        survivors={0x10: dict(mutant="821900", cls="equivalent", argument=WIDE),       # l8ui a8, a9, 0 -> l16ui
                   0x15: dict(mutant="808084", cls="equivalent",                        # extui a8, a8, 0, 8 -> extui a8, a8, 0, 9
                              argument="a8 is the byte l8ui loaded, minus 1: -1 or 0..254. A 9-bit field differs from the 8-bit one "
                                       "only in bit 8, which is set only for -1, giving 0x1FF instead of 0xFF. s8i then stores the low "
                                       "byte, 0xFF for both; beqi a8, 1 is false for both; and on both paths the next use of a8 is the "
                                       "l32r that overwrites it (0x21 or 0x26).")},
        declarations=DECL_CORE + "\nextern uint8_t bss_coex_enabled_ref;   /* retail static coex_enabled_ref */"),
    "coex_core_enable": dict(
        member="coexist_core.o", ret="int", params="void", cases=enable_cases, callees={"cb_0": "", "cb_3": ""},
        survivors={
            0x10: dict(mutant="821300", cls="equivalent", argument=WIDE),              # l8ui a8, a3, 0 -> l16ui
            0x1b: dict(mutant="e62809", cls="equivalent",                               # bgeui a8, 2 -> bgei a8, 2
                       argument="a8 is the result of extui a8, a8, 0, 8 two instructions earlier, so 0 <= a8 <= 255: non-negative, "
                                "where bgeui and bgei compare with 2 identically, for every memory content."),
        },
        contract="coex_env+12 is NULL or a callable start callback.",
        declarations=DECL_CORE + "\nextern uint8_t bss_coex_enabled_ref;   /* retail static coex_enabled_ref */"),
    "coex_wifi_channel_set": dict(
        member="coexist_scheme.o", ret="int", params="uint8_t primary, uint8_t secondary", cases=channel_set_cases,
        callees={"cb_2": "ii", "cb_7": "ii"}, contract="coex_schm_env+28 is NULL or a callable callback.", declarations=coexist.DECL_SCHM),
    "esp_coex_adapter_funcs_md5_check": dict(
        member="coexist_api.o", ret="int", params="const char *md5", cases=lambda: md5_cases("g_coex_adapter_funcs_md5"),
        contract="md5 is NULL or a string; g_coex_adapter_funcs_md5 points to a string.",
        declarations="extern const char *g_coex_adapter_funcs_md5;\nextern size_t strlen(const char *);\n"
                     "extern int strncmp(const char *, const char *, size_t);\nextern int coexist_printf(const char *format, ...);"),
    "esp_coex_i154_funcs_md5_check": dict(
        member="coexist_api.o", ret="int", params="const char *md5", cases=lambda: md5_cases("g_coex_i154_funcs_md5"),
        contract="md5 is NULL or a string; g_coex_i154_funcs_md5 points to a string.",
        declarations="extern const char *g_coex_i154_funcs_md5;\nextern size_t strlen(const char *);\n"
                     "extern int strncmp(const char *, const char *, size_t);\nextern int coexist_printf(const char *format, ...);"),
    UNLOCK: dict(
        member="coexist_core.o", ret="void", params="void", cases=unlock_cases,
        callees={"cb_4": "", "cb_5": "ip4", "cb_6": "i", "cb_14": "", "cb_15": "ip4", "cb_16": "i"},
        smoke=SMOKE / "coex_core_unlock_isra_0.c",
        contract="coex_env+0 is NULL or a mutex handle.", declarations="extern uint32_t coex_env[4];\n" + coexist.DECL_COA),
    "esp_coex_adapter_register": dict(
        member="coexist_api.o", ret="int", params="void *funcs", cases=register_cases,
        contract="funcs is NULL or points to an adapter table of at least 80 bytes.",
        declarations="extern void *g_coa_funcs_p;\nextern int puts(const char *);\nextern int coexist_printf(const char *format, ...);"),
    "coex_schm_register_callback": dict(
        member="coexist_scheme.o", ret="int", params="uint32_t type, void *callback", cases=register_callback_cases,
        contract="Any arguments.", declarations=coexist.DECL_SCHM),
    "coex_schm_curr_phase_idx_set": dict(
        member="coexist_scheme.o", ret="int", params="int index", cases=phase_idx_set_cases, callees={"cb_2": "i", "cb_7": "i"},
        survivors={
            0x29: dict(mutant="203230", cls="equivalent",                               # or a3, a2, a2 -> xor a3, a2, a2
                       argument="Reached only after beqz a10 was taken with a2 = a10, so a2 = 0, and nothing writes a2 in between: "
                                "a2 | a2 = 0, and a2 ^ a2 = 0 for any a2."),
            0x36: [dict(mutant="6cf2", cls="equivalent",                                # movi.n a2, -1 -> movi.n a2, -17
                        argument="From here a2 is read only by bnez a2 after the unlock (the callback call that reads a2 is behind "
                                 "that branch's fall-through, a2 = 0). -1 and -17 are both non-zero, the branch goes to movi.n a2, -1 "
                                 "at 0x10, which overwrites a2 before the return."),
                   dict(mutant="7ce2", cls="equivalent",                                # movi.n a2, -1 -> movi.n a2, -2
                        argument="From here a2 is read only by bnez a2 at 0x40 after the unlock (the callback call that reads a2 is "
                                 "behind that branch's fall-through, where a2 = 0). -1 and -2 are both non-zero, so the branch goes to "
                                 "movi.n a2, -1 at 0x10 in both runs, which overwrites a2 before the return.")],
        },
        contract="coex_schm_env+0 is NULL or points to a scheme; coex_schm_env+20 is NULL or a callable callback.",
        declarations=coexist.DECL_SCHM),
    "coex_schm_init": dict(
        member="coexist_scheme.o", ret="int", params="void", cases=schm_init_cases,
        callees={"coa_slot_0x8": "ii", "coa_slot_0x2c": "", "coa_slot_0x3c": "iii", "cb_8": "", "cb_9": "iii", "cb_18": "", "cb_19": "iii"},
        contract="None.",
        declarations="extern uint8_t coex_schm_env[64];\nextern const uint8_t coex_schm_all_default[];\n"
                     "extern void coex_schm_timeout_process(void);   /* retail static function */\n"
                     "extern char dram1_7[];   /* retail format string in .dram1.7 */\n"
                     "extern int coexist_printf(const char *format, ...);\n" + coexist.DECL_COA),
    "ic_set_extern_coex": dict(
        member="external_coex.o", ret="int", params="uint32_t unused, uint32_t in_pin, uint32_t out_pin", cases=set_extern_cases,
        callees={"hal_set_extern_coex_gpio": "i", "hal_set_extern_pti": "iiiiii", "hal_enable_extern_coex": ""}, contract="Any arguments.",
        declarations="extern int coex_core_enable(void);\nextern int coex_schm_status_bit_set(uint32_t type, uint32_t status);\n"
                     "extern void hal_set_extern_coex_gpio(uint32_t value);\n"
                     "extern void hal_set_extern_pti(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);\n"
                     "extern void hal_enable_extern_coex(void);"),
    "coex_hw_debug_matrix_config": dict(
        member="coexist_hw.o", ret="int", params="uint32_t event", cases=matrix_config_cases,
        smoke=SMOKE / "coex_hw_debug_matrix_config.c",
        survivors={0xa: dict(mutant="cc63", cls="equivalent",                             # bnez.n a2 -> bnez.n a3
                             argument="a3 was copied from a2 by mov.n a3, a2 two instructions earlier and neither register is written "
                                      "in between (the instruction between loads a8), so both branches test the same value.")},
        callees={"coa_slot_0x44": "iii", "coa_slot_0x2c": "", "cb_8": "", "cb_18": ""}, contract="Any event.",
        declarations="extern char dram1_4[];   /* retail format string in .dram1.4 */\n"
                     "extern int coexist_printf(const char *format, ...);\n" + coexist.DECL_COA),
    "coex_wifi_channel_get": dict(
        member="coexist_scheme.o", ret="int", params="uint8_t *primary, uint8_t *secondary", cases=channel_get_cases,
        survivors={
            0x3: [dict(mutant="1c18", cls="equivalent",                                 # movi.n a8, 1 -> movi.n a8, 17
                       argument="a8 (1 or 17) is only ever tested for zero: moveqz copies it to a9 when primary is NULL and bnez a9 then "
                                "takes the error path, where l32r overwrites a2 (= extui of a9) before any read; otherwise movnez clears "
                                "a8 or leaves it, and beqz.n a8 tests it. Both paths then overwrite a8 with l32r. 1 and 17 are both non-zero."),
                  dict(mutant="0c28", cls="equivalent",                                 # movi.n a8, 1 -> movi.n a8, 2
                       argument="a8 (1 or 2) is only ever tested for zero: moveqz copies it to a9 when primary is NULL and bnez a9 then "
                                "takes the error path, where l32r at 0x19 overwrites a2 (= extui of a9) before any read; otherwise a9 "
                                "is 0, movnez replaces a8 by a2 = 0 or leaves it, and beqz.n a8 tests it. Both paths then overwrite a8 "
                                "with l32r. 1 and 2 are both non-zero.")],
            0xe: dict(mutant="902174", cls="equivalent",                                # extui a2, a9, 0, 8 -> extui a2, a9, 1, 8
                      argument="a9 is 0, or 1 when primary is NULL (moveqz of the constant 1). For 0 both fields are 0. For 1 the "
                               "fields are 1 and 0, but then bnez a9 at 0x11 takes the error path, where l32r at 0x19 overwrites a2 "
                               "before any read. On the other path a2 = 0 in both runs."),
            0x3d: dict(mutant="a02a30", cls="equivalent",                               # or a2, a10, a10 -> xor a2, a10, a10
                       argument="If a10 != 0 the next bnez a10 goes to movi.n a2, -1, which overwrites a2 before any read. If a10 = 0, "
                                "a10 | a10 and a10 ^ a10 are both 0."),
        },
        callees={"coa_slot_0x2c": ""}, contract="Each pointer is NULL or writable.",
        declarations=coexist.DECL_SCHM + "\nextern char dram1_6[];   /* retail format string in .dram1.6 */\n"
                     "extern const char rodata___func___0[];   /* retail __func__ string */\n"
                     "extern int coexist_printf(const char *format, ...);\n" + coexist.DECL_COA),
    "coex_core_pre_init": dict(
        member="coexist_core.o", ret="int", params="void", cases=core_pre_init_cases,
        callees={"coa_slot_0x8": "ii", "coa_slot_0x2c": "", "coa_slot_0xc": "i", "coex_schm_init": "", "coex_rom_osi_funcs_init": "",
                 "cb_8": "", "cb_9": "i", "cb_18": "", "cb_19": "i"},
        contract="None.",
        declarations=DECL_CORE + "\nextern int coex_schm_init(void);\nextern int coex_rom_osi_funcs_init(void);\n"
                     "extern char dram1_7[], dram1_8[];   /* retail format strings */\n"
                     "extern int coexist_printf(const char *format, ...);\n" + coexist.DECL_COA),
    "coex_rom_osi_funcs_init": dict(
        member="coexist_param.o", ret="int", params="void", cases=osi_init_cases,
        callees={"esp_coex_rom_version_get": "", "coex_rom_data_init": "", "coa_slot_0x24": "i", "coa_slot_0x2c": "", "cb_8": "", "cb_18": ""},
        contract="esp_coex_rom_version_get returns a string.",
        declarations="extern const char *esp_coex_rom_version_get(void);\nextern void coex_rom_data_init(void);\n"
                     "extern void *coexist_funcs;   /* ROM data: the table this function allocates and fills */\n"
                     "extern char dram1_1[];   /* retail format string in .dram1.1 */\n"
                     "extern int coexist_printf(const char *format, ...);\n" + coexist.DECL_COA),
    "hal_set_extern_pti": dict(
        member="hal_external_coexist.o", ret="void", cases=extern_pti_cases, callees={"hal_coex_set_wait_time": "ii"},
        survivors={
            0x39: dict(mutant="903330", cls="equivalent", argument='a3 = (argument << 8) & (15 << 8) has only bits 11:8; a9 = (register word) & 0xfffff0ff has those bits clear whatever the register read returned. No bit in common, so or and xor agree.'),
            0x4f: dict(mutant="302230", cls="equivalent",
                       argument="a2 = extui(argument << 4, 0, 8) has only bits 7:4 (the shift cleared bits 3:0); a3 = (register word) & -241 "
                                "has bits 7:4 clear whatever the register read returned. No bit in common, so or and xor agree."),
            0x64: dict(mutant="402230", cls="equivalent",
                       argument="a2 = (register word) & -16 has bits 3:0 clear whatever was read; a4 = extui a4, a4, 0, 4 has only bits 3:0. "
                                "No bit in common, so or and xor agree."),
            0x85: dict(mutant="205530", cls="equivalent", argument='a5 = (argument << 24) & (15 << 24) has only bits 27:24; a2 = (register word) & 0xf0ffffff has those bits clear whatever the register read returned. No bit in common, so or and xor agree.'),
            0xa3: dict(mutant="206630", cls="equivalent", argument='a6 = (argument << 20) & (15 << 20) has only bits 23:20; a2 = (register word) & 0xff0fffff has those bits clear whatever the register read returned. No bit in common, so or and xor agree.'),
            0xbe: dict(mutant="207730", cls="equivalent", argument='a7 = (argument << 16) & (15 << 16) has only bits 19:16; a2 = (register word) & 0xfff0ffff has those bits clear whatever the register read returned. No bit in common, so or and xor agree.'),
        },
        params="uint32_t f1, uint32_t f2, uint32_t f0, uint32_t f6, uint32_t f5, uint32_t f4", contract="Any arguments.",
        declarations="extern void hal_coex_set_wait_time(uint32_t first, uint32_t second);"),
    "coex_schm_status_bit_clear": dict(
        member="coexist_scheme.o", ret="void", params="uint32_t type, uint32_t status", cases=bit_clear_cases,
        callees={"coex_schm_status_change": ""}, contract="Any arguments.",
        declarations=coexist.DECL_SCHM + "\nextern void coex_schm_status_change(void);   /* retail static function */"),
    "coex_schm_status_bit_set": dict(
        member="coexist_scheme.o", ret="void", params="uint32_t type, uint32_t status", cases=bit_set_cases,
        callees={"coex_schm_status_change": "", "coex_schm_is_loop_allowed": "", "coex_schm_change_phase": "i"}, contract="Any arguments.",
        survivors={
            0x8a: dict(mutant="1c14", cls="outside-domain", limit="loop_allowed_boolean",          # movi.n a4, 1 -> movi.n a4, 17
                       argument="a4 (the 'changed' flag) is read by beqz a4, where 1 and 17 are both non-zero, and by bnone a4, a5 with "
                                "a5 = (first coex_schm_is_loop_allowed result) ^ 1. For a result of 0 or 1, a5 is 1 or 0 and 17 & a5 = 1 & a5. "
                                "A result with bit 4 set (17, say) would make a5 = 16, which 17 sees and 1 does not."),
            0x9d: dict(mutant="1c13", cls="equivalent",                                         # movi.n a3, 1 -> movi.n a3, 17
                       argument="a3 is read only by xor a5, a5, a3 (it is reloaded by l16ui before its next use), and a5 only by "
                                "bnone a4, a5. a4 is 0 or 1 on every path (the lock result 0, movi.n a4, 0 or movi.n a4, 1), so only bit 0 "
                                "of a5 matters, and bit 0 of x ^ 17 equals bit 0 of x ^ 1 for every x."),
            0x9f: dict(mutant="205530", cls="outside-domain", limit="loop_allowed_boolean",        # xor a5, a5, a3 -> xor a5, a5, a2
                       argument="Retail computes a5 = before ^ 1, the mutant a5 = before ^ after (a2 holds the second "
                                "coex_schm_is_loop_allowed result). Both then return unless a4 & a5 is non-zero and after is non-zero. "
                                "With after = 1 the two a5 are equal; with after = 0 both return (at bnone or at beqz.n a2) and nothing "
                                "observable lies between the two tests. A result other than 0 or 1 (after = 2) separates them."),
            0xb8: dict(mutant="a62202", cls="equivalent", argument="a2 is the result of extui ..., 0, 16 just before, so it is in 0..65535: non-negative, where bltui and blti compare with 2 identically."),                    # bltui a2, 2 -> blti a2, 2
        },
        declarations=coexist.DECL_SCHM + "\nextern void coex_schm_status_change(void);          /* retail static function */\n"
                     "extern uint32_t coex_schm_is_loop_allowed(void);    /* retail static function */\n"
                     "extern int coex_schm_change_phase(uint32_t restart);  /* retail static function */"),
    "esp_coex_status_bit_clear": dict(
        member="coexist_api.o", ret="int", params="uint32_t type, uint32_t status", cases=lambda: api_bit_cases("coex_schm_status_bit_clear"),
        callees={"coa_slot_0x2c": ""}, contract="Any arguments.",
        declarations="extern int coex_schm_status_bit_clear(uint32_t type, uint32_t status);\n"
                     "extern char dram1_5[], dram1_6[], dram1_7[], dram1_8[];   /* retail format strings */\n"
                     "extern int coexist_printf(const char *format, ...);\n" + coexist.DECL_COA),
    "esp_coex_status_bit_set": dict(
        member="coexist_api.o", ret="int", params="uint32_t type, uint32_t status", cases=lambda: api_bit_cases("coex_schm_status_bit_set"),
        callees={"coa_slot_0x2c": ""}, contract="Any arguments.",
        declarations="extern int coex_schm_status_bit_set(uint32_t type, uint32_t status);\n"
                     "extern char dram1_1[], dram1_2[], dram1_3[], dram1_4[];   /* retail format strings */\n"
                     "extern int coexist_printf(const char *format, ...);\n" + coexist.DECL_COA),
    "coex_schm_change_phase": dict(
        member="coexist_scheme.o", ret="int", params="uint32_t restart", cases=change_phase_cases,
        smoke=SMOKE / "coex_schm_change_phase.c",
        callees={"coex_schm_is_loop_allowed": "", "coa_slot_0x34": "i", "coa_slot_0x40": "iii", "coex_dbg_output": "ii",
                 "cb_2": "i", "cb_7": "i"},
        survivors={0x34: dict(mutant="32a002", cls="equivalent",                         # movi a3, 1 -> movi a3, 2
                              argument="a10 is 0 here (bnez a10 at 0xd left otherwise), so movnez a3, a10, a5 makes a3 0, or leaves the "
                                       "constant: 1 or 2. extui keeps it, beqz a3 at 0x3d tests it for zero, the same for 1 and 2, and "
                                       "both successors overwrite a3 before reading it (0x46 or a3, a10, a10; 0xd0 mov.n a3, a2)."),
                   0x2e: dict(mutant="a6250e", cls="equivalent", argument="a5 is the result of extui ..., 0, 16 just before, so it is in 0..65535: non-negative, where bltui and blti compare with 2 identically."),          # bltui a5, 2 -> blti a5, 2
                   0x7f: dict(mutant="a62302", cls="equivalent", argument="a3 is the result of extui ..., 0, 16 just before, so it is in 0..65535: non-negative, where bltui and blti compare with 2 identically.")},         # bltui a3, 2 -> blti a3, 2
        contract="coex_schm_env+0 is NULL or points to a scheme whose phase table covers the phase index; the callbacks at "
                 "coex_schm_env+52 and +20 are NULL or callable.",
        declarations=coexist.DECL_SCHM + "\nextern uint32_t coex_schm_is_loop_allowed(void);   /* retail static function */\n"
                     "extern void coex_dbg_output(uint32_t, uint32_t);\n" + coexist.DECL_COA),
    "coex_schm_status_change": dict(
        member="coexist_scheme.o", ret="void", params="void", cases=status_change_cases,
        smoke=SMOKE / "coex_schm_status_change.c",
        contract="Any coex_schm_env status words.",
        survivors={
            0x2ad: dict(mutant="2cad", cls="equivalent",                                # movi.n a13, 58 -> movi.n a13, 42
                        argument="Reached only after bany a11, a2 (a2 = 16) fell through, so bit 4 of a11 is clear and a11 & 58 = a11 & 42 "
                                 "(the masks differ in bit 4 only). a13 is then compared with 2 and overwritten (movi.n a13, 32) before "
                                 "any other read."),
            0x4bc: dict(mutant="80bb20", cls="equivalent",                              # or a11, a11, a9 -> or a11, a11, a8
                        argument="The tests at 0x4c6 and 0x4cd choose between path A (0x4cf: the ble_default_bt_idle scheme for the wifi state) and path B (0x4f0), and B gives exactly A's result whenever the bt word a9 is 0 (each beqz a9 in B jumps to A's store) or the wifi word has none of bits 0..2 (both leave the default). Retail takes A only when (ble | bt) = 0, so its own choice never matters. With a8 (the address of coex_schm_env, never 0) or-ed in, a11 is never 0 and the mutant always takes B; where retail took A, bt = 0, so B gives the same. The registers the choice is computed in (a2, a11, a13, a14) are dead afterwards: every later use is preceded by a write, and a2 at the return is not a result, the function being void (its callers discard a10)."),
            0x4bf: [dict(mutant="1c1d", cls="equivalent",                               # movi.n a13, 1 -> movi.n a13, 17
                         argument='a13 = 1 or 17 is only copied to a2 by moveqz and possibly cleared by movnez; a2 and a13 are then only tested for zero (beqz.n), and 1 and 17 are both non-zero, so every branch goes the same way. The registers the choice is computed in (a2, a11, a13, a14) are dead afterwards: every later use is preceded by a write, and a2 at the return is not a result, the function being void (its callers discard a10).'),
                    dict(mutant="0c2d", cls="equivalent",                               # movi.n a13, 1 -> movi.n a13, 2 (nearest larger immediate)
                         argument='a13 = 1 or 2 is only copied to a2 by moveqz and possibly cleared by movnez; a2 and a13 are then only tested for zero (beqz.n), and 1 and 2 are both non-zero, so every branch goes the same way. The registers the choice is computed in (a2, a11, a13, a14) are dead afterwards: every later use is preceded by a write, and a2 at the return is not a result, the function being void (its callers discard a10).'),
                    dict(mutant="0c0d", cls="equivalent",                               # movi.n a13, 1 -> movi.n a13, 0 (nearest smaller immediate)
                         argument="The block is reached only by beqz a15 at +0x3bd, so a15 = 0 here. Retail: a2 = a15 = 0; moveqz a2, a13, a11 makes a2 = 1 when a11 (= ble | bt after the or at +0x4bc) is 0; beqz a2 then sends a11 != 0 to path B (+0x4f0) and a11 = 0 on, where movnez a13, a15, a14 clears a13 unless a14 - 1 = 0, so retail takes path A (+0x4cf) only when a11 = 0 and a14 = 1, and path B otherwise. Mutant: a13 = 0, so a2 stays 0 and the first beqz a2 always goes to B. The two differ only when a11 = 0, which means the bt word a9 = 0. On B with a9 = 0 every leaf matches A's: a12 != 0: beqz a9 at +0x4f2 jumps to A's store at +0x4d1; a12 = 0 and bit 1 of a10 set: beqz a9 at +0x50b jumps to A's store at +0x4dc; a12 = 0 and bit 1 clear: bbci a10, 2 at +0x521 returns exactly as A's bbci a10, 2 at +0x4e5, else beqz a9 at +0x524 jumps to A's store at +0x4e8. A and B each store one scheme pointer to coex_schm_env+0 (a8) and return, so the stores and the return state agree. a2, a13 and a14 are dead afterwards (every store leaf writes a2 by l32r first), and a2 at the return is not a result, the function being void (its callers discard a10).")],
            0x4c3: dict(mutant="a02d83", cls="equivalent",                              # moveqz a2, a13, a11 -> moveqz a2, a13, a10
                        argument="The tests at 0x4c6 and 0x4cd choose between path A (0x4cf: the ble_default_bt_idle scheme for the wifi state) and path B (0x4f0), and B gives exactly A's result whenever the bt word a9 is 0 (each beqz a9 in B jumps to A's store) or the wifi word has none of bits 0..2 (both leave the default). Retail takes A only when (ble | bt) = 0, so its own choice never matters. The mutant takes A when the wifi word a10 is 0 (and a14 = 1): then A and B both leave the default. Where retail took A and the mutant takes B, bt = 0, so B gives the same. The registers the choice is computed in (a2, a11, a13, a14) are dead afterwards: every later use is preceded by a write, and a2 at the return is not a result, the function being void (its callers discard a10)."),
            0x4c8: dict(mutant="1bee", cls="equivalent",                                # addi.n a14, a14, -1 -> addi.n a14, a14, 1
                        argument="The tests at 0x4c6 and 0x4cd choose between path A (0x4cf: the ble_default_bt_idle scheme for the wifi state) and path B (0x4f0), and B gives exactly A's result whenever the bt word a9 is 0 (each beqz a9 in B jumps to A's store) or the wifi word has none of bits 0..2 (both leave the default). Retail takes A only when (ble | bt) = 0, so its own choice never matters. a14 was loaded by l16ui (0..65535), so a14 + 1 is never 0, a13 is cleared and the mutant always takes B; where retail took A, bt = 0, so B gives the same. The registers the choice is computed in (a2, a11, a13, a14) are dead afterwards: every later use is preceded by a write, and a2 at the return is not a result, the function being void (its callers discard a10)."),
            0x4ca: [dict(mutant="f0df93", cls="equivalent",                             # movnez a13, a15, a14 -> movnez a13, a15, a15
                         argument="The tests at 0x4c6 and 0x4cd choose between path A (0x4cf: the ble_default_bt_idle scheme for the wifi state) and path B (0x4f0), and B gives exactly A's result whenever the bt word a9 is 0 (each beqz a9 in B jumps to A's store) or the wifi word has none of bits 0..2 (both leave the default). Retail takes A only when (ble | bt) = 0, so its own choice never matters. a15 is 0 on this path (beqz a15 led here), so the mutant never clears a13 and takes A whenever (ble | bt) = 0: bt = 0 there, so A and B agree. The registers the choice is computed in (a2, a11, a13, a14) are dead afterwards: every later use is preceded by a write, and a2 at the return is not a result, the function being void (its callers discard a10)."),
                    dict(mutant="e0df83", cls="equivalent",                             # movnez a13, a15, a14 -> moveqz a13, a15, a14
                         argument="The tests at 0x4c6 and 0x4cd choose between path A (0x4cf: the ble_default_bt_idle scheme for the wifi state) and path B (0x4f0), and B gives exactly A's result whenever the bt word a9 is 0 (each beqz a9 in B jumps to A's store) or the wifi word has none of bits 0..2 (both leave the default). Retail takes A only when (ble | bt) = 0, so its own choice never matters. The mutant takes A when (ble | bt) = 0 and a14 != 0 (the inverse of retail's a14 test): bt = 0 there, so A and B agree. The registers the choice is computed in (a2, a11, a13, a14) are dead afterwards: every later use is preceded by a write, and a2 at the return is not a result, the function being void (its callers discard a10).")],
            0x4cd: [dict(mutant="9cfc", cls="equivalent",                               # beqz.n a13 -> beqz.n a12
                         argument="The tests at 0x4c6 and 0x4cd choose between path A (0x4cf: the ble_default_bt_idle scheme for the wifi state) and path B (0x4f0), and B gives exactly A's result whenever the bt word a9 is 0 (each beqz a9 in B jumps to A's store) or the wifi word has none of bits 0..2 (both leave the default). Retail takes A only when (ble | bt) = 0, so its own choice never matters. The mutant takes A when (ble | bt) = 0 and a12 != 0: bt = 0 there, so A and B agree. The registers the choice is computed in (a2, a11, a13, a14) are dead afterwards: every later use is preceded by a write, and a2 at the return is not a result, the function being void (its callers discard a10)."),
                    dict(mutant="dcfd", cls="equivalent",                               # beqz.n a13 -> bnez.n a13
                         argument="The tests at 0x4c6 and 0x4cd choose between path A (0x4cf: the ble_default_bt_idle scheme for the wifi state) and path B (0x4f0), and B gives exactly A's result whenever the bt word a9 is 0 (each beqz a9 in B jumps to A's store) or the wifi word has none of bits 0..2 (both leave the default). Retail takes A only when (ble | bt) = 0, so its own choice never matters. The mutant takes A when (ble | bt) = 0 and retail's a13 is 0 (the inverse of retail's test): bt = 0 there, so A and B agree. The registers the choice is computed in (a2, a11, a13, a14) are dead afterwards: every later use is preceded by a write, and a2 at the return is not a result, the function being void (its callers discard a10).")],
        },
        notes="Cases are searched (case_search.py) from the pool SEARCH[...] in this file; families/searched/ holds them. "
              "The smoke source includes targets/esp32c3/baseline/main/rate_helpers/coexist/coexist.h, which its SHA-256 does not cover.",
        declarations="extern uint8_t coex_schm_env[64];\n/* and the scheme tables named in the literals, each `extern const uint8_t NAME[];` */"),
    "coex_rom_osi_funcs_deinit": dict(
        member="coexist_param.o", ret="void", params="void", cases=funcs_deinit_cases, contract="None.",
        declarations="extern void *coexist_funcs;   /* ROM data */\n" + coexist.DECL_COA),
}

# Wrong-C mutants of the smoke sources (label -> edits); each must be rejected by a hidden check.
MUTANTS = {
    "coex_schm_change_phase": {
        "callbacks read after the unlock": (
            ("            if (phase[3] != 0)\n                first = (void (*)(uint32_t))ENV32(52);\n", "            int want_first = phase[3] != 0;\n"),
            ("    coex_schm_unlock();\n", "    coex_schm_unlock();\n    if (result == 0 && want_first_set)\n        first = (void (*)(uint32_t))ENV32(52);\n"),
            ("    int result = -1;\n", "    int result = -1;\n    int want_first_set = 0;\n"),
            ("            int want_first = phase[3] != 0;\n", "            want_first_set = phase[3] != 0;\n")),
        "wraps to phase 0 without asking whether loops are allowed": ("                reset = coex_schm_is_loop_allowed();\n                proceed = reset != 0;",
                                                                      "                reset = 1;"),
        "bt status 3 allows the loop": ("return status == 1 || status == 2 || status == 64;", "return status == 1 || status == 2 || status == 3 || status == 64;"),
        "timer armed for the old phase": ("scheme[2 + 4 * index]", "scheme[2 + 4 * (uint8_t)(index - 1)]"),
        "phase index compared unsigned": ("(int)coex_schm_env[4] >= (int)scheme[0] - 1", "coex_schm_env[4] >= (uint32_t)scheme[0] - 1"),
        "phase not looked up again after the timer is armed": ("const uint8_t *phase = (const uint8_t *)ENV32(0) + 4 * coex_schm_env[4];",
                                                               "const uint8_t *phase = scheme + 4 * index;"),
        "debug output before the unlock": (("    coex_schm_unlock();\n    coex_dbg_output(4, 2);", "    coex_dbg_output(4, 2);\n    coex_schm_unlock();"),)},
    "coex_core_unlock$isra$0": {
        "gives from task context inside an ISR": ("    if (in_isr()) {", "    if (!in_isr()) {"),
        "mutex read once before the ISR query": (("    if (coex_env[0] == 0)\n        return;", "    void *mutex = (void *)coex_env[0];\n    if (mutex == 0)\n        return;"),
                                                  ("give_from_isr((void *)coex_env[0], &woken);", "give_from_isr(mutex, &woken);"),
                                                  ("give((void *)coex_env[0]);", "give(mutex);")),
        "yield whenever in an ISR": ("        if (woken)\n            yield_from_isr();", "        yield_from_isr();")},
    "coex_hw_debug_matrix_config": {
        "flag not inverted": ("(event, 33, event == 0)", "(event, 33, event)"),
        "sets the GPIO bits before the adapter call": (("        if (result == 0) {\n            REG(0x600350a4) |= 7;\n            return 0;\n        }", "        if (result == 0)\n            return 0;"),
                                                       ("        result = SLOT(0x44", "        REG(0x600350a4) |= 7;\n        result = SLOT(0x44")),
        "event 2 accepted": ("if (event <= 1) {", "if (event <= 2) {")},
    "coex_schm_status_change": {
        "the C3 tree: no rx-only scheme": ("        else if (external_status & 2u)\n            write_scheme(coex_schm_external_coex_wifi_default_rxonly);\n", "")},
    "coex_rom_data_init": {
        "sets the flag first and skips the pointers": ("    if (bss_s_coex_rom_data_init)\n        return;\n", "    if (bss_s_coex_rom_data_init++)\n        return;\n    return;\n")},
}

# Class (c) of the survivor review: mutants that survived a first version of these fixtures (never committed) and got a case.
CLOSED_GAPS = [
    dict(function="coex_core_disable", offset="0x1b, 0x24", mutant="beqi a8, 1 -> beqi a9, 1; beqi -> bnei; s32i.n a10, a8, 4 -> l32i.n",
         survived="the status word at coex_env+4 started as 0, so the store of 0 (and its absence) was invisible",
         killed_by="four cases that start from a non-zero status word, with the count at 2, 1, 3 and 0"),
    dict(function="coex_schm_status_bit_clear", offset="0x37, 0x4b", mutant="movi.n a2, -1 -> movi.n a2, -17",
         survived="the ble and bt status words of the fixture had bit 4 clear",
         killed_by="cases with every bit of every status word set, for each type and four masks"),
    dict(function="coex_schm_status_change", offset="0x2a, 0x4c, 0x35c, 0x35e, 0x4bc", mutant="five mutants the first search left",
         survived="the search tried only the first pool cases on the mutated instruction's path, which shared the same wifi word",
         killed_by="the search now spreads its tries over the pool; it found a case for each"),
    dict(function="coex_schm_change_phase", offset="-", mutant="wrong C, not a retail mutant: the phase is not looked up again after the timer is armed",
         survived="the arm stub changed the phase index to the value the body had just stored",
         killed_by="arm stubs that change the phase index to another value and that replace the scheme pointer"),
    dict(function="coex_core_unlock$isra$0, coex_core_lock", offset="-", mutant="wrong C, not a retail mutant: the mutex handle is not read again after the in-ISR query",
         survived="no stub changed coex_env+0 (the coordinator's own coex_core_lock smoke source had this fault and was accepted)",
         killed_by="cases whose in-ISR query stub replaces the handle; the smoke source was corrected"),
]
