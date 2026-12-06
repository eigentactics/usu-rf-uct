/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

/* Number of coexist GPIO debug events (esp_coexist_debug.h consumer). */
int coex_gpio_debug_max_event_get(void)
{
    return 5;
}
