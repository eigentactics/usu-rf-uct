/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void *p_lld_env;
extern uint8_t rwip_priority[];

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint32_t (*event_hook_fn)(uint32_t, void *);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef uintptr_t (*map_fn)(uint32_t);
typedef const uint8_t *(*config_fn)(uintptr_t);
typedef void (*index_fn)(uint32_t);
typedef void (*index_channel_fn)(uint32_t, uint32_t);
typedef void (*prepare_fn)(void *, uint32_t, uint32_t);
typedef void (*flags_fn)(uint32_t, uint32_t, uint8_t *, uint8_t *);
typedef void (*program_fn)(void *);

#define SLOT(table, offset, type) ((type)((table)[(offset) / 4u]))

static const char source_file[] = "lld_adv.c";

static inline uint8_t load8(uintptr_t addr)
{
    return *(const volatile uint8_t *)addr;
}

static inline uint16_t load16(uintptr_t addr)
{
    return *(const volatile alias_u16 *)addr;
}

static inline uint32_t load32(uintptr_t addr)
{
    return *(const volatile alias_u32 *)addr;
}

static inline void store16(uintptr_t addr, uint16_t value)
{
    *(volatile alias_u16 *)addr = value;
}

static inline uintptr_t map_mem(uint32_t offset)
{
    return SLOT(r_plf_funcs_p, 188, map_fn)(offset);
}

static inline void report_assert(uint32_t line)
{
    SLOT(r_plf_funcs_p, 8, assert_fn)(0, source_file, line);
}

struct program_args {
    uint32_t callback;
    uint32_t clock;
    uint32_t fine_offset;
    uint32_t duration;
    uint32_t index;
    uint8_t event_value;
    uint8_t zero21;
    uint8_t priority;
    uint8_t flags;
    uint8_t index_byte;
    uint8_t zero25;
    uint8_t zero26;
    uint8_t reserved27;
    uint8_t zero28;
    uint8_t reserved29[3];
};

uint32_t r_lld_adv_evt_start_cbk(void *event)
{
    uint32_t result = SLOT(r_ip_funcs_p, 2052, event_hook_fn)(1, event);
    if (result != 0)
        return result;

    if (event == 0) {
        report_assert(2459);
        return SLOT(r_ip_funcs_p, 2052, event_hook_fn)(0, event);
    }

    uintptr_t ev = (uintptr_t)event;
    uint32_t index = load8(ev + 135);
    uint32_t control_offset = 90u * index;
    uintptr_t control = map_mem(0x400) + control_offset;
    uint32_t properties = load16(ev + 116);
    uint32_t channel = load16(control) & 31u;
    uint32_t started = 0;

    if ((properties & 19u) == 0 && load32(ev + 104) != 0 &&
        load8(ev + 148) == 0 && load8(ev + 149) == 0) {
        const uint8_t *config = SLOT(r_plf_funcs_p, 240, config_fn)(control);
        if (load8((uintptr_t)config + 24) == 0)
            report_assert(2388);
        started = 1;
        SLOT(r_ip_funcs_p, 492, index_fn)(load8(ev + 135));
    }

    uint32_t clock_limit = load32(ev + 88);
    if (clock_limit != UINT32_MAX) {
        uint32_t delta = clock_limit - load32(ev + 4);
        uintptr_t addr = map_mem(0x400) + control_offset + 32;
        store16(addr, (uint16_t)((delta << 15) >> 16));
    }

    uint32_t remainder = 0;
    if (load8(ev + 149) != 0) {
        uint32_t descriptor_offset = 14u * (uint8_t)(9u * load8(ev + 135));
        uint32_t clock = load32(ev + 4);
        uint32_t delta = (load32(ev + 56) - clock) & 0x0fffffffu;
        uint32_t time = ((delta * 625u) >> 1) + 30u * load16(ev + 122);
        uint32_t quotient = 0;
        uint32_t units_bit = 0;

        if (time <= 0x257ed4u) {
            uint32_t units = 30;
            if (time > 0x3bfc3u) {
                units = 300;
                units_bit = 0x80;
            }
            quotient = (uint16_t)(time / units);
            remainder = time % units;
        }

        uintptr_t lld = (uintptr_t)p_lld_env;
        uint32_t aux_channel = load8(ev + 145);
        uint32_t clock_bit = load16(lld + 212) < 51u ? 0x40u : 0u;

        if ((aux_channel & 0xc0u) != 0)
            report_assert(688);

        uintptr_t addr = map_mem(0x1400) + descriptor_offset + 8;
        store16(addr, (uint16_t)(((quotient & 0xffu) << 8) |
                                 units_bit | clock_bit | aux_channel));

        uint32_t aux_phy_bits = (uint32_t)load8(ev + 144) << 5;
        if ((aux_phy_bits & ~0xe0u) != 0)
            report_assert(796);

        addr = map_mem(0x1400) + descriptor_offset + 10;
        store16(addr, (uint16_t)((quotient >> 8) | aux_phy_bits));
    }

    SLOT(r_ip_funcs_p, 480, index_channel_fn)(index, channel);
    SLOT(r_ip_funcs_p, 412, prepare_fn)(event, 0, started);

    struct {
        uint8_t padding[3];
        uint8_t bit7;
        struct program_args args;
    } local;

    SLOT(r_modules_funcs_p, 480, flags_fn)(
        channel, index, &local.bit7, (uint8_t *)&local.args);

    uint32_t bits = (uint32_t)local.bit7 << 7;
    if ((bits & ~0x80u) != 0)
        report_assert(130);

    control = map_mem(0x400) + control_offset;
    uint32_t word = load16(control);
    control = map_mem(0x400) + control_offset;
    store16(control, (uint16_t)((word & ~0x80u) | bits));

    bits = (uint32_t)*(uint8_t *)&local.args << 6;
    if ((bits & ~0x40u) != 0)
        report_assert(142);

    control = map_mem(0x400) + control_offset;
    word = load16(control);
    control = map_mem(0x400) + control_offset;
    void **ip = r_ip_funcs_p;
    uint32_t callback = (uint32_t)(uintptr_t)ip[436u / 4u];
    store16(control, (uint16_t)((word & ~0x40u) | bits));

    local.args.callback = callback;
    local.args.clock = load32(ev + 4);
    local.args.index_byte = (uint8_t)index;
    local.args.zero21 = 0;
    local.args.duration = load32(ev + 16);
    local.args.zero25 = 0;
    local.args.fine_offset = remainder << 1;
    local.args.index = index;
    local.args.zero26 = 0;
    local.args.event_value = load8(ev + 22);
    local.args.zero28 = 0;
    local.args.priority = rwip_priority[16];
    local.args.flags = 15;
    SLOT(ip, 1736, program_fn)(&local.args);

    *(volatile uint8_t *)(ev + 137) = 1;
    return SLOT(r_ip_funcs_p, 2052, event_hook_fn)(0, event);
}
