/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *mesh_malloc(uint32_t size, const char *caller, uint32_t line);
extern uint32_t esp_mesh_push_to_nwk_queue(void *message, uint32_t wait);

/* The original returns the value left in a0 by mesh_free. */
extern uint32_t mesh_free_raw(void *ptr, const char *caller, uint32_t line)
    __asm__("mesh_free");

uint32_t mesh_ps_control_timeout(void)
{
    static const char caller[] = "mesh_ps_control_timeout";
    struct {
        uint32_t type;
        void *payload;
        uint8_t length;
    } message;
    uint8_t *payload = mesh_malloc(8, caller, 0x807);

    if (payload == 0)
        return 0;

    payload[0] = 8;
    *(uint32_t *)(payload + 4) = 0;

    message.type = 21;
    message.payload = payload;
    message.length = 8;

    if (esp_mesh_push_to_nwk_queue(&message, 0) == 0)
        return 0;

    return mesh_free_raw(payload, caller, 0x807);
}
