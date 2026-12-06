/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_adv_env[];
extern uint8_t rwip_priority[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

typedef uint32_t (*schedule_fn)(void *);
typedef uint32_t (*update_fn)(uint32_t, uint32_t);
typedef uint32_t (*report_fn)(uint32_t, const char *, uint32_t);

static uint32_t load_u32(const uint8_t *p)
{
    return *(const volatile alias_u32 *)p;
}

static uint16_t load_u16(const uint8_t *p)
{
    return *(const volatile alias_u16 *)p;
}

static uint8_t load_u8(const uint8_t *p)
{
    return *(const volatile uint8_t *)p;
}

static void store_u32(uint8_t *p, uint32_t value)
{
    *(volatile alias_u32 *)p = value;
}

static void store_u16(uint8_t *p, uint16_t value)
{
    *(volatile alias_u16 *)p = value;
}

static void store_u8(uint8_t *p, uint8_t value)
{
    *(volatile uint8_t *)p = value;
}

static void **load_table(void **volatile *p)
{
    return *p;
}

static void *load_slot(void **table, unsigned index)
{
    return ((void *volatile *)table)[index];
}

uint32_t r_lld_adv_start_schedule_asap(uint32_t index, void *params,
                                      uint32_t start)
{
    uint8_t *env = (uint8_t *)(uintptr_t)
        load_u32(lld_adv_env + (index << 2));

    if (load_u8(env + 149) != 0)
        store_u32(env + 16, 30u * load_u16(env + 122) + 625u);

    void **table = load_table(&r_ip_funcs_p);
    store_u32(env + 4, start);
    store_u32(env + 8, 0);

    uint32_t result = ((schedule_fn)load_slot(table, 1712u / 4u))(env);
    if (result != 0) {
        table = load_table(&r_plf_funcs_p);
        return ((report_fn)load_slot(table, 8u / 4u))(0, "lld_adv.c", 0xd79u);
    }

    table = load_table(&r_ip_funcs_p);
    uint32_t param = load_u16((const uint8_t *)params + 26);
    result = ((update_fn)load_slot(table, 408u / 4u))(index, param);

    uint32_t scheduled_start = load_u32(env + 4);
    uint8_t has_aux = load_u8(env + 149);
    store_u8(env + 137, 0);
    store_u32(env + 92, scheduled_start);
    if (has_aux == 0)
        return result;

    uint32_t aux_value = load_u32(env + 88);
    if (aux_value != UINT32_MAX) {
        uint8_t priority = load_u8(rwip_priority + 17);
        store_u32(env + 64, aux_value);
        store_u16(env + 72, (uint16_t)(0xa000u | (priority & 15u)));
    }

    uint32_t multiplier = load_u8(env + 143);
    uint32_t interval = load_u32(env + 100);
    uint32_t aux_start = scheduled_start + 2u * multiplier * interval;
    store_u32(env + 56, aux_start & 0x0fffffffu);

    table = load_table(&r_ip_funcs_p);
    result = ((schedule_fn)load_slot(table, 1712u / 4u))(env + 52);
    if (result == 0) {
        store_u32(env + 96, load_u32(env + 56));
    } else {
        uint32_t duration = load_u32(env + 68);
        store_u8(env + 149, 0);
        store_u32(env + 16, duration);
    }
    return result;
}
