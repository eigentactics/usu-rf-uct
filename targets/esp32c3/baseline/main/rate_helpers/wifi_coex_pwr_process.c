/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int pm_coex_pwr_configure(uint8_t);

int wifi_coex_pwr_process(void *arg)
{
    return pm_coex_pwr_configure(((const uint8_t *)arg)[8] != 0);
}
