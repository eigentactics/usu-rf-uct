/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint8_t g_mesh_self_sta_addr[6];

extern void *copy_bytes(void *, const void *, size_t) __asm__("memcpy");
extern uint32_t esp_mesh_send_mgmt(uint32_t, uint32_t, void *,
                                   uint32_t, uint32_t);

uint32_t esp_mesh_send_root_switch(uint32_t destination, uint32_t mode,
                                   uint32_t value)
{
    _Alignas(16) uint8_t frame[16];

    copy_bytes(frame + 10, g_mesh_self_sta_addr, 6);

    uint32_t payload_addr = (uint32_t)(uintptr_t)(frame + 8);
    frame[0] = 1;
    frame[1] = 8;
    frame[2] = 0;
    frame[3] = (uint8_t)payload_addr;
    frame[4] = (uint8_t)(payload_addr >> 8);
    frame[5] = (uint8_t)(payload_addr >> 16);
    frame[6] = (uint8_t)(payload_addr >> 24);
    /* Byte 7 is left untouched by the original. */
    frame[8] = (uint8_t)mode;
    frame[9] = (uint8_t)value;

    if (mode == 0)
        return esp_mesh_send_mgmt(destination, 8, frame, UINT32_MAX, 0);
    if (mode == 1)
        return esp_mesh_send_mgmt(destination, 2, frame, UINT32_MAX, 0);
    return UINT32_MAX;
}
