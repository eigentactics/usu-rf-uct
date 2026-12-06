/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

uint32_t lld_adv_rep_ind_handler(void)
{
    typedef void (*platform_callback_t)(uint32_t, const char *, uint32_t);
    platform_callback_t callback = (platform_callback_t)r_plf_funcs_p[2];

    /* Replace "" with the original .LC0 literal for exact equivalence:
       the disassembly gives its relocation, but not its contents. */
    callback(0, "llm_scan.c", 0xA3B);
    return 0;
}
