/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/osi_funcs.h"

extern const char *WIFI_EVENT;
extern void wifi_log(int, int, int, const char *, ...);

int wifi_event_post(int32_t event_id, void *data, uint32_t data_size)
{
    int result = g_osi_funcs_p->_event_post(WIFI_EVENT, event_id, data,
                                            data_size, UINT32_MAX);

    if (result != 0)
        wifi_log(1, 0x800, 1, "failed to post WiFi event=%d ret=%d",
                 (int)event_id, result);

    return result;
}
