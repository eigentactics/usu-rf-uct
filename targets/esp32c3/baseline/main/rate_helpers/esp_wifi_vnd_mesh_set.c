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
extern int wifi_mesh_ie_set_progress(void *);
extern int ieee80211_ioctl(void *);

int esp_wifi_vnd_mesh_set(const void *data, uint16_t len)
{
    if (!wifi_init_completed())
        return 0x3001;
    if (g_ic[489] <= 1)
        return 0x3002;
    if (data == NULL)
        return 0x102;

    uint32_t mesh_state;
    memcpy(&mesh_state, g_ic + 116, sizeof mesh_state);
    if (mesh_state == 0)
        return -1;

    void *(*zalloc)(size_t);
    memcpy(&zalloc, (const unsigned char *)g_osi_funcs_p + 372,
           sizeof zalloc);
    uint8_t *cmd = zalloc(24);
    if (cmd == NULL)
        return 0x101;

    const uint16_t zero = 0;
    const uint32_t cmd_len = len;
    int (*handler)(void *) = wifi_mesh_ie_set_progress;

    cmd[0] = 53;
    memcpy(cmd + 8, &zero, sizeof zero);
    cmd[10] = 0;
    memcpy(cmd + 12, &data, sizeof data);
    memcpy(cmd + 20, &cmd_len, sizeof cmd_len);
    memcpy(cmd + 4, &handler, sizeof handler);

    return ieee80211_ioctl(cmd);
}
