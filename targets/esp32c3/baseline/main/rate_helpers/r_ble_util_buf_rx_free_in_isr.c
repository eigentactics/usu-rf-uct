/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_ble_util_buf_env;
extern void **r_modules_funcs_p;
extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;

/* Capture the RV32 a0 result without assuming a C return type for the slot. */
static inline uint32_t call_slot(void *target, uintptr_t arg0, uintptr_t arg1,
                                 uintptr_t arg2, uintptr_t arg3)
{
    register uintptr_t a0 __asm__("a0") = arg0;
    register uintptr_t a1 __asm__("a1") = arg1;
    register uintptr_t a2 __asm__("a2") = arg2;
    register uintptr_t a3 __asm__("a3") = arg3;

    __asm__ volatile (
        "jalr ra, 0(%[target])"
        : "+r"(a0), "+r"(a1), "+r"(a2), "+r"(a3)
        : [target] "r"(target)
        : "ra", "a4", "a5", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );
    return (uint32_t)a0;
}

uint32_t r_ble_util_buf_rx_free_in_isr(uint32_t rx_buf)
{
    const uint32_t index = (uint8_t)((rx_buf - UINT32_C(0x7805)) >> 10);
    uint32_t result = rx_buf;

    if (index > 8u) {
        result = call_slot(r_plf_funcs_p[3], index, rx_buf,
                           (uintptr_t)"ble_util_buf.c", 338u);
    }

    (void)call_slot(r_osi_funcs_p[5], result, 0, 0, 0);

    const uintptr_t env = (uintptr_t)p_ble_util_buf_env;
    result = call_slot(r_modules_funcs_p[17], env + 8u,
                       env + 8u * (index + 24u), 0, 0);

    return call_slot(r_osi_funcs_p[6], result, 0, 0, 0);
}
