/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *mesh_malloc(size_t, const char *, unsigned);
extern uint32_t esp_mesh_push_to_nwk_queue(void *, uint32_t);

/* Read the RV32 a0 value left by mesh_free, regardless of its C prototype. */
extern uint32_t mesh_free_a0(void *, const char *, unsigned)
    __asm__("mesh_free");

uint32_t mesh_route_announce_timeout(void)
{
    static const char caller[] = "mesh_route_announce_timeout";
    unsigned char *payload = mesh_malloc(8, caller, 1687);

    if (payload == NULL)
        return 0;

    payload[0] = 2;
    *(uint32_t *)(payload + 4) = 0;

    struct {
        uint32_t event;
        void *payload;
        uint8_t subtype;
        uint8_t untouched[179];
    } message;

    message.event = 21;
    message.payload = payload;
    message.subtype = 2;

    if (esp_mesh_push_to_nwk_queue(&message, 0) == 0)
        return 0;

    return mesh_free_a0(payload, caller, 1687);
}
