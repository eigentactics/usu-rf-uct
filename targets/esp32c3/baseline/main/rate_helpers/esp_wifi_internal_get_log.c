/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern int wifi_init_completed(void);
extern uint32_t g_log_level;
extern uint32_t g_log_mod[];

int esp_wifi_internal_get_log(uint32_t *level, void *modules)
{
    if (!wifi_init_completed())
        return 0x3001;

    *level = g_log_level;

    /* Keep the external memcpy call even when built with optimization. */
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    copy(modules, g_log_mod, 24);

    return 0;
}
