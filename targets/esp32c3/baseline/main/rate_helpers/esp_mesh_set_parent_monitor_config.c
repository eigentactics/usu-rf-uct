/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **g_osi_funcs_p;
extern int wifi_init_completed(void);
extern int wifi_mesh_parent_monitor_set_progress(void *);
extern int ieee80211_ioctl(void *);

struct parent_monitor_request {
    uint8_t command;
    uint8_t reserved_1[3];
    int (*handler)(void *);
    uint16_t field_8;
    uint8_t field_10;
    uint8_t reserved_11;
    const void *config;
    uint8_t reserved_16[8];
};

int esp_mesh_set_parent_monitor_config(const void *config)
{
    if (!wifi_init_completed())
        return 0x3001;

    if (config == NULL)
        return 0x102;

    void *(*zalloc)(size_t) =
        (void *(*)(size_t))g_osi_funcs_p[372 / sizeof(void *)];
    struct parent_monitor_request *request = zalloc(24);

    if (request == NULL)
        return 0x101;

    request->command = 67;
    request->field_8 = 0;
    request->field_10 = 0;
    request->config = config;
    request->handler = wifi_mesh_parent_monitor_set_progress;

    return ieee80211_ioctl(request);
}
