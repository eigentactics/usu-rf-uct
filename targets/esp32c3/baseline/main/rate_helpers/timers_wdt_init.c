/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The original passes a stack word to rtc_wdt_init after modifying only
 * its low halfword. Preserve the incoming stack bits rather than reading
 * an uninitialized C object or substituting a constant.
 */
__attribute__((naked))
uint32_t timers_wdt_init(uint32_t stage, uint32_t action, uint32_t hold)
{
    __asm__(
        "addi sp, sp, -48\n"
        "lhu  a5, 28(sp)\n"
        "sw   ra, 44(sp)\n"
        "sw   s0, 40(sp)\n"
        "andi a5, a5, 0xc0\n"
        "ori  a5, a5, 0x73f\n"
        "sw   s1, 36(sp)\n"
        "sh   a5, 28(sp)\n"
        "mv   s1, a1\n"
        "mv   s0, a0\n"
        "sw   a2, 12(sp)\n"
        "call rtc_wdt_unlock\n"
        "lw   a2, 12(sp)\n"
        "andi s0, s0, 0xff\n"
        "mv   a0, s0\n"
        "mv   a1, a2\n"
        "call set_rtc_wdt_stg_hold_len\n"
        "mv   a0, s0\n"
        "andi a1, s1, 0xff\n"
        "call set_rtc_wdt_stg_act\n"
        "lw   s0, 40(sp)\n"
        "lw   a0, 28(sp)\n"
        "lw   ra, 44(sp)\n"
        "lw   s1, 36(sp)\n"
        "addi sp, sp, 48\n"
        "tail rtc_wdt_init\n"
    );
}
