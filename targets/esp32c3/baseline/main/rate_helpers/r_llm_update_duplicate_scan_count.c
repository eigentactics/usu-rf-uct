/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

typedef uint16_t scan_u16 __attribute__((__may_alias__));
typedef uint32_t scan_u32 __attribute__((__may_alias__));
typedef uint32_t (*scan_dispatch_fn)(uint32_t);

uint32_t r_llm_update_duplicate_scan_count(void)
{
    uint32_t a0;

    /* The original returns the incoming a0 on the first early exit. */
    __asm__ volatile ("mv %0, a0" : "=r"(a0) : : "a0", "memory");

    volatile uint8_t *env = p_llm_env;
    if (env[215] == 2u)
        return a0;

    /* On RV32, each dispatch slot is four bytes. Pass through the live a0. */
    a0 = ((scan_dispatch_fn)r_plf_funcs_p[240u / 4u])(a0);
    const volatile uint8_t *config = (const volatile uint8_t *)(uintptr_t)a0;
    if (*(const volatile scan_u16 *)(config + 22) == 0u)
        return a0;

    env = p_llm_env;
    if ((env[212] & 1u) == 0u)
        return a0;

    a0 = ((scan_dispatch_fn)r_ip_funcs_p[2340u / 4u])(a0);
    volatile uint8_t *state = (volatile uint8_t *)(uintptr_t)a0;
    volatile scan_u32 *count = (volatile scan_u32 *)(state + 28);

    uint32_t next = *count;
    const uint32_t limit = *(const volatile scan_u32 *)(state + 24);
    next += 1u;
    *count = next;
    if (next >= limit) {
        *count = 0u;
        state[36] = 1u;
    }

    if (state[8] != 0u) {
        volatile scan_u32 *secondary = (volatile scan_u32 *)(state + 32);
        const uint32_t secondary_next = *secondary + 1u;
        const uint32_t threshold = limit <= 5u ? 1u : limit / 6u;

        if (secondary_next < threshold) {
            *secondary = secondary_next;
        } else {
            *secondary = 0u;
            state[37] = 1u;
        }
    }

    return a0;
}
