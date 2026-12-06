/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

uint32_t rom_tsens_code_read(void)
{
    return *(volatile uint32_t *)(uintptr_t)APB_SARADC_APB_TSENS_CTRL_REG &
           APB_SARADC_TSENS_OUT;
}
