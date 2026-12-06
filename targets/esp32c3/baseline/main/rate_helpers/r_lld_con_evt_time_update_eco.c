/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern uint8_t fixed_tx_time[];
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern uint32_t r_lld_con_evt_time_update(uint32_t);

/* The relocation addresses the symbol's storage, not a pointer stored there. */
extern uint8_t sdk_cfg_priv_opts_storage[] __asm__("sdk_cfg_priv_opts");

typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));

static inline uint16_t load16(const uint8_t *p)
{
    return *(const volatile u16_alias *)p;
}

static inline uint32_t load32(const uint8_t *p)
{
    return *(const volatile u32_alias *)p;
}

static inline uint8_t load8(const uint8_t *p)
{
    return *(const volatile uint8_t *)p;
}

static inline void store32(uint8_t *p, uint32_t value)
{
    *(volatile u32_alias *)p = value;
}

uint32_t r_lld_con_evt_time_update_eco(uint32_t link_id)
{
    typedef uint32_t (*plf_fn)(uint32_t);
    typedef uint32_t (*ip_fn)(uint32_t, uint32_t, uint32_t, uint32_t,
                              uint32_t);

    uint8_t *env = (uint8_t *)(uintptr_t)load32(lld_con_env + 4u * link_id);
    uint32_t base_result = r_lld_con_evt_time_update(link_id);
    void **plf = *(void **volatile *)&r_plf_funcs_p;
    uint32_t cfg = ((plf_fn)((void *volatile *)plf)[56u / 4u])(base_result);

    if (load8((const uint8_t *)(uintptr_t)cfg + 21u) != 0)
        return cfg;

    uint32_t rate = load8(env + 147u);
    if (rate == 3u)
        rate = 2u;

    uint32_t time_138 = load16(env + 138u);
    uint32_t time_136 = load16(env + 136u);
    uint32_t duration = time_136 >= time_138 ? time_136 : time_138;

    duration += 150u + load16(fixed_tx_time + 2u * rate);
    duration = 2u * duration + load16(sdk_cfg_priv_opts_storage + 50u);
    if (duration < 2500u)
        duration = 2500u;

    void **ip = *(void **volatile *)&r_ip_funcs_p;
    store32(env + 92u, duration);
    store32(env + 16u, duration);

    uint32_t arg2 = load32(env + 100u);
    uint32_t arg1 = load8(env + 142u);
    ip_fn update = (ip_fn)((void *volatile *)ip)[1836u / 4u];
    return update(4u, arg1, arg2, (uint16_t)duration, 0u);
}
