/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sch_prog_env[];
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uintptr_t (*event_base_fn)(uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef void (*report_fn)(uint32_t, uint32_t, const char *, uint32_t);
typedef void (*program_fn)(uint32_t, uint32_t);
typedef uint32_t (*notify_fn)(uint32_t);

static inline uint8_t read8(uintptr_t addr)
{
    return *(volatile uint8_t *)addr;
}

static inline uint16_t read16(uintptr_t addr)
{
    return *(volatile alias_u16 *)addr;
}

static inline uint32_t read32(uintptr_t addr)
{
    return *(volatile alias_u32 *)addr;
}

static inline void write8(uintptr_t addr, uint8_t value)
{
    *(volatile uint8_t *)addr = value;
}

static inline void write16(uintptr_t addr, uint16_t value)
{
    *(volatile alias_u16 *)addr = value;
}

static inline void write32(uintptr_t addr, uint32_t value)
{
    *(volatile alias_u32 *)addr = value;
}

static inline void *volatile *load_table(void **volatile *slot)
{
    return *slot;
}

static inline uintptr_t event_base(void)
{
    return ((event_base_fn)load_table(&r_plf_funcs_p)[188 / 4])(0);
}

static inline uint32_t event_state(uintptr_t base, uint32_t offset)
{
    return (read16(base + offset) >> 3) & 7u;
}

/* The bytes of the original diagnostic literal (.LC0) were not supplied. */
static const char diagnostic_source[] = "sch_prog.c";

static inline void report_assert(uint32_t line)
{
    ((assert_fn)load_table(&r_plf_funcs_p)[8 / 4])(
        0, diagnostic_source, line);
}

uint32_t r_sch_prog_push(uint32_t input)
{
    const uintptr_t req = (uintptr_t)input;
    const uintptr_t env = (uintptr_t)sch_prog_env;
    const uint32_t head = read8(env + 257);
    const uint32_t tail = read8(env + 256);
    uint32_t clock = read32(req + 4);
    const uint32_t previous = ((head - 1u) & 15u) * 16u;
    const uint32_t crowded = ((head - tail) & 15u) >= 14u;
    const uint32_t offset = head * 16u;
    const uintptr_t slot = env + offset;

    if (clock == read32(env + previous))
        report_assert(685);

    if (event_state(event_base(), offset) == 1u ||
        event_state(event_base(), offset) == 2u) {
        void *volatile *table = load_table(&r_plf_funcs_p);
        uint32_t live_tail = read8(env + 256);
        report_fn report = (report_fn)table[12 / 4];
        report(live_tail, head, diagnostic_source, 688);
    }

    if (crowded) {
        void *volatile *table = load_table(&r_plf_funcs_p);
        report_fn report = (report_fn)table[16 / 4];
        event_base_fn base = (event_base_fn)table[188 / 4];
        uint32_t older_state =
            event_state(base(0), ((head - 2u) & 15u) * 16u);
        uint32_t previous_state = event_state(event_base(), previous);
        report(older_state, previous_state, diagnostic_source, 693);
    }

    clock = read32(req + 4);
    uint32_t metadata = read32(req + 16);
    write32(slot, clock);
    void *volatile *table = load_table(&r_plf_funcs_p);
    write32(slot + 8, metadata);
    uint32_t first_word = read32(req);
    event_base_fn base = (event_base_fn)table[188 / 4];
    write32(slot + 4, first_word);
    write8(slot + 12, 1);
    write16(base(0) + offset + 2, (uint16_t)clock);

    table = load_table(&r_plf_funcs_p);
    uint16_t clock_high = read16(req + 6) & 0x0fffu;
    base = (event_base_fn)table[188 / 4];
    uintptr_t hw = base(0) + offset;
    uint32_t fine_time = read32(req + 8);
    write16(hw + 4, clock_high);

    if (fine_time > 624u)
        report_assert(704);

    uint16_t fine_field = (uint16_t)(624u - read32(req + 8));
    if (fine_field & 0xfc00u)
        report_assert(503);

    write16(event_base() + offset + 6, fine_field);

    uint32_t duration = read32(req + 12);
    uint16_t duration_field;
    if (duration < 0x8000u) {
        duration_field = (uint16_t)((duration + 1u) >> 1);
    } else {
        duration_field = (uint16_t)((duration + 625u) / 625u);
        if (duration_field & 0x8000u)
            report_assert(585);
        duration_field |= 0x8000u;
    }
    write16(event_base() + offset + 10, duration_field);

    uint32_t high = read8(req + 22);
    uint32_t low = read8(req + 21);
    if (high > 31u)
        high = 31u;
    if (low > 31u)
        low = 31u;

    hw = event_base() + offset;
    program_fn program = (program_fn)load_table(&r_ip_funcs_p)[1960 / 4];
    write16(hw + 12, (uint16_t)((high << 8) | low));
    program(input, crowded);

    write8(env + 257, (uint8_t)((read8(env + 257) + 1u) & 15u));
    write8(env + 258, (uint8_t)(read8(env + 258) + 1u));

    return ((notify_fn)load_table(&r_modules_funcs_p)[692 / 4])(512);
}
