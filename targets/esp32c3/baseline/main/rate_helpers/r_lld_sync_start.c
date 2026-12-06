/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_osi_funcs_p;
extern uint8_t lld_sync_env[];
extern uint8_t rwip_priority[];
extern uint8_t rwip_coex_cfg[];
extern uint8_t g_bt_plf_log_level[];
extern int ets_printf(const char *, ...);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef const uint8_t *(*platform_config_fn)(void);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef uintptr_t (*exchange_base_fn)(uint32_t);
typedef uint8_t *(*alloc_fn)(uint32_t, uint32_t);
typedef void (*coex_fn)(uint32_t, uint32_t, uint8_t *, uint8_t *);
typedef const uint8_t *(*pti_config_fn)(uint32_t);
typedef void (*irq_fn)(void);
typedef void (*sync_setup_fn)(uint32_t, uint32_t);
typedef uint32_t (*clock_fn)(void);

#define SLOT(table, offset, type) ((type)((table)[(offset) / 4u]))

static uint16_t load16(const void *p)
{
    return *(const alias_u16 *)p;
}

static uint32_t load32(const void *p)
{
    return *(const alias_u32 *)p;
}

static void store16(void *p, uint16_t value)
{
    *(alias_u16 *)p = value;
}

static void store32(void *p, uint32_t value)
{
    *(alias_u32 *)p = value;
}

static void sync_assert(uint32_t line)
{
    SLOT(r_plf_funcs_p, 8, assert_fn)(0, "lld_sync.c", line);
}

static uintptr_t exchange_base(void)
{
    return SLOT(r_plf_funcs_p, 188, exchange_base_fn)(1024);
}

static void exchange_write16(uint32_t offset, uint16_t value)
{
    uintptr_t base = exchange_base();
    *(volatile uint16_t *)(base + offset) = value;
}

static void set_pti_field(volatile uint32_t *reg, uint32_t index,
                          uint32_t value, unsigned shift, uint32_t keep,
                          uint32_t index_line, uint32_t invalid_bits,
                          uint32_t value_line)
{
    if (index > 11u)
        sync_assert(index_line);

    value <<= shift;
    if ((value & invalid_bits) != 0u)
        sync_assert(value_line);

    *reg = (*reg & keep) | value;
}

uint32_t r_lld_sync_start(void *activity, void *parameters)
{
    const uint32_t index = (uint32_t)(uintptr_t)activity;
    const uint8_t *params = parameters;
    const uint8_t *platform = SLOT(r_plf_funcs_p, 56, platform_config_fn)();
    uint8_t *slot;
    uint8_t *env;
    const uint8_t *sync;
    uint32_t delay, timeout, interval, anchor, skip, cs;
    uint16_t event_counter;
    uint8_t initial_flags;
    uint8_t coex_out[2] = {0, 0};

    if (index >= platform[13]) {
        sync_assert(1511);
        return index;
    }

    slot = lld_sync_env + 4u * index;
    if (load32(slot) != 0u) {
        sync_assert(1511);
        return index;
    }

    env = SLOT(r_modules_funcs_p, 288, alloc_fn)(112, 0);
    store32(slot, (uint32_t)(uintptr_t)env);
    if (env == NULL) {
        sync_assert(1506);
        return index;
    }

    sync = (const uint8_t *)(uintptr_t)load32(params);
    delay = (uint32_t)load16(sync) * (sync[2] ? 600u : 60u);
    delay += load16(params + 8);
    initial_flags = params[10];
    {
        void *(*volatile clear)(void *, int, size_t) = memset;
        clear(env, 0, 112);
    }

    {
        void **ip = r_ip_funcs_p;
        uint32_t cb32 = (uint32_t)(uintptr_t)ip[320u / 4u];
        uint32_t cb24 = (uint32_t)(uintptr_t)ip[324u / 4u];
        uint8_t priority;

        env[85] = (uint8_t)index;
        timeout = (uint32_t)load16(params + 14) << 5;
        store32(env + 24, cb24);
        priority = rwip_priority[5];
        interval = (uint32_t)load16(sync + 4) << 2;
        store32(env + 32, cb32);
        store16(env + 20, (uint16_t)(0x2000u | (priority & 15u)));
        store32(env + 52, timeout);
        store32(env + 64, interval);
    }

    {
        void *(*volatile copy)(void *, const void *, size_t) = memcpy;
        copy(env + 92, sync + 6, 5);
    }
    env[88] = initial_flags;
    env[90] = sync[11];
    env[89] = params[11];
    anchor = load32(params + 4);
    store32(env + 56, anchor);
    env[86] = sync[2];

    anchor = (anchor - interval + delay / 625u) & 0x0fffffffu;
    store32(env + 68, anchor);
    store32(env + 60, anchor);
    event_counter = (uint16_t)(load16(sync + 20) - 1u);
    store16(env + 74, event_counter);
    store16(env + 78, event_counter);
    store16(env + 72, (uint16_t)(delay % 625u));

    /* RV32 DIVU returns all ones when the divisor is zero. */
    skip = ((interval != 0u ? timeout / interval : UINT32_MAX) - 6u)
           & 0xffffu;
    if ((skip & 0x8000u) != 0u)
        skip = 0;
    {
        uint32_t requested_skip = load16(params + 12);
        if (requested_skip < skip)
            skip = requested_skip;
    }
    store16(env + 76, (uint16_t)skip);

    cs = 90u * index;
    exchange_write16(cs + 12, load16(sync + 12));
    exchange_write16(cs + 14, load16(sync + 14));
    exchange_write16(cs + 16, load16(sync + 16));
    exchange_write16(cs + 18, sync[18]);
    exchange_write16(cs + 20, 0);
    exchange_write16(cs + 40, 0x3e72);

    SLOT(r_modules_funcs_p, 480, coex_fn)(10, index,
                                         &coex_out[0], &coex_out[1]);
    {
        uint32_t cfg = rwip_coex_cfg[3];
        uint32_t rx = coex_out[0];
        uint32_t ifs = coex_out[1];
        uint32_t control = 42u | ((cfg & 1u) << 10)
                               | ((cfg & 2u) << 8)
                               | ((cfg & 4u) << 6)
                               | (rx << 7) | (ifs << 6);
        if (rx > 1u)
            sync_assert(66);
        if (ifs > 1u)
            sync_assert(67);
        exchange_write16(cs, (uint16_t)control);
    }

    {
        const uint8_t *pti = SLOT(r_modules_funcs_p, 416, pti_config_fn)(7);
        if (pti != NULL) {
            volatile uint32_t *reg =
                (volatile uint32_t *)(uintptr_t)(0x6003132cu + 4u * index);

            set_pti_field(reg, index, pti[1], 8, 0xfffff0ffu,
                          0x299b, 0x0000f000u, 0x299d);
            set_pti_field(reg, index, pti[0], 30, 0xbfffffffu,
                          0x294a, 0, 0);
            set_pti_field(reg, index, pti[3], 0, 0xfffffff0u,
                          0x29bb, 0xfffffff0u, 0x29bd);
            set_pti_field(reg, index, pti[2], 29, 0xdfffffffu,
                          0x295a, 0, 0);
            set_pti_field(reg, index, pti[7], 12, 0xffff0fffu,
                          0x298b, 0x000f0000u, 0x298d);
            set_pti_field(reg, index, pti[8], 4, 0xffffff0fu,
                          0x29ab, 0xffffff0fu, 0x29ad);
            set_pti_field(reg, index, pti[9], 16, 0xfff0ffffu,
                          0x297b, 0x00f00000u, 0x297d);
            set_pti_field(reg, index, load16(pti + 10), 20, 0xe00fffffu,
                          0x296a, 0xe0000000u, 0x296c);
            set_pti_field(reg, index, pti[6], 31, 0x7fffffffu,
                          0x293a, 0, 0);

            if ((int32_t)load32(g_bt_plf_log_level) > 2) {
                ets_printf("PTI CNTL CS[%d] REG[%08x] TYPE[SYNC_SCAN]] "
                           "RXEN[%d] RX[%d] IFSEN[%d] IFS[%d] PRTEN[%d] "
                           "TIME[%d] DIFS[%d] DRX[%d] DTX[%d]\n",
                           (int)index, (uint32_t)(uintptr_t)reg,
                           pti[2], pti[3], pti[0], pti[1], pti[6],
                           load16(pti + 10), pti[7], pti[8], pti[9]);
            }
        }
    }

    exchange_write16(cs + 34, (uint16_t)(env[92] | ((uint32_t)env[93] << 8)));
    exchange_write16(cs + 36, (uint16_t)(env[94] | ((uint32_t)env[95] << 8)));
    {
        uint32_t high = env[96];
        uintptr_t base;
        exchange_base_fn next_base;
        uint16_t old;

        if ((high & ~31u) != 0u)
            sync_assert(1613);

        base = exchange_base();
        next_base = SLOT(r_plf_funcs_p, 188, exchange_base_fn);
        old = *(volatile uint16_t *)(base + cs + 38);
        base = next_base(1024);
        next_base = SLOT(r_plf_funcs_p, 188, exchange_base_fn);
        *(volatile uint16_t *)(base + cs + 38) =
            (uint16_t)((old & ~31u) | high);

        base = next_base(1024);
        *(volatile uint16_t *)(base + cs + 24) = 0;
    }

    if ((index & ~31u) != 0u)
        sync_assert(230);
    exchange_write16(cs + 2, (uint16_t)index);

    SLOT(r_osi_funcs_p, 20, irq_fn)();
    SLOT(r_ip_funcs_p, 364, sync_setup_fn)(index, 0);
    SLOT(r_osi_funcs_p, 24, irq_fn)();

    env[101] = 0;
    {
        uint32_t now = SLOT(r_modules_funcs_p, 708, clock_fn)();
        store32(env + 104, now);
        store32(env + 108, now);
    }
    return index;
}
