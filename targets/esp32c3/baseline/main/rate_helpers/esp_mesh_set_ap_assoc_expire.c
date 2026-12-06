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
extern int wifi_mesh_assoc_expire_set_progress(void *);
extern int ieee80211_ioctl(void *);

int esp_mesh_set_ap_assoc_expire(int expire)
{
    if (!wifi_init_completed())
        return 0x3001;

    if (g_ic[0x1e9] <= 1)
        return 0x3002;

    if (expire <= 9)
        return 0x102;

    void *(*zalloc)(size_t) = (void *(*)(size_t))g_osi_funcs_p[372 / 4];
    uint8_t *cmd = zalloc(24);
    if (cmd == NULL)
        return 0;

    int (*progress)(void *) = wifi_mesh_assoc_expire_set_progress;
    cmd[0] = 61;
    memcpy(cmd + 4, &progress, sizeof progress);
    memset(cmd + 8, 0, 3);
    memcpy(cmd + 12, &expire, sizeof expire);

    (void)ieee80211_ioctl(cmd);
    return 0;
}
