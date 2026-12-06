/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"
#include "phy/regs.h"

/* Forward the final delay's raw a0 value without declaring a return type
   for ets_delay_us that conflicts with its void prototype. */
extern uint32_t force_txrx_off_final_delay(uint32_t)
    __asm__("force_txrx_off_final_delay");

__asm__(
    ".pushsection .text.force_txrx_off_final_delay,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".local force_txrx_off_final_delay\n"
    ".type force_txrx_off_final_delay, @function\n"
    "force_txrx_off_final_delay:\n"
    "    tail ets_delay_us\n"
    ".size force_txrx_off_final_delay, .-force_txrx_off_final_delay\n"
    ".popsection\n"
);

uint32_t force_txrx_off(uint32_t enable)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + UINT32_C(0x110));
    const uint32_t mask = UINT32_C(0xfffff0ff);
    uint32_t value = *reg & mask;

    *reg = value | (enable ? UINT32_C(0x800) : UINT32_C(0x200));
    ets_delay_us(1);

    value = *reg & mask;
    *reg = value | (enable ? UINT32_C(0xa00) : UINT32_C(0));

    return force_txrx_off_final_delay(1);
}
