/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stdint.h>

/* Keep the register handoffs intact without assuming C prototypes for
 * the two OS table entries. The second entry is a tail call. */
__attribute__((naked))
uintptr_t r_lld_adv_start_schedule_asap_hack(
    uintptr_t arg0 __attribute__((unused)),
    uintptr_t arg1 __attribute__((unused)),
    uintptr_t arg2 __attribute__((unused)))
{
    __asm__ volatile (
        "addi sp, sp, -32\n\t"
        "sw s0, 24(sp)\n\t"
        "sw s1, 20(sp)\n\t"
        "sw s2, 16(sp)\n\t"
        "sw s3, 12(sp)\n\t"
        "sw ra, 28(sp)\n\t"

        "mv s0, a0\n\t"
        "mv s2, a1\n\t"
        "mv s1, a2\n\t"
        "li a0, 0x404000d9\n\t"
        "mv a1, s1\n\t"
        "mv a2, s0\n\t"
        "call r_ble_log_internal_x2\n\t"

        "lui s3, %hi(r_osi_funcs_p)\n\t"
        "lw a5, %lo(r_osi_funcs_p)(s3)\n\t"
        "lw a5, 20(a5)\n\t"
        "jalr ra, 0(a5)\n\t"

        "mv a0, s0\n\t"
        "mv a1, s2\n\t"
        "mv a2, s1\n\t"
        "call r_lld_adv_start_schedule_asap\n\t"

        /* Reload the table after scheduling and leave a0 untouched. */
        "lw a5, %lo(r_osi_funcs_p)(s3)\n\t"
        "lw s0, 24(sp)\n\t"
        "lw ra, 28(sp)\n\t"
        "lw s1, 20(sp)\n\t"
        "lw s2, 16(sp)\n\t"
        "lw s3, 12(sp)\n\t"
        "lw a5, 24(a5)\n\t"
        "addi sp, sp, 32\n\t"
        "jr a5\n\t"
    );
}
