/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_param.h"

typedef uint32_t alias_uint32_t __attribute__((__may_alias__));

static uint32_t save_pbus_reg_impl(uint32_t incoming_a0)
    __asm__("save_pbus_reg_impl") __attribute__((__used__, __noinline__));

static uint32_t save_pbus_reg_impl(uint32_t incoming_a0)
{
    volatile uint32_t *const regs =
        (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0xe0u);
    volatile alias_uint32_t *const saved =
        (volatile alias_uint32_t *)(void *)(PHY_PARAM_BYTES + 804);

    saved[0] = regs[0];
    saved[1] = regs[1];
    saved[2] = regs[2];
    saved[3] = regs[3];
    saved[4] = regs[4];
    saved[5] = regs[5];

    return incoming_a0;
}

__attribute__((__naked__))
uint32_t save_pbus_reg(void)
{
    /* The original returns without changing the incoming a0. */
    __asm__("tail save_pbus_reg_impl");
}
