/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void pm_tbtt_quick_wake_configure(uint8_t);

int wifi_tbtt_quick_wake_configure_process(void *arg)
{
    const unsigned char *bytes = arg;
    pm_tbtt_quick_wake_configure((uint8_t)(bytes[8] != 0));
    return 0;
}
