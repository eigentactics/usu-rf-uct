/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* Although the prototype has no parameters, the original forwards the
 * incoming a0 unchanged. A naked body preserves that register-level ABI. */
__attribute__((naked))
uint32_t llc_llcp_version_ind_pdu_send(void)
{
    __asm__ volatile (
        "lui   a5, 0x1\n\t"
        "addi  sp, sp, -32\n\t"
        "addi  a5, a5, -1780\n\t"
        "sh    a5, 8(sp)\n\t"
        "lui   a5, %hi(sdk_cfg_priv_opts + 0x34)\n\t"
        "lhu   a5, %lo(sdk_cfg_priv_opts + 0x34)(a5)\n\t"
        "sw    ra, 28(sp)\n\t"
        "addi  a1, sp, 8\n\t"
        "sh    a5, 10(sp)\n\t"
        "li    a5, 22\n\t"
        "sh    a5, 12(sp)\n\t"
        "lui   a5, %hi(r_ip_funcs_p)\n\t"
        "lw    a5, %lo(r_ip_funcs_p)(a5)\n\t"
        "li    a2, 0\n\t"
        "lw    a5, 1460(a5)\n\t"
        "jalr  ra, 0(a5)\n\t"
        "lw    ra, 28(sp)\n\t"
        "addi  sp, sp, 32\n\t"
        "ret\n\t"
    );
}
