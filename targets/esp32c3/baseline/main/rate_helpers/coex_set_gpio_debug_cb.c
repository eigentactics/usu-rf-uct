/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

void coex_set_gpio_debug_cb(coex_gpio_debug_cb_t cb)
{
    s_coex_gpio_debug_cb = cb;
}
