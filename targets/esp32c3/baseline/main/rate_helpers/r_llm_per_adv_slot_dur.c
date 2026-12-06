/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*duration_fn)(uint32_t, uint32_t);

uint32_t r_llm_per_adv_slot_dur(uint32_t len, void *phy)
{
    if (len > 1650u)
        ((assert_fn)r_plf_funcs_p[2])(0u, "llm_adv.c", 3280u);

    uint32_t full = (uint32_t)(uint8_t)(len / 240u + 1u) - 1u;
    uint32_t tail = (uint32_t)(uint16_t)(len - 240u * full) + 1u;
    uint32_t rate = (uint8_t)((uintptr_t)phy - 1u);

    uint32_t full_duration = ((duration_fn)r_modules_funcs_p[1])(255u, rate);
    uint32_t total = (full_duration + 300u) * full;

    uint32_t tail_duration =
        ((duration_fn)r_modules_funcs_p[1])((uint8_t)tail, rate);
    total += tail_duration + 300u;

    return (uint8_t)(total / 625u + 1u);
}
