/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

__attribute__((naked))
uint32_t llc_ll_pause_enc_req_pdu_send(void)
{
    /* Forward the incoming a0 unchanged and return the callback's a0. */
    __asm__(
        "addi sp, sp, -32\n\t"
        "li   a5, 10\n\t"
        "sb   a5, 12(sp)\n\t"
        "lui  a5, %hi(r_ip_funcs_p)\n\t"
        "lw   a5, %lo(r_ip_funcs_p)(a5)\n\t"
        "sw   ra, 28(sp)\n\t"
        "addi a1, sp, 12\n\t"
        "lw   a5, 1460(a5)\n\t"
        "li   a2, 0\n\t"
        "jalr ra, 0(a5)\n\t"
        "lw   ra, 28(sp)\n\t"
        "addi sp, sp, 32\n\t"
        "ret\n\t"
    );
}
