/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_init_env[];
extern uint8_t rwip_priority[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t __attribute__((__may_alias__)) alias_u32;
typedef uint16_t __attribute__((__may_alias__)) alias_u16;

typedef uint32_t (*word_call_t)(uint32_t);
typedef void (*remove_call_t)(uint8_t *, uint32_t);
typedef uint32_t (*insert_call_t)(uint8_t *);
typedef uint32_t (*resume_call_t)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*assert_call_t)(uint32_t, const char *, uint32_t);

static inline uint32_t report_assertion(uint32_t line)
{
    return ((assert_call_t)r_plf_funcs_p[2])(0u, "lld_init.c", line);
}

uint32_t r_lld_init_frm_skip_isr(uint32_t index)
{
    uint32_t table = *(const volatile alias_u32 *)lld_init_env;
    if (table == 0u)
        return report_assertion(1339u);

    uint32_t address =
        *(const volatile alias_u32 *)(uintptr_t)(table + (index << 2));
    if (address == 0u)
        return report_assertion(1339u);

    uint8_t *env = (uint8_t *)(uintptr_t)address;
    volatile uint8_t *bytes = env;

    uint32_t now = ((word_call_t)r_ip_funcs_p[612 / 4])(index);
    uint8_t state = bytes[49];
    bytes[49] = 0u;

    if (state == 2u)
        return ((word_call_t)r_ip_funcs_p[1108 / 4])(now);

    ((remove_call_t)r_ip_funcs_p[1720 / 4])(env, 1u);

    volatile alias_u32 *last_tick = (volatile alias_u32 *)(env + 40);
    uint32_t previous = *last_tick;
    uint32_t interval = *(const volatile alias_u16 *)(env + 44);

    if (((now - previous) & UINT32_C(0x0fffffff)) >= (interval << 1)) {
        uint32_t increment = rwip_priority[7];
        if ((uint32_t)bytes[22] + increment > 255u)
            (void)report_assertion(1313u);

        uint32_t priority = bytes[22];
        *last_tick = now;
        bytes[22] = (uint8_t)(priority + increment);
    }

    if (bytes[61] == 1u) {
        bytes[61] = 0u;
        return ((resume_call_t)r_ip_funcs_p[1164 / 4])(index, now, 1u);
    }

    if (((insert_call_t)r_ip_funcs_p[1712 / 4])(env) != 0u)
        return report_assertion(1325u);

    return 0u;
}
