/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t w56_lld_first_boot[];
extern uint8_t lld_rpa_renew_env[];
extern void **r_osi_funcs_p;
extern void **r_ip_funcs_p;

/* Model the incoming and outgoing a0 values at each RV32 call. */
typedef uint32_t (*rv32_call_t)(uint32_t);
extern uint32_t llm_rpa_renew_timer_start(uint32_t a0);

typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t lld_rpa_renew_start(uint32_t flags)
{
    uint32_t a0 = flags;

    if (w56_lld_first_boot[0] != 0) {
        a0 = ((rv32_call_t)r_osi_funcs_p[34])(a0);
        a0 = (a0 & UINT32_C(0x003fffff)) | UINT32_C(0x80000000);
        *(volatile uint32_t *)(uintptr_t)UINT32_C(0x60031178) = a0;

        a0 = ((rv32_call_t)r_osi_funcs_p[34])(a0);
        a0 = (a0 & UINT32_C(0x003fffff)) | UINT32_C(0x80000000);
        *(volatile uint32_t *)(uintptr_t)UINT32_C(0x6003117c) = a0;

        w56_lld_first_boot[0] = 0;
    }

    if ((flags & UINT32_C(2)) == 0)
        return a0;

    if (*(const alias_u32 *)(const void *)lld_rpa_renew_env == 0)
        a0 = ((rv32_call_t)r_ip_funcs_p[165])(a0);

    return llm_rpa_renew_timer_start(a0);
}
