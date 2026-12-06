/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t max_data_tx_time[];
extern uint8_t fixed_tx_time[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint16_t load16(const volatile void *p)
{
    return *(const volatile alias_u16 *)p;
}

static inline uint32_t load32(const volatile void *p)
{
    return *(const volatile alias_u32 *)p;
}

static inline void store16(volatile void *p, uint16_t value)
{
    *(volatile alias_u16 *)p = value;
}

static inline uintptr_t exchange_base(void)
{
    typedef uintptr_t (*base_fn)(uint32_t);
    return ((base_fn)r_plf_funcs_p[47])(1024u);
}

uint32_t r_lld_cca_con_evt_start_handle(uint32_t arg)
{
    typedef uint32_t (*word_fn)(uint32_t);
    typedef uint32_t (*map_fn)(volatile uint8_t *);
    typedef uint32_t (*select2_fn)(uint32_t, uint32_t, uint32_t,
                                   volatile uint8_t *, uint32_t);
    typedef uint32_t (*select1_fn)(uint32_t, uint32_t,
                                   volatile uint8_t *, uint32_t);
    typedef uint32_t (*callback_fn)(uint32_t, uint32_t);

    volatile uint8_t *env = (volatile uint8_t *)(uintptr_t)arg;
    uint32_t record_addr = ((word_fn)r_ip_funcs_p[593])(arg);
    volatile uint8_t *record = (volatile uint8_t *)(uintptr_t)record_addr;
    uint32_t link = env[142];
    uint32_t offset = 90u * link;
    uint32_t callback_arg = ((word_fn)r_ip_funcs_p[153])(record_addr);
    uintptr_t base = exchange_base();
    uint16_t event_counter = load16((const volatile void *)(base + offset + 80u));

    record[13] = (uint8_t)link;
    store16(record + 14, (uint16_t)(load32(env + 100) >> 1));

    uint32_t max_index = env[148];
    uint32_t fixed_index = env[147];
    uint32_t max_time = load16(max_data_tx_time + 2u * max_index);
    uint32_t fixed_time = load16(fixed_tx_time + 2u * fixed_index);
    uint32_t duration = (2u * (max_time + 150u + fixed_time)) / 625u;
    store16(record + 20, (uint16_t)((uint16_t)(duration + 1u) >> 1));

    volatile uint8_t *map = record + 32;
    map[6] = env[70];

    base = exchange_base();
    uint16_t bits = load16((const volatile void *)(base + offset + 34u));
    map[0] = (uint8_t)bits;
    map[1] = (uint8_t)(bits >> 8);

    base = exchange_base();
    bits = load16((const volatile void *)(base + offset + 36u));
    map[2] = (uint8_t)bits;
    map[3] = (uint8_t)(bits >> 8);

    base = exchange_base();
    bits = load16((const volatile void *)(base + offset + 38u));
    map[4] = (uint8_t)bits;

    uint32_t used = ((map_fn)r_modules_funcs_p[3])(map);
    map[5] = (uint8_t)used;

    uint32_t result;
    if (load16(env + 132) & 512u) {
        uint32_t third = load16(env + 114);
        select2_fn select = (select2_fn)r_ip_funcs_p[604];
        uint32_t second = env[141];
        uint32_t first = env[128];
        result = select(first, second, third, map, used);
    } else {
        base = exchange_base();
        uint16_t high = load16((const volatile void *)(base + offset + 14u));

        base = exchange_base();
        void **ip = r_ip_funcs_p;
        uint16_t low = load16((const volatile void *)(base + offset + 12u));
        select1_fn select = (select1_fn)ip[605];
        uint32_t count = map[5];
        result = select(event_counter, (uint32_t)(low ^ high), map, count);
    }

    uint32_t callback_addr = load32(record);
    record[8] = (uint8_t)result;
    if (callback_addr != 0u)
        return ((callback_fn)(uintptr_t)callback_addr)(callback_arg, 0u);

    return result;
}
