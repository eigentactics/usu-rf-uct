/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_wps_start;

int wifi_wps_start(void *arg)
{
    (void)arg;
    s_wps_start = 1;
    return 0;
}
