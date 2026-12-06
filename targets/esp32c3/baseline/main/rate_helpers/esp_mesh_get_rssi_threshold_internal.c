/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_ic[];
extern void **g_osi_funcs_p;
extern int wifi_init_completed(void);
extern int wifi_mesh_rssi_threshold_get_progress(void *);
extern int ieee80211_ioctl(void *);

int esp_mesh_get_rssi_threshold_internal(void *arg)
{
    struct {
        uint8_t opcode;
        uint8_t reserved0[3];
        int (*handler)(void *);
        uint16_t flags;
        uint8_t option;
        uint8_t reserved1;
        void *arg;
        uint8_t reserved2[8];
    } *request;
    void *(*zalloc)(size_t);

    if (!wifi_init_completed())
        return 0x3001;
    if (g_ic[0x1e9] <= 1)
        return 0x3002;
    if (arg == NULL)
        return 0x102;

    zalloc = (void *(*)(size_t))g_osi_funcs_p[372 / sizeof(void *)];
    request = zalloc(24);
    if (request != NULL) {
        request->opcode = 73;
        request->handler = wifi_mesh_rssi_threshold_get_progress;
        request->flags = 0;
        request->option = 0;
        request->arg = arg;
        (void)ieee80211_ioctl(request);
    }

    return 0;
}
