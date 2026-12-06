/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_SC_Select;
extern uint32_t smartconfig_get_status(void);

uint32_t esp_smartconfig_set_type_local(uint32_t type)
{
    if (smartconfig_get_status() != 0u)
        return UINT32_MAX;

    if (type <= 3u)
        g_SC_Select = type;

    return 0u;
}
