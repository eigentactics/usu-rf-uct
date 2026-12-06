/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern uint8_t r_lld_hw_cca_isr_eco[];
extern uint8_t r_lld_sw_cca_isr_eco[];

uint32_t ble_cca_funcs_reset(void)
{
    /* The original leaves the incoming return register unchanged. */
    register uint32_t incoming_a0 __asm__("a0");
    __asm__ volatile ("" : "=r"(incoming_a0) : : "memory");

    void *volatile *table = r_ip_funcs_p;
    table[592 / 4] = r_lld_hw_cca_isr_eco;
    table[2364 / 4] = r_lld_hw_cca_isr_eco;
    table[688 / 4] = r_lld_sw_cca_isr_eco;

    return incoming_a0;
}
