/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void *r_h4tl_eif_p;
extern uint8_t unloaded_area[];

typedef uint32_t (*reset_callback_t)(uint32_t);
typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t r_platform_reset(uint32_t reason)
{
    uint32_t result = ((reset_callback_t)r_plf_funcs_p[14])(reason);

    if (*(const volatile uint8_t *)((uintptr_t)result + 23u) == 0u) {
        void **eif = (void **)r_h4tl_eif_p;
        result = ((reset_callback_t)eif[5])(result);
    }

    uintptr_t destination =
        (uintptr_t)*(const volatile alias_u32 *)(const void *)unloaded_area;
    *(volatile alias_u32 *)destination = reason;

    if (reason == UINT32_C(0xc3c3c3c3) ||
        reason == UINT32_C(0xa5a5a5a5)) {
        return result;
    }

    /* Preserve a0 while transferring control to address zero. */
    register uint32_t a0_value __asm__("a0") = result;
    __asm__ volatile ("jr zero" : : "r"(a0_value) : "memory");
    __builtin_unreachable();
}
