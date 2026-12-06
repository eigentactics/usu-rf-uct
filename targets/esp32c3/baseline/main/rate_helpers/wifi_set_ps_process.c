/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void pm_set_sleep_type(uint8_t);

int wifi_set_ps_process(void *arg)
{
    pm_set_sleep_type(((const unsigned char *)arg)[8]);
    return 0;
}
