/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stdint.h>

extern void *pETGuideGlob;
extern void *pCHListHead;
extern void *pCHListTral;
extern void **g_osi_funcs_p;
extern uint32_t sc_smartconfig_restart(uint32_t);

/* On success the original leaves a0 unchanged except for allocator returns.
   A naked body preserves the incoming a0 when neither allocation is needed. */
__attribute__((naked))
uint32_t TOUCH_Init_guide_glob(void)
{
    __asm__(
        "addi sp, sp, -16\n"
        "sw s0, 8(sp)\n"
        "sw ra, 12(sp)\n"

        "la s0, pETGuideGlob\n"
        "lw a5, 0(s0)\n"
        "bnez a5, 1f\n"
        "la a5, g_osi_funcs_p\n"
        "lw a5, 0(a5)\n"
        "lw a5, 368(a5)\n"
        "li a0, 92\n"
        "li a1, 1\n"
        "jalr ra, 0(a5)\n"
        "sw a0, 0(s0)\n"
        "beqz a0, 3f\n"

        "1:\n"
        "la s0, pCHListHead\n"
        "lw a5, 0(s0)\n"
        "bnez a5, 2f\n"
        "la a5, g_osi_funcs_p\n"
        "lw a5, 0(a5)\n"
        "lw a5, 368(a5)\n"
        "li a0, 16\n"
        "li a1, 1\n"
        "jalr ra, 0(a5)\n"
        "sw a0, 0(s0)\n"
        "sw zero, 12(a0)\n"

        "2:\n"
        "lw a5, 0(s0)\n"
        "beqz a5, 3f\n"
        "la a4, pCHListTral\n"
        "sw a5, 0(a4)\n"
        "lw ra, 12(sp)\n"
        "lw s0, 8(sp)\n"
        "addi sp, sp, 16\n"
        "ret\n"

        "3:\n"
        "lw ra, 12(sp)\n"
        "lw s0, 8(sp)\n"
        "addi sp, sp, 16\n"
        "li a0, 0\n"
        "tail sc_smartconfig_restart\n"
    );
}
