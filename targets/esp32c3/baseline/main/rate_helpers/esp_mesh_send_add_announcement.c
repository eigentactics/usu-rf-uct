/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_mesh_topology;
extern uint8_t g_mesh_self_sta_addr[6];

extern uint32_t esp_mesh_get_total_children_num(void);
extern uint32_t esp_mesh_send_mgmt(const void *, uint32_t, void *,
                                  int32_t, uint32_t);

/* Use aliases so the compiler retains these external calls. */
extern void *mesh_memset(void *, int, size_t) __asm__("memset");
extern void *mesh_memcpy(void *, const void *, size_t) __asm__("memcpy");

uint32_t esp_mesh_send_add_announcement(void)
{
    _Alignas(16) uint8_t frame[192];
    uint8_t *const option = frame + 4;
    uint8_t *const payload = frame + 32;
    uint16_t count;
    uint8_t length;

    mesh_memset(frame + 12, 0, 177);
    option[0] = 3;

    if (g_mesh_topology == 0) {
        count = (uint16_t)(esp_mesh_get_total_children_num() + 1u);
        payload[151] = (uint8_t)count;
        payload[152] = (uint8_t)(count >> 8);
        mesh_memcpy(payload + 1, g_mesh_self_sta_addr, 6);
        length = 154;
    } else {
        count = (uint16_t)(esp_mesh_get_total_children_num() + 1u);
        payload[8] = (uint8_t)count;
        payload[9] = (uint8_t)(count >> 8);
        mesh_memcpy(payload + 2, g_mesh_self_sta_addr, 6);
        length = 12;
    }

    const uint32_t address = (uint32_t)(uintptr_t)payload;
    option[1] = length;
    option[2] = 0;
    option[3] = (uint8_t)address;
    option[4] = (uint8_t)(address >> 8);
    option[5] = (uint8_t)(address >> 16);
    option[6] = (uint8_t)(address >> 24);

    return esp_mesh_send_mgmt(NULL, 8, option, -1, 0);
}
