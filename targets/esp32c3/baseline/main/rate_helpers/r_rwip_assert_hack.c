/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "btdm/placement.h"

extern uint8_t g_bt_plf_log_level[];
extern void **r_osi_funcs_p;
extern int ets_printf(const char *, ...);

static const char assert_format[]
    __asm__(".Lrwip_assert_format") __attribute__((used)) = "BLE assert %s %d, param %08x %08x\n";

__attribute__((naked, section(C3_BTDM_SECTION(".iram1.1", ".text.r_rwip_assert_hack"))))
uint32_t r_rwip_assert_hack(uint32_t arg0, uint32_t arg1,
                           uint32_t arg2, uint32_t arg3)
{
    /* Keep the tail call's register state, including any changes made
       by ets_printf, without assuming a prototype for the table entry. */
    __asm__(
        "lui a5, %hi(g_bt_plf_log_level)\n"
        "lw a5, %lo(g_bt_plf_log_level)(a5)\n"
        "blez a5, 1f\n"

        "mv a4, a3\n"
        "mv a3, a2\n"
        "mv a2, a1\n"
        "mv a1, a0\n"
        "lui a0, %hi(.Lrwip_assert_format)\n"
        "addi sp, sp, -16\n"
        "addi a0, a0, %lo(.Lrwip_assert_format)\n"
        "sw ra, 12(sp)\n"
        "call ets_printf\n"

        "lui a5, %hi(r_osi_funcs_p)\n"
        "lw a5, %lo(r_osi_funcs_p)(a5)\n"
        "lw ra, 12(sp)\n"
        "lw a5, 248(a5)\n"
        "addi sp, sp, 16\n"
        "jr a5\n"

        "1:\n"
        "lui a5, %hi(r_osi_funcs_p)\n"
        "lw a5, %lo(r_osi_funcs_p)(a5)\n"
        "lw a5, 248(a5)\n"
        "jr a5\n"
    );
}
