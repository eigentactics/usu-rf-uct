/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

typedef uint32_t llc_word_t __attribute__((__may_alias__));
typedef uint16_t llc_halfword_t __attribute__((__may_alias__));

typedef uint32_t (*llc_lookup_fn)(void *);
typedef uint32_t (*llc_timer_fn)(uint32_t, uint32_t, uint32_t);

uint32_t r_llc_le_ping_restart_hack(void *arg)
{
    uint32_t link = (uint32_t)(uintptr_t)arg;
    uint32_t env_addr =
        *(const llc_word_t *)(llc_env + (link << 2));
    const uint8_t *env = (const uint8_t *)(uintptr_t)env_addr;

    llc_lookup_fn lookup = (llc_lookup_fn)r_plf_funcs_p[240 / 4];
    uint32_t result = lookup(arg);
    const uint8_t *state = (const uint8_t *)(uintptr_t)result;

    if (state[28] == 0 ||
        (*(const llc_halfword_t *)(env + 66) & 0x20u) == 0)
        return result;

    uint32_t task = (link << 8) | 1u;
    llc_timer_fn timer = (llc_timer_fn)r_modules_funcs_p[196 / 4];
    timer(258u, task, *(const llc_halfword_t *)(env + 62));

    timer = (llc_timer_fn)r_modules_funcs_p[196 / 4];
    return timer(259u, task, *(const llc_halfword_t *)(env + 64));
}
