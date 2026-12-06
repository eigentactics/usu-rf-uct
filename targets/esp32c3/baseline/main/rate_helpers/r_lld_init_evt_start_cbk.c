/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern uint8_t lld_init_env[];
extern uint8_t rwip_priority[];

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint32_t (*event_gate_fn)(uint32_t, void *);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef uint8_t *(*exchange_base_fn)(uint32_t);
typedef void (*event_flags_fn)(uint32_t, uint32_t, uint8_t *, uint8_t *);
typedef uint32_t (*event_calc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*event_select_fn)(uint32_t, uint32_t);
typedef void (*event_program_fn)(void *);
typedef void (*event_enable_fn)(uint32_t);

static uint8_t load8(const void *p)
{
    return *(const volatile uint8_t *)p;
}

static uint16_t load16(const void *p)
{
    return *(const volatile alias_u16 *)p;
}

static uint32_t load32(const void *p)
{
    return *(const volatile alias_u32 *)p;
}

static void store16(void *p, uint16_t value)
{
    *(volatile alias_u16 *)p = value;
}

static void **load_table(void **const volatile *p)
{
    return *p;
}

static void *load_slot(void **table, size_t byte_offset)
{
    return ((void *volatile *)table)[byte_offset / sizeof(void *)];
}

static uint8_t *exchange_base(void)
{
    exchange_base_fn get_base =
        (exchange_base_fn)load_slot(load_table(&r_plf_funcs_p), 188);
    return get_base(1024);
}

static void event_assert(void **platform, uint32_t line)
{
    ((assert_fn)load_slot(platform, 8))(0, "lld_init.c", line);
}

static void update_control_bit(size_t offset, uint8_t flag,
                               unsigned bit, uint32_t line)
{
    uint32_t mask = UINT32_C(1) << bit;
    uint32_t shifted = (uint32_t)flag << bit;

    if ((shifted & ~mask) != 0)
        event_assert(load_table(&r_plf_funcs_p), line);

    uint16_t old = load16(exchange_base() + offset);
    uint16_t value = (uint16_t)(((uint32_t)old & ~mask) | shifted);
    store16(exchange_base() + offset, value);
}

static uint32_t calculate_event_value(const uint8_t *env, size_t offset,
                                      const uint8_t *evt, uint8_t mode)
{
    void **ip = load_table(&r_ip_funcs_p);
    uint32_t timestamp = load32(evt + 4);
    uint32_t second = load16(env + offset + 2);
    event_calc_fn calculate = (event_calc_fn)load_slot(ip, 1100);
    uint32_t first = load16(env + offset);
    return calculate(first, second, mode, timestamp);
}

uint32_t r_lld_init_evt_start_cbk(void *arg)
{
    event_gate_fn gate =
        (event_gate_fn)load_slot(load_table(&r_ip_funcs_p), 2100);
    uint32_t result = gate(1, arg);
    if (result != 0)
        return result;

    void **platform = load_table(&r_plf_funcs_p);
    if (arg == NULL) {
        event_assert(platform, 1461);
    } else {
        struct {
            uint8_t prefix[15];
            uint8_t flag7;
            uint32_t words[9];
        } frame;
        uint8_t *block = (uint8_t *)frame.words;
        uint8_t *evt = arg;

        uint32_t index = load8(evt + 82);
        size_t offset = 90u * index;
        exchange_base_fn get_base =
            (exchange_base_fn)load_slot(platform, 188);
        const uint8_t *env = (const uint8_t *)(uintptr_t)load32(lld_init_env);

        uint8_t *base = get_base(1024);
        event_flags_fn get_flags =
            (event_flags_fn)load_slot(load_table(&r_modules_funcs_p), 480);
        uint32_t channel = load16(base + offset) & 31u;
        uint8_t mode = load8(evt + 62);
        get_flags(channel, index, &frame.flag7, block);

        update_control_bit(offset, frame.flag7, 7, 130);
        update_control_bit(offset, block[0], 6, 142);

        uint32_t value = calculate_event_value(env, 12, evt, mode);
        store16(exchange_base() + offset + 30, (uint16_t)value);

        value = calculate_event_value(env, 22, evt, mode);
        store16(exchange_base() + offset + 54, (uint16_t)value);

        value = calculate_event_value(env, 32, evt, mode);
        base = exchange_base();
        event_select_fn select =
            (event_select_fn)load_slot(load_table(&r_ip_funcs_p), 1168);
        store16(base + offset + 58, (uint16_t)value);
        select(index, channel);

        void **ip = load_table(&r_ip_funcs_p);
        uint32_t handler = (uint32_t)(uintptr_t)load_slot(ip, 1120);
        block[24] = (uint8_t)index;
        block[21] = 0;
        frame.words[0] = handler;
        uint32_t start = load32(evt + 4);
        block[25] = 0;
        block[28] = 0;
        frame.words[1] = start;
        frame.words[2] = load32(evt + 8);
        frame.words[4] = load8(evt + 81);
        frame.words[3] = load32(evt + 16);
        block[20] = load8(evt + 22);
        block[22] = load8(rwip_priority + 2);
        block[23] = 15;
        block[26] = (uint8_t)(load8(evt + 61) == 1);
        ((event_program_fn)load_slot(ip, 1736))(block);

        ((event_enable_fn)load_slot(load_table(&r_ip_funcs_p), 1812))(1);
        *(volatile uint8_t *)(evt + 49) = 1;
    }

    gate = (event_gate_fn)load_slot(load_table(&r_ip_funcs_p), 2100);
    return gate(0, arg);
}
