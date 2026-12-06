/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

void hal_set_extern_coex_gpio(uint32_t gpio)
{
    COEX_REG(COEX_HW_EXT_GPIO_REG) = (COEX_REG(COEX_HW_EXT_GPIO_REG) & ~7u) | (gpio & 7u);
}
