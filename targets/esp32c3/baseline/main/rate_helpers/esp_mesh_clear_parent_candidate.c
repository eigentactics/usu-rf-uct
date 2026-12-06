/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **g_osi_funcs_p;
extern int wifi_mesh_parent_candidate_clear_progress(void *);
extern int ieee80211_ioctl(void *);

int esp_mesh_clear_parent_candidate(void)
{
    struct {
        uint8_t command;
        uint8_t reserved[3];
        int (*callback)(void *);
        uint8_t payload[16];
    } *request;

    void *(*zalloc)(size_t) =
        (void *(*)(size_t))g_osi_funcs_p[372 / sizeof(void *)];

    request = zalloc(24);
    if (request != NULL) {
        request->callback = wifi_mesh_parent_candidate_clear_progress;
        request->command = 71;
        (void)ieee80211_ioctl(request);
    }

    return 0;
}
