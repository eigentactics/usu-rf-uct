/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void **g_osi_funcs_p;
extern int wifi_init_completed(void);
extern int wifi_mesh_switch_channel_progress(void *);
extern int ieee80211_ioctl(void *);

int esp_mesh_switch_channel_internal(uint8_t first, uint8_t second)
{
    if (wifi_init_completed() == 0)
        return 0x3001;

    void *(*zalloc)(size_t);
    memcpy(&zalloc, (const uint8_t *)g_osi_funcs_p + 372, sizeof zalloc);

    uint8_t *request = zalloc(24);
    if (request == NULL)
        return 0x101;

    int (*progress)(void *) = wifi_mesh_switch_channel_progress;
    memcpy(request + 4, &progress, sizeof progress);
    request[0] = 75;
    request[8] = first;
    request[9] = second;

    return ieee80211_ioctl(request);
}
