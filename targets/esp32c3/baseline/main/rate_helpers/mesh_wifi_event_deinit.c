/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef void (*mesh_event_handler_t)(void *, const char *, int32_t, void *);

extern const char *WIFI_EVENT;
extern const char *WIFI_MESH_EVENT;

extern void mesh_wifi_event_cb(void *, const char *, int32_t, void *);
extern int32_t esp_event_handler_unregister(const char *, int32_t,
                                            mesh_event_handler_t);

uint32_t mesh_wifi_event_deinit(void)
{
    (void)esp_event_handler_unregister(WIFI_EVENT, -1, mesh_wifi_event_cb);
    (void)esp_event_handler_unregister(WIFI_MESH_EVENT, -1, mesh_wifi_event_cb);
    return 0;
}
