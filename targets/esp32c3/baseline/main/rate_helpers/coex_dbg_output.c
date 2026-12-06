/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

__attribute__((section(".iram1.3")))
void coex_dbg_output(uint32_t event, uint32_t sig)
{
    if (s_coex_gpio_debug_cb != NULL)
        s_coex_gpio_debug_cb((int)event, (int)sig);
}
