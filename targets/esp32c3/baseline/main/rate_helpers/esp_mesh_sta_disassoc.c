/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_ic[];
extern void **g_osi_funcs_p;
extern int wifi_init_completed(void);
extern int wifi_mesh_sta_disassoc_progress(void *);
extern int ieee80211_ioctl(void *);

typedef void *(*zalloc_fn)(size_t);

struct mesh_sta_disassoc_request {
    uint8_t opcode;
    uint8_t reserved[3];
    int (*progress)(void *);
    uint8_t payload[16];
};

int esp_mesh_sta_disassoc(void)
{
    if (wifi_init_completed() == 0)
        return 0x3001;

    if (g_ic[0x1e9] <= 1)
        return 0x3002;

    zalloc_fn zalloc = (zalloc_fn)g_osi_funcs_p[372 / sizeof(void *)];
    struct mesh_sta_disassoc_request *request = zalloc(24);
    if (request == NULL)
        return 257;

    request->progress = wifi_mesh_sta_disassoc_progress;
    request->opcode = 59;
    return ieee80211_ioctl(request);
}
