/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern int ic_update_listen_interval(uint16_t);

int wifi_update_listen_interval_process(void *arg)
{
    uint16_t interval;
    memcpy(&interval, (const unsigned char *)arg + 12, sizeof interval);
    return ic_update_listen_interval(interval);
}
