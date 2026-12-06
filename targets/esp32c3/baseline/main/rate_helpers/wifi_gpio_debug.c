/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void (*s_wifi_gpio_debug_cb)(uint32_t, uint32_t);

void wifi_gpio_debug(uint32_t arg0, uint32_t arg1)
{
    void (*cb)(uint32_t, uint32_t) = s_wifi_gpio_debug_cb;

    if (cb)
        cb(arg0, arg1);
}
