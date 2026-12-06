/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_osi_funcs_p;
extern uint32_t r_lld_adv_start_schedule_asap(uint32_t, uint32_t, uint32_t);

/* Forward the scheduler's result in a0 to the final hook and let that
 * hook return directly to the caller. */
__attribute__((naked))
uint32_t r_lld_adv_start_schedule_asap_hack(uint32_t, uint32_t, uint32_t)
{
    __asm__ volatile (
        "addi sp, sp, -32\n\t"
        "sw s0, 24(sp)\n\t"
        "lui s0, %hi(r_osi_funcs_p)\n\t"
        "lw t0, %lo(r_osi_funcs_p)(s0)\n\t"
        "sw ra, 28(sp)\n\t"
        "sw a0, 12(sp)\n\t"
        "lw t0, 20(t0)\n\t"
        "sw a1, 8(sp)\n\t"
        "sw a2, 4(sp)\n\t"
        "jalr ra, 0(t0)\n\t"
        "lw a2, 4(sp)\n\t"
        "lw a1, 8(sp)\n\t"
        "lw a0, 12(sp)\n\t"
        "call r_lld_adv_start_schedule_asap\n\t"
        "lw t0, %lo(r_osi_funcs_p)(s0)\n\t"
        "lw s0, 24(sp)\n\t"
        "lw ra, 28(sp)\n\t"
        "lw t0, 24(t0)\n\t"
        "addi sp, sp, 32\n\t"
        "jr t0\n\t"
    );
}
