/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

/* Model the value passed and returned in a0 by each indirect call. */
typedef uint32_t (*rv32_callback_t)(uint32_t);

uint32_t llm_cal_duplicate_scan_defer_count(uint32_t interval)
{
    if (((const uint8_t *)p_llm_env)[215] == 2)
        return interval;

    uint32_t config = ((rv32_callback_t)r_plf_funcs_p[60])(interval);
    if (*(const uint16_t *)((uintptr_t)config + 22u) == 0)
        return config;

    uint32_t state = ((rv32_callback_t)r_ip_funcs_p[585])(config);
    config = ((rv32_callback_t)r_plf_funcs_p[60])(state);

    int32_t numerator =
        (int32_t)*(const uint16_t *)((uintptr_t)config + 22u) * 1600;
    int32_t divisor = (int32_t)interval;
    /* RV32 DIV returns -1 when the divisor is zero. */
    int32_t count = divisor == 0 ? -1 : numerator / divisor;

    *(uint32_t *)((uintptr_t)state + 24u) = count == 0 ? 1u : (uint32_t)count;
    *(uint32_t *)((uintptr_t)state + 28u) = 0;
    return config;
}
