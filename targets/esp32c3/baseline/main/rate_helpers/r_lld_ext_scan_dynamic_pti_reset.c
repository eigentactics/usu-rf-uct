/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_scan_env[];
extern void **r_ip_funcs_p;

typedef uint32_t __attribute__((__may_alias__)) scan_env_word_t;
typedef uint32_t (*scan_pti_fn_t)(uint32_t, uint32_t);

uint32_t r_lld_ext_scan_dynamic_pti_reset(uint32_t arg)
{
    if (arg == 0)
        return arg;

    uintptr_t env = *(const scan_env_word_t *)(const void *)lld_scan_env;
    if (*(const uint8_t *)(env + 23u) == 0)
        return arg;

    if (*(const uint8_t *)((uintptr_t)arg + 61u) != 0)
        return arg;

    return ((scan_pti_fn_t)r_ip_funcs_p[984u / sizeof(void *)])(arg, 1u);
}
