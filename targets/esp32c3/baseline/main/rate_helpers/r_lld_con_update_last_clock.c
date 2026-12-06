/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t r_lld_con_update_last_clock(void)
{
    uint8_t *(*get_env)(void) = (uint8_t *(*)(void))r_ip_funcs_p[583];
    uint8_t *env = get_env();

    uint32_t (*get_clock)(void) = (uint32_t (*)(void))r_ip_funcs_p[153];
    uint32_t clock = get_clock();

    *(uint32_t *)(env + 80) = clock;
    return clock;
}
