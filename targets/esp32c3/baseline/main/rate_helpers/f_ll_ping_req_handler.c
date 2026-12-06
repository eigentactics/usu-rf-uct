/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void llc_ll_ping_rsp_pdu_send(void);

__attribute__((naked))
uint32_t f_ll_ping_req_handler(void)
{
    /* Forward the incoming registers unchanged to the response sender. */
    __asm__(
        "addi sp, sp, -16\n\t"
        "sw ra, 12(sp)\n\t"
        "call llc_ll_ping_rsp_pdu_send\n\t"
        "lw ra, 12(sp)\n\t"
        "li a0, 0\n\t"
        "addi sp, sp, 16\n\t"
        "ret\n\t"
    );
}
