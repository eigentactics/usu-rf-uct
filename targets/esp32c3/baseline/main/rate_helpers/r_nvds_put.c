/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *sdk_cfg_priv_opts;
extern uint32_t f_nvds_put(uint32_t, uint32_t, uint32_t);

/* The tail call leaves the incoming argument registers untouched. */
__attribute__((naked))
uint32_t r_nvds_put(void)
{
    __asm__(
        "lui a5, %hi(sdk_cfg_priv_opts + 8)\n\t"
        "lbu a5, %lo(sdk_cfg_priv_opts + 8)(a5)\n\t"
        "beqz a5, 1f\n\t"
        "tail f_nvds_put\n"
        "1:\n\t"
        "li a0, 7\n\t"
        "ret\n\t"
    );
}
