/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t p_lld_cca;

__attribute__((naked))
uint32_t r_lld_cca_con_evt_end_handle(void)
{
    /* If the handler slot is empty, return with the incoming a0 unchanged. */
    __asm__(
        "lui  a5, %hi(p_lld_cca)\n\t"
        "lw   a5, %lo(p_lld_cca)(a5)\n\t"
        "lw   a5, 0(a5)\n\t"
        "beqz a5, 1f\n\t"
        "li   a1, 1\n\t"
        "li   a0, 0\n\t"
        "jr   a5\n\t"
        "1:\n\t"
        "ret\n\t"
    );
}
