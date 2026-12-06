/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_mesh_is_root;
extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t s_is_parent_set;

extern int32_t esp_wifi_disconnect(void);
extern uint32_t esp_mesh_sta_connect(const char *, uint32_t);
extern uint32_t esp_mesh_push_to_nwk_queue(void *, uint32_t);

/* Keep the external call even on paths that never read the buffer. */
extern void *mesh_memset(void *, int, size_t) __asm__("memset");

uint32_t esp_mesh_sta_disconnect(void)
{
    if (*(const unsigned char *)&g_mesh_is_root != 0 &&
        (g_mesh_ext_cfg[196] & 2u) != 0) {
        return 0;
    }

    _Alignas(8) struct {
        uint32_t event_id;
        uint8_t payload[180];
    } event;

    mesh_memset(&event, 0, sizeof event);
    if (esp_wifi_disconnect() != 0) {
        if (s_is_parent_set != 0) {
            (void)esp_mesh_sta_connect(__func__, 0xc01u);
        } else {
            event.event_id = 6;
            (void)esp_mesh_push_to_nwk_queue(&event, 0);
        }
    }

    return 0;
}
