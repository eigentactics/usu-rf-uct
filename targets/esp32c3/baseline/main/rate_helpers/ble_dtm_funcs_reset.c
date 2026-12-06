/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern uint8_t r_lld_test_stop_hack[];
extern uint8_t r_lld_test_frm_isr_hack[];

uint32_t ble_dtm_funcs_reset(void)
{
    register uint32_t result __asm__("a0");

    /* The original leaves the incoming value in a0 unchanged. */
    __asm__ volatile (
        "lui t0, %%hi(r_ip_funcs_p)\n\t"
        "lw t0, %%lo(r_ip_funcs_p)(t0)\n\t"
        "lui t1, %%hi(r_lld_test_stop_hack)\n\t"
        "addi t1, t1, %%lo(r_lld_test_stop_hack)\n\t"
        "sw t1, 540(t0)\n\t"
        "lui t1, %%hi(r_lld_test_frm_isr_hack)\n\t"
        "addi t1, t1, %%lo(r_lld_test_frm_isr_hack)\n\t"
        "sw t1, 520(t0)"
        : "=r" (result)
        :
        : "t0", "t1", "memory"
    );

    return result;
}
