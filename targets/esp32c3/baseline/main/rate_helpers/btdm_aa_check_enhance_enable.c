/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "btdm/variant.h"

#if !BTDM_FLASH_VARIANT
extern void **r_ip_funcs_p;
extern uint8_t r_lld_adv_utils_verify_aa[];
#endif

#if BTDM_FLASH_VARIANT
/* The flash build has no ROM-table patch here: the body is a bare return
   (a0 unchanged). */
__attribute__((naked))
uint32_t btdm_aa_check_enhance_enable(void)
{
    __asm__("ret");
}
#else
uint32_t btdm_aa_check_enhance_enable(void)
{
    uint32_t incoming_a0;

    /* The original returns without changing a0. */
    __asm__ volatile (
        "mv %[result], a0\n\t"
        "lui a5, %%hi(r_ip_funcs_p)\n\t"
        "lw a5, %%lo(r_ip_funcs_p)(a5)\n\t"
        "lui a4, 0x1\n\t"
        "add a5, a5, a4\n\t"
        "lui a4, %%hi(r_lld_adv_utils_verify_aa)\n\t"
        "addi a4, a4, %%lo(r_lld_adv_utils_verify_aa)\n\t"
        "sw a4, -1568(a5)"
        : [result] "=r" (incoming_a0)
        :
        : "a4", "a5", "memory"
    );

    return incoming_a0;
}
#endif
