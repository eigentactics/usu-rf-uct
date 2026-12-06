/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void *p_lld_env;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

#define SLOT(table, offset, type) ((type)((table)[(offset) / 4u]))

typedef uint32_t (*gate_fn)(uint32_t, void *);
typedef uintptr_t (*map_fn)(uint32_t);
typedef void (*diag_fn)(uint32_t, const char *, uint32_t);
typedef void (*index_fn)(uint32_t);
typedef void (*pair_fn)(uint32_t, uint32_t);
typedef void (*prepare_fn)(void *, uint32_t, uint32_t);
typedef void (*flags_fn)(uint32_t, uint32_t, uint8_t *, uint8_t *);
typedef void (*submit_fn)(void *);

static inline uint8_t read8(uintptr_t address)
{
    return *(const volatile uint8_t *)address;
}

static inline uint16_t read16(uintptr_t address)
{
    return *(const volatile alias_u16 *)address;
}

static inline uint32_t read32(uintptr_t address)
{
    return *(const volatile alias_u32 *)address;
}

static inline void write16(uintptr_t address, uint16_t value)
{
    *(volatile alias_u16 *)address = value;
}

static inline uintptr_t mapped_base(uint32_t offset)
{
    return SLOT(r_plf_funcs_p, 188, map_fn)(offset);
}

static inline void diagnostic(uint32_t line)
{
    SLOT(r_plf_funcs_p, 8, diag_fn)(0, "lld_adv.c", line);
}

uint32_t r_lld_adv_aux_evt_start_cbk(void *arg)
{
    uint32_t result = SLOT(r_ip_funcs_p, 2056, gate_fn)(1, arg);
    if (result != 0)
        return result;

    if (arg == 0) {
        diagnostic(2548);
        return SLOT(r_ip_funcs_p, 2056, gate_fn)(0, arg);
    }

    uintptr_t evt = (uintptr_t)arg;
    uint32_t index = read8(evt + 83);
    uint32_t cs_offset = 90u * index;
    uint32_t aux_offset = 14u * (uint8_t)(9u * index);
    uintptr_t base = mapped_base(0x400);
    uint16_t properties = read16(evt + 64);
    uint32_t channel = read16(base + cs_offset) & 31u;
    uint32_t update = 0;

    if ((properties & 19u) == 0 &&
        read32(evt + 52) != 0 &&
        read8(evt + 96) == 0) {
        uint32_t current_index = read8(evt + 83);
        update = 1;
        SLOT(r_ip_funcs_p, 492, index_fn)(current_index);
    }

    uint32_t next_time = read32(evt + 36);
    if (next_time != UINT32_MAX) {
        uint32_t delta = next_time - read32(evt + 4);
        base = mapped_base(0x400);
        write16(base + cs_offset + 32, (uint16_t)(delta >> 1));
    }

    uintptr_t env = (uintptr_t)p_lld_env;
    uint32_t field93 = read8(evt + 93);
    uint32_t field70 = read8(evt + 70);
    uint32_t flag = read16(env + 212) < 51u ? 64u : 0u;
    if ((field93 & ~63u) != 0)
        diagnostic(688);

    base = mapped_base(0x1400);
    write16(base + aux_offset + 8,
            (uint16_t)((field70 << 8) | field93 | flag));

    uint32_t shifted92 = (uint32_t)read8(evt + 92) << 5;
    uint32_t field71 = read16(evt + 70) >> 8;
    if ((shifted92 & ~224u) != 0)
        diagnostic(796);
    if ((field71 & ~31u) != 0)
        diagnostic(797);

    base = mapped_base(0x1400);
    pair_fn set_channel = SLOT(r_ip_funcs_p, 480, pair_fn);
    write16(base + aux_offset + 10, (uint16_t)(shifted92 | field71));
    set_channel(index, channel);
    SLOT(r_ip_funcs_p, 412, prepare_fn)((void *)(evt - 52u), 1, update);

    struct {
        void *callback;
        uint32_t time;
        uint32_t reserved;
        uint32_t duration;
        uint32_t index;
        uint8_t fields[9];
    } request;
    uint8_t flag7;
    uint8_t *flag6 = (uint8_t *)&request;

    SLOT(r_modules_funcs_p, 480, flags_fn)(channel, index, &flag7, flag6);

    uint32_t bits = (uint32_t)flag7 << 7;
    if ((bits & ~128u) != 0)
        diagnostic(130);
    base = mapped_base(0x400);
    uint16_t control = read16(base + cs_offset);
    base = mapped_base(0x400);
    write16(base + cs_offset, (uint16_t)((control & ~128u) | bits));

    bits = (uint32_t)*flag6 << 6;
    if ((bits & ~64u) != 0)
        diagnostic(142);
    base = mapped_base(0x400);
    control = read16(base + cs_offset);
    base = mapped_base(0x400);
    void **ip = r_ip_funcs_p;
    void *callback = ip[436u / 4u];
    write16(base + cs_offset, (uint16_t)((control & ~64u) | bits));

    request.callback = callback;
    request.time = read32(evt + 4);
    request.reserved = 0;
    request.duration = read32(evt + 16);
    request.index = index;
    uint8_t field22 = read8(evt + 22);
    request.fields[0] = field22;
    request.fields[1] = 0;
    request.fields[2] = field22;
    request.fields[3] = 15;
    request.fields[4] = (uint8_t)index;
    request.fields[5] = 0;
    request.fields[6] = 0;
    /* Byte 27 of the request is not written by the original. */
    request.fields[8] = 0;

    SLOT(ip, 1736, submit_fn)(&request);
    *(volatile uint8_t *)(evt + 85) = 1;
    return SLOT(r_ip_funcs_p, 2056, gate_fn)(0, arg);
}
