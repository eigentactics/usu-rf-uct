/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t g_mesh_ie[58];
extern uint32_t g_mesh_is_root;
extern uint32_t g_mesh_topology;

extern int32_t esp_mesh_get_total_children_num(void);
extern void esp_mesh_send_event_internal(uint32_t event_id, void *data,
                                         uint32_t size);
extern uint32_t esp_mesh_is_roots_found(void);
extern void mesh_rt_change_timer_start(void);
extern void esp_wifi_vnd_mesh_set(uint8_t *ie, uint32_t flags);

static uint16_t read_le16(const uint8_t *p)
{
    return (uint16_t)((uint32_t)p[0] | ((uint32_t)p[1] << 8));
}

static void write_le16(uint8_t *p, uint16_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
}

static uint8_t mesh_is_root_low_byte(void)
{
    return *(const unsigned char *)&g_mesh_is_root;
}

uint32_t esp_mesh_ie_update_capacity(uint32_t ie_addr, uint32_t topology_addr)
{
    struct {
        uint32_t event_id;
        uint16_t payload[2];
        uint8_t reserved[48];
    } event;

    const uint8_t *ie = (const uint8_t *)(uintptr_t)ie_addr;
    void *(*volatile clear_event)(void *, int, size_t) = memset;
    clear_event(&event, 0, sizeof event);

    int32_t children = esp_mesh_get_total_children_num();
    uint32_t capacity = (uint32_t)children + 1u;
    int32_t previous_children = (int32_t)read_le16(ie + 22) - 1;
    uint32_t result = 0;

    if (children != previous_children) {
        if (children > previous_children) {
            event.event_id = 5;
            event.payload[1] =
                (uint16_t)((uint32_t)children - (uint32_t)previous_children);
        } else {
            event.event_id = 6;
            event.payload[1] =
                (uint16_t)((uint32_t)previous_children - (uint32_t)children);
        }
        event.payload[0] = (uint16_t)capacity;
        esp_mesh_send_event_internal(event.event_id, event.payload, 4);

        if (mesh_is_root_low_byte() || esp_mesh_is_roots_found())
            mesh_rt_change_timer_start();

        result = 0x4032u;
    }

    uint16_t selector = g_mesh_topology == 0
        ? ie[15]
        : read_le16((const uint8_t *)(uintptr_t)topology_addr + 2);

    if (mesh_is_root_low_byte()) {
        if (read_le16(ie + 20) == capacity &&
            read_le16(ie + 22) == capacity)
            return result;

        write_le16(g_mesh_ie + 20, (uint16_t)capacity);
        write_le16(g_mesh_ie + 22, (uint16_t)capacity);
        write_le16(g_mesh_ie + 24, 0);
    } else if (selector == 2) {
        if (read_le16(ie + 24) == capacity &&
            read_le16(ie + 22) == capacity)
            return result;

        write_le16(g_mesh_ie + 24, (uint16_t)capacity);
        write_le16(g_mesh_ie + 22, (uint16_t)capacity);
    } else {
        if (read_le16(ie + 22) == capacity)
            return result;

        write_le16(g_mesh_ie + 22, (uint16_t)capacity);
    }

    esp_wifi_vnd_mesh_set(g_mesh_ie, 0);
    return result;
}
