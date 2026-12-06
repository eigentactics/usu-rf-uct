/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_init_env[];
extern uint8_t lld_init_max_aux_dur_tab[];
extern uint8_t rwip_priority[];
extern uint8_t sch_slice_params[];
extern void *sdk_cfg_priv_opts;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

#define U8(addr)  (*(volatile uint8_t *)(uintptr_t)(addr))
#define U16(addr) (*(volatile alias_u16 *)(uintptr_t)(addr))
#define U32(addr) (*(volatile alias_u32 *)(uintptr_t)(addr))

typedef uint32_t (*clock_fn)(void);
typedef uint32_t (*sched_hook_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*mode_fn)(uint32_t);
typedef uint32_t (*insert_fn)(void *);
typedef uintptr_t (*exchange_base_fn)(uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);

enum {
    IP_CLOCK = 612 / 4,
    IP_SCHED_HOOK = (4096 - 1988) / 4,
    IP_SET_MODE = 1816 / 4,
    IP_INSERT = 1712 / 4,
    PLF_EXCHANGE_BASE = 188 / 4,
    PLF_ASSERT = 8 / 4
};

static inline uintptr_t exchange_base(void)
{
    return ((exchange_base_fn)r_plf_funcs_p[PLF_EXCHANGE_BASE])(1024);
}

static inline void check_failed(uint32_t line)
{
    ((assert_fn)r_plf_funcs_p[PLF_ASSERT])(0, "lld_init.c", line);
}

uint32_t r_lld_init_sched(uint32_t id, uint32_t reference, uint32_t resume)
{
    const uintptr_t env_table = U32(lld_init_env);
    const uintptr_t env = U32(env_table + (id << 2));
    const uintptr_t priority = (uintptr_t)rwip_priority;
    const uintptr_t slice = (uintptr_t)sch_slice_params;
    const uintptr_t aux_table = (uintptr_t)lld_init_max_aux_dur_tab;

    const uint32_t now = ((clock_fn)r_ip_funcs_p[IP_CLOCK])();
    const sched_hook_fn before = (sched_hook_fn)r_ip_funcs_p[IP_SCHED_HOOK];
    const uint32_t descriptor = 90u * U8(env + 82);
    const uint32_t intercepted = before(1, id, reference, resume);

    if (intercepted != 0)
        return intercepted;

    if (U8(env + 61) == 1) {
        ((mode_fn)r_ip_funcs_p[IP_SET_MODE])(1);

        const uint32_t start = U32(env + 64);
        const uint32_t phy = U8(env + 77);
        U32(env + 4) = start;
        U32(env + 8) = U32(env + 68);

        const uint32_t max_aux = U16(aux_table + 2u * phy);
        const uint32_t aux_duration = U32(env + 72);
        const uint32_t margin = U16((uintptr_t)&sdk_cfg_priv_opts + 50);
        U32(env + 16) = 2u * (max_aux + aux_duration) + margin;

        const uint32_t old_priority = U8(env + 22);
        const uint32_t aux_priority = U8(priority + 2);
        U8(env + 22) = old_priority > aux_priority ? old_priority : aux_priority;
        U16(env + 20) = 0x2000u | (U8(priority + 3) & 15u);

        if (((insert_fn)r_ip_funcs_p[IP_INSERT])((void *)env) == 0) {
            const uint32_t selected_phy = U8(env + 77);
            const uint32_t duration = U32(env + 72);
            const uint32_t phy_bits = selected_phy << 4;
            U8(env + 62) = 2u + (selected_phy > 1u);

            if ((phy_bits & ~0x30u) != 0)
                check_failed(447);

            uintptr_t base = exchange_base();
            const uint32_t ctl = U16(base + descriptor + 4);
            base = exchange_base();
            U16(base + descriptor + 4) = (ctl & ~0x30u) | phy_bits;

            const uint32_t rounded = duration + 624u;
            const uint32_t slots =
                (U16(aux_table + 2u * selected_phy) + rounded) / 625u;
            base = exchange_base();
            U16(base + descriptor + 32) = (uint8_t)slots;

            base = exchange_base();
            if (duration >= 0x4000u)
                U16(base + descriptor + 26) = 0x8000u | (uint8_t)(rounded / 625u);
            else
                U16(base + descriptor + 26) = (duration + 1u) >> 1;

            const uint32_t channel_bits = (uint32_t)U8(env + 76) << 10;
            if ((channel_bits & 0x30000u) != 0)
                check_failed(1589);

            base = exchange_base();
            const uint32_t channel_ctl = U16(base + descriptor + 38);
            base = exchange_base();
            U16(base + descriptor + 38) = (channel_ctl & 0x3ffu) | channel_bits;

            U8(env + 80) = 0;
            return ((sched_hook_fn)r_ip_funcs_p[IP_SCHED_HOOK])(
                0, id, reference, resume);
        }

        U8(env + 61) = 0;
    }

    const uint32_t elapsed = (((now - reference) & 0x0fffffffu) + 1u) >> 1;
    uint32_t remaining = U32(env + 36);

    if (elapsed < remaining) {
        remaining -= elapsed;
    } else {
        ((mode_fn)r_ip_funcs_p[IP_SET_MODE])(1);
        uint32_t start = U32(slice);
        remaining = U16(env + 46);
        if (start == UINT32_MAX)
            start = (now + 2u * ((uint32_t)U16(env + 44) - remaining))
                    & 0x0ffffffcu;
        U32(env + 4) = start;
        U32(env + 8) = 0;
    }

    const uint32_t duration = 1250u * remaining;
    const uint32_t limit = U16(slice + 4);
    U32(env + 36) = remaining;
    U32(env + 16) = duration < limit ? duration : limit;

    if (resume == 0) {
        U8(env + 22) = U8(priority + 6);
        U32(env + 40) = U32(env + 4);
    }

    U16(env + 20) = 0x6000u | (U8(priority + 7) & 15u);
    U8(env + 62) = 1;

    uintptr_t base = exchange_base();
    U16(base + descriptor + 32) = remaining;

    const uint16_t window = U32(env + 36);
    if ((window & 0x8000u) != 0)
        check_failed(1195);

    base = exchange_base();
    U16(base + descriptor + 26) = window | 0x8000u;

    base = exchange_base();
    void **const ip = r_ip_funcs_p;
    U16(base + descriptor + 70) = 0;
    if (((insert_fn)ip[IP_INSERT])((void *)env) == 0)
        U8(env + 80) = 0;
    else
        check_failed(640);

    return ((sched_hook_fn)r_ip_funcs_p[IP_SCHED_HOOK])(0, id, reference, resume);
}
