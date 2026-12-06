/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_ble_util_buf_env;
extern void **r_plf_funcs_p;
extern void **r_osi_funcs_p;
extern void **r_modules_funcs_p;

/* Retain the RV32 a0 value across indirect calls without assuming that
   each table entry has a C return value. */
static inline uint32_t call_slot(void *entry, uint32_t arg0, uint32_t arg1,
                                 uint32_t arg2, uint32_t arg3)
{
    register uint32_t a0 __asm__("a0") = arg0;
    register uint32_t a1 __asm__("a1") = arg1;
    register uint32_t a2 __asm__("a2") = arg2;
    register uint32_t a3 __asm__("a3") = arg3;

    __asm__ volatile (
        "jalr ra, 0(%[entry])"
        : "+r"(a0), "+r"(a1), "+r"(a2), "+r"(a3)
        : [entry] "r"(entry)
        : "ra", "a4", "a5", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );
    return a0;
}

uint32_t r_ble_util_buf_acl_tx_free(uint32_t addr)
{
    const uint32_t index = (uint8_t)((addr - UINT32_C(0x9c00)) >> 10);
    const uint32_t element_offset = (index + 33u) * 8u;
    uint32_t a0 = addr;

    if (index > 11u) {
        a0 = call_slot(r_plf_funcs_p[3], index, addr,
                       (uintptr_t)"ble_util_buf.c", 406u);
    }

    const unsigned int use_first_list =
        index < ((const uint8_t *)p_ble_util_buf_env)[443];

    if (!use_first_list)
        a0 = call_slot(r_plf_funcs_p[45], addr, 0, 0, 0);

    (void)call_slot(r_osi_funcs_p[5], a0, 0, 0, 0);

    const uintptr_t env = (uintptr_t)p_ble_util_buf_env;
    a0 = call_slot(r_modules_funcs_p[use_first_list ? 19 : 17],
                   env + 16u, env + element_offset, 0, 0);

    return call_slot(r_osi_funcs_p[6], a0, 0, 0, 0);
}
