/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stdio.h>

extern uint8_t mesh_w50_strid_0[16];

static const char *const wifi_event_names[69] = {
    [0]  = "WIFI_EVENT_WIFI_READY",
    [1]  = "WIFI_EVENT_SCAN_DONE",
    [2]  = "WIFI_EVENT_STA_START",
    [3]  = "WIFI_EVENT_STA_STOP",
    [4]  = "WIFI_EVENT_STA_CONNECTED",
    [5]  = "WIFI_EVENT_STA_DISCONNECTED",
    [6]  = "WIFI_EVENT_STA_AUTHMODE_CHANGE",
    [7]  = "WIFI_EVENT_STA_WPS_ER_SUCCESS",
    [8]  = "WIFI_EVENT_STA_WPS_ER_FAILED",
    [9]  = "WIFI_EVENT_STA_WPS_ER_TIMEOUT",
    [10] = "WIFI_EVENT_STA_WPS_ER_PIN",
    [12] = "WIFI_EVENT_AP_START",
    [13] = "WIFI_EVENT_AP_STOP",
    [14] = "WIFI_EVENT_AP_STACONNECTED",
    [15] = "WIFI_EVENT_AP_STADISCONNECTED",
    [16] = "WIFI_EVENT_AP_PROBEREQRECVED",
    [54] = "WIFI_EVENT_MESH_IE_CHANGE",
    [55] = "WIFI_EVENT_MESH_STOP_VOTE",
    [56] = "WIFI_EVENT_MESH_ROOTS_DIRECT",
    [57] = "WIFI_EVENT_MESH_ROOTS_FORWARD",
    [58] = "WIFI_EVENT_MESH_ROOTS_YIELD",
    [59] = "WIFI_EVENT_MESH_ROOTS_GONE",
    [60] = "WIFI_EVENT_MESH_ROOTS_ELIMINATED",
    [61] = "WIFI_EVENT_MESH_WEAK_RSSI",
    [63] = "WIFI_EVENT_MESH_PARENT_ASSOCIE",
    [64] = "WIFI_EVENT_MESH_PARENT_CANDIDATE",
    [65] = "WIFI_EVENT_MESH_MAP_BEACON",
    [66] = "WIFI_EVENT_MESH_CHANNEL_SWITCH",
    [67] = "WIFI_EVENT_MESH_ROUTER",
    [68] = "WIFI_EVENT_MESH_MAC_STACONNECTED",
};

uint32_t wifi_event_id2str(uint32_t id)
{
    if (id < sizeof wifi_event_names / sizeof wifi_event_names[0]) {
        const char *name = wifi_event_names[id];
        if (name != NULL)
            return (uint32_t)(uintptr_t)name;
    }

    (void)sprintf((char *)mesh_w50_strid_0, "Unknown id:%d", (int)id);
    return (uint32_t)(uintptr_t)mesh_w50_strid_0;
}
