/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *sdk_cfg_priv_opts;

__attribute__((naked))
uint32_t r_rwip_sw_int_req(void)
{
    /* The original leaves a0 unchanged, including at return. */
    __asm__(
        "lui a3, %hi(sdk_cfg_priv_opts + 0x45)\n\t"
        "lbu a3, %lo(sdk_cfg_priv_opts + 0x45)(a3)\n\t"
        "lui a5, 0x60031\n\t"
        "lui a4, 0x1\n\t"
        "sw a4, 24(a5)\n\t"
        "beqz a3, 1f\n\t"
        "sw a4, 0x38c(a5)\n\t"
        "1:\n\t"
        "lw a3, 12(a5)\n\t"
        "or a3, a3, a4\n\t"
        "sw a3, 12(a5)\n\t"
        "lw a3, 0(a5)\n\t"
        "lui a4, 0x8000\n\t"
        "or a3, a3, a4\n\t"
        "sw a3, 0(a5)\n\t"
        "ret\n\t"
    );
}
