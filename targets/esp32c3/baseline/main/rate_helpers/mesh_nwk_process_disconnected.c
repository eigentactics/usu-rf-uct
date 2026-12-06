/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_is_wifi_connected;
extern uint8_t g_is_wifi_connecting;
extern uint8_t g_is_wifi_disconnecting;
extern uint32_t g_mesh_self_organized;
extern uint8_t g_mesh_last_parent[116];
extern uint8_t g_mesh_last_parent_ie[58];
extern void *g_mesh_last_parent_chain;

extern void esp_mesh_clear_parent_candidate(void);
extern void candidate_monitor_timer_stop(void);
extern void esp_mesh_send_event_internal(uint32_t, void *, size_t);

/* Keep the two external memset calls rather than expanding them inline. */
extern void *mesh_memset(void *, int, size_t) __asm__("memset");

typedef uint32_t mesh_event_word_t __attribute__((__may_alias__));

uint32_t mesh_nwk_process_disconnected(void *arg0, void *arg1,
                                       void *arg2, void *arg3)
{
    (void)arg1;
    (void)arg2;
    (void)arg3;

    g_is_wifi_connected = 0;
    g_is_wifi_connecting = 0;
    g_is_wifi_disconnecting = 0;

    if (*(const unsigned char *)&g_mesh_self_organized != 0)
        esp_mesh_clear_parent_candidate();

    mesh_memset(g_mesh_last_parent, 0, sizeof g_mesh_last_parent);
    mesh_memset(g_mesh_last_parent_ie, 0, sizeof g_mesh_last_parent_ie);
    g_mesh_last_parent_chain = NULL;
    candidate_monitor_timer_stop();

    if (arg0 != NULL) {
        uint32_t event_id = *(const mesh_event_word_t *)arg0;
        esp_mesh_send_event_internal(event_id, (unsigned char *)arg0 + 4, 41);
    }

    return 0;
}
