/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern uint8_t r_lld_init_start_hack[];

uint32_t ble_init_funcs_reset(void)
{
    /* The original returns with the incoming a0 unchanged. */
    register uint32_t result __asm__("a0");
    __asm__ volatile ("" : "=r"(result) : : "memory");

    r_ip_funcs_p[1172 / sizeof(void *)] = r_lld_init_start_hack;

    return result;
}
