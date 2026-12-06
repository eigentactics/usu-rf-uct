/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void (*s_wifi_gpio_debug_cb)(uint32_t, uint32_t);

void wifi_set_gpio_debug_cb(void *cb)
{
    if (cb)
        s_wifi_gpio_debug_cb = (void (*)(uint32_t, uint32_t))cb;
}
