/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **g_osi_funcs_p;
extern int wifi_init_completed(void);
extern int wifi_mesh_root_conflicts_set_progress(void *);
extern int ieee80211_ioctl(void *);

struct mesh_root_conflicts_request {
    uint8_t command;
    uint8_t reserved[3];
    int (*handler)(void *);
    uint8_t allowed;
};

int esp_mesh_allow_root_conflicts(uint8_t allowed)
{
    if (wifi_init_completed() == 0)
        return 0x3001;

    void *(*zalloc)(size_t) =
        (void *(*)(size_t))g_osi_funcs_p[372 / sizeof(void *)];
    struct mesh_root_conflicts_request *request = zalloc(24);

    if (request != NULL) {
        request->handler = wifi_mesh_root_conflicts_set_progress;
        request->command = 66;
        request->allowed = allowed != 0;
        (void)ieee80211_ioctl(request);
    }

    return 0;
}
