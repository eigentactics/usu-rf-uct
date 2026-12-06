/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **g_osi_funcs_p;
extern int wifi_init_completed(void);
extern int wifi_mesh_router_bssid_get_progress(void *);
extern int ieee80211_ioctl(void *);

struct mesh_router_bssid_request {
    uint8_t opcode;
    uint8_t reserved_1[3];
    int (*handler)(void *);
    uint16_t field_8;
    uint8_t field_10;
    uint8_t reserved_11;
    uint8_t *bssid;
    uint8_t reserved_16[8];
};

int esp_mesh_get_router_bssid(uint8_t *bssid)
{
    if (!wifi_init_completed())
        return 0x3001;

    if (bssid == NULL)
        return 0x102;

    void *(*zalloc)(size_t) = (void *(*)(size_t))g_osi_funcs_p[372 / 4];
    struct mesh_router_bssid_request *req = zalloc(24);
    if (req == NULL)
        return 0x101;

    req->opcode = 63;
    req->field_8 = 0;
    req->field_10 = 0;
    req->bssid = bssid;
    req->handler = wifi_mesh_router_bssid_get_progress;

    return ieee80211_ioctl(req);
}
