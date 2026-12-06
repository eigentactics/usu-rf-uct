/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stdint.h>

extern void *pAkTrans;
extern void **g_osi_funcs_p;
extern void *SC_TAG;

static const char kiss_head_not_null[]
    __asm__(".Lkiss_head_not_null") __attribute__((used)) =
    "E (%d) %s: pkiss head not null\n";

static const char kiss_malloc_error[]
    __asm__(".Lkiss_malloc_error") __attribute__((used)) =
    "E (%d) %s: Init p_listen malloc err\n";

/*
 * The success epilogue leaves a0 untouched. In particular, when the
 * existing allocation is kept without logging, it returns the incoming a0.
 * Use a naked body to preserve that register behavior.
 */
__attribute__((naked))
uint32_t KISS_Init_Glob_Trans(void)
{
    __asm__ volatile (
        "addi sp, sp, -48\n"
        "sw ra, 44(sp)\n"
        "sw s0, 40(sp)\n"
        "sw s1, 36(sp)\n"
        "sw s2, 32(sp)\n"
        "sw s3, 28(sp)\n"

        "la s0, pAkTrans\n"
        "lw a4, 0(s0)\n"
        "la s1, g_osi_funcs_p\n"
        "lw a5, 0(s1)\n"
        "bnez a4, .Lkiss_existing\n"

        "lw a5, 368(a5)\n"
        "li a0, 216\n"
        "li a1, 1\n"
        "jalr a5\n"
        "sw a0, 0(s0)\n"

        ".Lkiss_check:\n"
        "lw a5, 0(s0)\n"
        "bnez a5, .Lkiss_return\n"
        "lw a5, 0(s1)\n"
        "beqz a5, .Lkiss_restart\n"
        "lw s0, 332(a5)\n"
        "beqz s0, .Lkiss_restart\n"
        "la s1, SC_TAG\n"
        "lw a1, 0(s1)\n"
        "lw a5, 340(a5)\n"
        "sw a1, 12(sp)\n"
        "jalr a5\n"
        "lw a4, 0(s1)\n"
        "lw a1, 12(sp)\n"
        "la a2, .Lkiss_malloc_error\n"
        "mv a3, a0\n"
        "li a0, 1\n"
        "jalr s0\n"

        ".Lkiss_restart:\n"
        "lw ra, 44(sp)\n"
        "lw s0, 40(sp)\n"
        "lw s1, 36(sp)\n"
        "lw s2, 32(sp)\n"
        "lw s3, 28(sp)\n"
        "li a0, 0\n"
        "addi sp, sp, 48\n"
        "tail sc_smartconfig_restart\n"

        ".Lkiss_existing:\n"
        "beqz a5, .Lkiss_return\n"
        "lw s2, 332(a5)\n"
        "beqz s2, .Lkiss_return\n"
        "la s3, SC_TAG\n"
        "lw a1, 0(s3)\n"
        "lw a5, 340(a5)\n"
        "sw a1, 12(sp)\n"
        "jalr a5\n"
        "lw a4, 0(s3)\n"
        "lw a1, 12(sp)\n"
        "la a2, .Lkiss_head_not_null\n"
        "mv a3, a0\n"
        "li a0, 1\n"
        "jalr s2\n"
        "j .Lkiss_check\n"

        ".Lkiss_return:\n"
        "lw ra, 44(sp)\n"
        "lw s0, 40(sp)\n"
        "lw s1, 36(sp)\n"
        "lw s2, 32(sp)\n"
        "lw s3, 28(sp)\n"
        "addi sp, sp, 48\n"
        "ret\n"
    );
}
