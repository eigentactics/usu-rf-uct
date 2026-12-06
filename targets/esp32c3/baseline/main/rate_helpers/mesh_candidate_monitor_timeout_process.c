/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_is_wifi_connected;
extern uint8_t g_is_wifi_disconnecting;
extern uint32_t g_mesh_self_organized;
extern uint32_t s_monitor_timer_interval;

extern uint32_t candidate_monitor_timer_stop(void);
extern uint32_t candidate_monitor_timer_start(uint32_t, uint32_t);
extern uint32_t mesh_disable_parent_switch_monitor(void);
extern uint32_t esp_wifi_vnd_mesh_get(void *, uint32_t);
extern uint32_t esp_mesh_push_to_nwk_queue(void *, uint32_t);

extern void *mesh_memset(void *, int, size_t) __asm__("memset");

uint32_t mesh_candidate_monitor_timeout_process(void)
{
    uint32_t stop_result = candidate_monitor_timer_stop();

    if (!g_is_wifi_connected || g_is_wifi_disconnecting)
        return stop_result;

    if (*(const unsigned char *)&g_mesh_self_organized == 0)
        return mesh_disable_parent_switch_monitor();

    if (s_monitor_timer_interval > UINT32_C(0x11e1a2ff))
        return candidate_monitor_timer_start(46, 0);

    _Alignas(uint32_t) uint8_t mesh_ie[58];
    mesh_memset(mesh_ie, 0, sizeof mesh_ie);

    if (esp_wifi_vnd_mesh_get(mesh_ie, 0) == 0 && (mesh_ie[30] & 2u))
        return candidate_monitor_timer_start(47, 0);

    struct {
        uint32_t event_id;
        uint8_t payload[180];
    } message;

    mesh_memset(message.payload, 0, sizeof message.payload);
    message.event_id = 23;
    return esp_mesh_push_to_nwk_queue(&message, 0);
}
