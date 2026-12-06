/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_SC_Select;

uint32_t esp_smartconfig_get_type(void)
{
    return g_SC_Select;
}
