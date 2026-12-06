/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void pm_register_connectionless_wake_window(void *);
extern void pm_unregister_connectionless_wake_window(void *);

int wifi_configure_wake_window_process(void *arg)
{
    const unsigned char *bytes = arg;
    const unsigned char enable = bytes[8];
    uint32_t window_addr;

    memcpy(&window_addr, bytes + 20, sizeof window_addr);
    void *window = (void *)(uintptr_t)window_addr;

    if (enable != 0)
        pm_register_connectionless_wake_window(window);
    else
        pm_unregister_connectionless_wake_window(window);

    return 0;
}
