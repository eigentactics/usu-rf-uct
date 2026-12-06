/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_ic[];
extern void **g_osi_funcs_p;
extern int wifi_init_completed(void);
extern int wifi_mesh_rssi_threshold_set_progress(void *);
extern int ieee80211_ioctl(void *);

int esp_mesh_set_rssi_threshold_internal(const void *threshold)
{
    struct request {
        uint8_t command;
        uint8_t reserved_1[3];
        int (*handler)(void *);
        uint16_t flags;
        uint8_t option;
        uint8_t reserved_11;
        const void *argument;
        uint8_t reserved_16[8];
    };

    if (wifi_init_completed() == 0)
        return 0x3001;

    if (g_ic[0x1e9] <= 1)
        return 0x3002;

    if (threshold == NULL)
        return 0x102;

    void *(*zalloc)(size_t) = (void *(*)(size_t))g_osi_funcs_p[93];
    struct request *req = zalloc(24);

    if (req != NULL) {
        req->command = 72;
        req->handler = wifi_mesh_rssi_threshold_set_progress;
        req->flags = 0;
        req->option = 0;
        req->argument = threshold;
        (void)ieee80211_ioctl(req);
    }

    return 0;
}
