/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t g_ble_ext_config[36];

uint32_t ble_ext_config_init(void)
{
    /* Keep the external call rather than letting the compiler inline it. */
    void *(*volatile clear)(void *, int, size_t) = memset;
    return (uint32_t)(uintptr_t)clear(g_ble_ext_config, 0,
                                     sizeof g_ble_ext_config);
}
