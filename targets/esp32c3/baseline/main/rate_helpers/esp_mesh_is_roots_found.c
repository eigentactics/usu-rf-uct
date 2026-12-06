/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **g_osi_funcs_p;
extern int wifi_mesh_is_roots_found_progress(void *);
extern int ieee80211_ioctl(void *);

struct mesh_roots_found_request {
    uint8_t opcode;
    uint8_t reserved_1[3];
    int (*progress)(void *);
    uint16_t field_8;
    uint8_t field_10;
    uint8_t reserved_11;
    uint8_t *result;
    uint8_t reserved_16[8];
};

uint8_t esp_mesh_is_roots_found(void)
{
    uint8_t result = 0;
    void *(*zalloc)(size_t) = (void *(*)(size_t))g_osi_funcs_p[372 / 4];
    struct mesh_roots_found_request *request = zalloc(24);

    if (request != NULL) {
        request->opcode = 74;
        request->progress = wifi_mesh_is_roots_found_progress;
        request->field_8 = 0;
        request->field_10 = 0;
        request->result = &result;
        (void)ieee80211_ioctl(request);
    }

    return result;
}
