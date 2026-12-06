/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_param.h"

uint32_t ram1_set_pbus_reg(void);

/*
 * The original leaves a0 unchanged. Bind the implementation to the public
 * symbol and model the incoming a0 as an explicit RV32 ABI argument.
 */
uint32_t ram1_set_pbus_reg_impl(uint32_t incoming_a0)
    __asm__("ram1_set_pbus_reg") __attribute__((section(".iram1")));

uint32_t ram1_set_pbus_reg_impl(uint32_t incoming_a0)
{
    for (unsigned int offset = 0; offset < 24; offset += 4) {
        const uint8_t *p = PHY_PARAM_BYTES + 804 + offset;
        uint32_t value = (uint32_t)p[0]
                       | ((uint32_t)p[1] << 8)
                       | ((uint32_t)p[2] << 16)
                       | ((uint32_t)p[3] << 24);

        *(volatile uint32_t *)((uintptr_t)(DR_REG_FE_BASE + 0xe0u) + offset) = value;
    }

    return incoming_a0;
}
