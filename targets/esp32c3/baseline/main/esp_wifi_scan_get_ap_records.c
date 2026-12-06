/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "rate_helpers/net80211/ic.h"
#include "rate_helpers/net80211/ioctl.h"
#include "rate_helpers/net80211/osi_funcs.h"

extern uint8_t esp_mesh_quick_funcs[];
extern int wifi_get_ap_list_process(void *);

typedef bool (*mesh_check_fn)(void);

/* ESP_ERR_WIFI_BASE + 16 has no name in ESP-IDF v6.1.1 esp_wifi.h. */
#define ESP_ERR_WIFI_BASE_16 (ESP_ERR_WIFI_BASE + 16)

/*
 * Request: arg2 is the caller's record count (in: capacity, out: number
 * copied), arg3 the wifi_ap_record_t array.
 */
int esp_wifi_scan_get_ap_records(uint16_t *number, void *records)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;

    if (g_ic.init_state <= 1)
        return ESP_ERR_WIFI_NOT_STARTED;

    if (number == NULL || (*number != 0 && records == NULL))
        return ESP_ERR_INVALID_ARG;

    if (g_ic.mesh_enabled != 0) {
        mesh_check_fn mesh_check;
        memcpy(&mesh_check, esp_mesh_quick_funcs + 112, sizeof mesh_check);
        if (!mesh_check())
            return ESP_ERR_WIFI_BASE_16;
    }

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_GET_AP_LIST;
    req->arg.u16 = 0;
    req->arg.bytes[2] = 0;
    req->arg2.ptr = number;
    req->arg3.ptr = records;
    req->handler = wifi_get_ap_list_process;

    return ieee80211_ioctl(req);
}
