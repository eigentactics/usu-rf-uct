/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **g_osi_funcs_p;
extern int wifi_init_completed(void);
extern int wifi_mesh_router_bssid_set_progress(void *);
extern int ieee80211_ioctl(void *);

int esp_mesh_set_router_bssid(const uint8_t *bssid)
{
    struct request {
        uint8_t command;
        uint8_t reserved0[3];
        int (*handler)(void *);
        uint16_t flags;
        uint8_t option;
        uint8_t reserved1;
        const uint8_t *arg;
        uint8_t reserved2[8];
    };

    if (!wifi_init_completed())
        return 0x3001;
    if (bssid == NULL)
        return 0x102;

    void *(*zalloc)(size_t) =
        (void *(*)(size_t))g_osi_funcs_p[372 / sizeof(void *)];
    struct request *req = zalloc(24);
    if (req == NULL)
        return 0x101;

    req->command = 62;
    req->flags = 0;
    req->option = 0;
    req->arg = bssid;
    req->handler = wifi_mesh_router_bssid_set_progress;

    return ieee80211_ioctl(req);
}
