/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t hci_tl_env[];
extern void **r_ip_funcs_p;

/* The inactive path returns with the incoming value of a0 unchanged. */
__attribute__((naked))
uint32_t r_hci_tx_trigger(void)
{
    __asm__(
        "lui a5, %hi(hci_tl_env+20)\n\t"
        "lbu a4, %lo(hci_tl_env+20)(a5)\n\t"
        "li a5, 1\n\t"
        "bne a4, a5, 1f\n\t"
        "lui a5, %hi(r_ip_funcs_p)\n\t"
        "lw a5, %lo(r_ip_funcs_p)(a5)\n\t"
        "lw a5, 104(a5)\n\t"
        "jr a5\n\t"
        "1:\n\t"
        "ret\n\t"
    );
}
