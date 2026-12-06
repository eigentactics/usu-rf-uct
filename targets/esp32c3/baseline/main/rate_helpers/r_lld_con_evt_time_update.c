/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern uint8_t g_max_evt_env[];
extern uint8_t fixed_tx_time[];
extern uint8_t rwip_prog_delay[];
extern void *sdk_cfg_priv_opts;
extern void *p_lld_env;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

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

static inline void store32(uintptr_t addr, uint32_t value)
{
    *(volatile alias_u32 *)addr = value;
}

static inline uint32_t min_u32(uint32_t a, uint32_t b)
{
    return a < b ? a : b;
}

static inline uint32_t max_u32(uint32_t a, uint32_t b)
{
    return a > b ? a : b;
}

static inline void **ip_table(void)
{
    return *(void **volatile *)&r_ip_funcs_p;
}

static inline void **plf_table(void)
{
    return *(void **volatile *)&r_plf_funcs_p;
}

static inline void *entry(void **table, unsigned index)
{
    return ((void *volatile *)table)[index];
}

static inline void set_duration(uintptr_t con, uint32_t duration)
{
    store32(con + 92u, duration);
    store32(con + 16u, duration);
}

uint32_t r_lld_con_evt_time_update(uint32_t link_id)
{
    typedef void (*adjust_fn)(void *);
    typedef void *(*config_fn)(void);
    typedef void *(*limits_fn)(uint32_t);
    typedef uintptr_t (*base_fn)(uint32_t);
    typedef uint32_t (*finish_fn)(uint32_t, uint32_t, uint32_t,
                                  uint32_t, uint32_t);

    uintptr_t con = load32((uintptr_t)lld_con_env + (link_id << 2));
    uintptr_t opts = (uintptr_t)&sdk_cfg_priv_opts;
    uint8_t rate = load8(con + 148u);

    if (rate == 2u || rate == 3u)
        store16(con + 136u, (uint16_t)max_u32(load16(con + 136u), 2704u));

    rate = load8(con + 147u);
    if (rate == 2u || rate == 3u)
        store16(con + 138u, (uint16_t)max_u32(load16(con + 138u), 2704u));

    if (load8(opts + 59u) != 0u)
        ((adjust_fn)entry(ip_table(), 212u))((void *)con);

    uint32_t time_a = load16(con + 136u);
    uint32_t time_b = load16(con + 138u);
    uint8_t event_mode = load8((uintptr_t)g_max_evt_env);
    uint32_t total = time_a + time_b + 150u;
    uint32_t reserve;

    if (event_mode != 0u) {
        reserve = (total + 774u) / 625u;
    } else {
        rate = load8(con + 148u);
        uint32_t fixed = load16((uintptr_t)fixed_tx_time + 2u * rate);
        uint32_t rounded = 2u * (fixed + max_u32(time_a, time_b) + 149u);
        reserve = (rounded / 625u + 1u) >> 1;
    }

    uint32_t interval = load32(con + 100u);
    uint32_t delay = load8((uintptr_t)rwip_prog_delay);
    uint32_t budget = (interval - delay - 2u) >> 1;

    if (reserve < budget) {
        uint32_t deduction = reserve;
        if (event_mode == 2u) {
            uint32_t override = load8((uintptr_t)g_max_evt_env + 1u);
            if (override != 0u && override < budget)
                deduction = override;
        }
        budget -= deduction;
    }

    if ((load16(con + 132u) & 1u) != 0u) {
        uintptr_t env = (uintptr_t)*(void *volatile *)&p_lld_env;
        uint32_t drift = load16(con + 122u);
        drift += load16(env + 212u);
        budget -= ((drift * interval) / 1600u + 16u) / 625u;
        uint32_t cap = load16(con + 116u);
        if (cap != 0u)
            budget = min_u32(budget, cap);
    }

    uint32_t duration = 2u * total + load16(opts + 50u);
    uint32_t record_offset = link_id * 90u;
    void **table = plf_table();
    set_duration(con, duration);

    uintptr_t config = (uintptr_t)((config_fn)entry(table, 14u))();
    uint16_t at32 = (uint16_t)budget;
    uint16_t at30 = at32;

    if (load8(config + 21u) != 0u) {
        config = (uintptr_t)((config_fn)entry(plf_table(), 14u))();
        if (load8(config + 21u) == 1u) {
            uintptr_t limits =
                (uintptr_t)((limits_fn)entry(ip_table(), 316u))(link_id);
            duration = min_u32(load32(con + 92u), budget * 1250u);
            set_duration(con, duration);

            uint32_t slots = (duration >> 1) / 625u;
            if (limits == 0u) {
                at30 = (uint16_t)slots;
            } else {
                uint32_t upper = load32(limits + 16u);
                at32 = (uint16_t)max_u32(min_u32(at32, upper), slots);
                uint32_t lower = load32(limits + 12u);
                uint32_t chosen = min_u32(at32, max_u32(lower, slots));
                at30 = (uint16_t)chosen;
                set_duration(con, chosen * 1250u);
            }
        } else {
            delay = load8((uintptr_t)rwip_prog_delay);
            interval = load32(con + 100u);
            at32 = (uint16_t)min_u32(load16(con + 120u),
                                     (interval - delay - 2u) >> 1);
            uint32_t chosen = max_u32(load16(con + 118u), reserve);
            at30 = (uint16_t)chosen;
            store16(con + 120u, at32);
            store16(con + 118u, at30);
            set_duration(con, chosen * 1250u);
        }
    }

    uintptr_t base = ((base_fn)entry(plf_table(), 47u))(1024u);
    table = plf_table();
    store16(base + (record_offset + 32u), at32);
    base = ((base_fn)entry(table, 47u))(1024u);
    store16(base + (record_offset + 30u), at30);

    table = ip_table();
    uint32_t final_duration = load16(con + 16u);
    uint32_t final_interval = load32(con + 100u);
    uint32_t activity = load8(con + 142u);
    return ((finish_fn)entry(table, 459u))(4u, activity, final_interval,
                                          final_duration, 0u);
}
