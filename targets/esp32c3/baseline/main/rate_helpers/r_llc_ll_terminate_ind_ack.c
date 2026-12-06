/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

__attribute__((naked))
uint32_t r_llc_ll_terminate_ind_ack(void)
{
    /* The tail call forwards the incoming a0 unchanged. */
    __asm__(
        "lui a5, %hi(r_ip_funcs_p)\n\t"
        "lw a5, %lo(r_ip_funcs_p)(a5)\n\t"
        "li a1, 0\n\t"
        "lw a5, 1380(a5)\n\t"
        "jr a5\n\t"
    );
}
