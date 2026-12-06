/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *mesh_malloc(size_t size, const char *func, unsigned line);
extern uint32_t esp_mesh_push_to_nwk_queue(void *message, uint32_t flags);

/* Capture the value left in a0 by mesh_free on RV32. */
extern uint32_t mesh_free(void *ptr, const char *func, unsigned line);

uint32_t mesh_bcn_change_timeout(void)
{
    static const char func[] = "mesh_bcn_change_timeout";
    struct {
        uint32_t event;
        void *payload;
        uint8_t kind;
    } message;

    unsigned char *payload = mesh_malloc(8, func, 1760);
    if (payload == NULL)
        return 0;

    payload[0] = 4;
    *(uint32_t *)(payload + 4) = 0;

    message.event = 21;
    message.payload = payload;
    message.kind = 4;

    if (esp_mesh_push_to_nwk_queue(&message, 0) == 0)
        return 0;

    return mesh_free(payload, func, 1760);
}
