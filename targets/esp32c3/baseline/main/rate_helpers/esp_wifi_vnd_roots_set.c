/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t g_ic[];
extern void **g_osi_funcs_p;
extern int wifi_init_completed(void);
extern int wifi_mesh_roots_ie_set_progress(void *);
extern int ieee80211_ioctl(void *);

int esp_wifi_vnd_roots_set(const void *roots)
{
    if (!wifi_init_completed())
        return 0x3001;

    if (g_ic[0x1e9] <= 1)
        return 0x3002;

    if (roots == NULL)
        return 0x102;

    void *(*zalloc)(size_t) = (void *(*)(size_t))g_osi_funcs_p[372 / 4];
    uint8_t *cmd = zalloc(24);
    if (cmd == NULL)
        return 0x101;

    cmd[0] = 64;
    cmd[8] = 0;
    cmd[9] = 0;
    cmd[10] = 0;
    memcpy(cmd + 12, &roots, sizeof roots);

    int (*handler)(void *) = wifi_mesh_roots_ie_set_progress;
    memcpy(cmd + 4, &handler, sizeof handler);

    return ieee80211_ioctl(cmd);
}
