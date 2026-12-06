/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_ET_TimeOut;
extern uint32_t smartconfig_get_status(void);

uint32_t esp_esptouch_set_timeout_local(uint32_t timeout)
{
    if (smartconfig_get_status() != 0u)
        return UINT32_MAX;

    g_ET_TimeOut = timeout < 15u ? 15u : timeout;
    return 0u;
}
