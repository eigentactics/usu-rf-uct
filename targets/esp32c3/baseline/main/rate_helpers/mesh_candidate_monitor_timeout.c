/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *mesh_malloc(size_t size, const char *func, unsigned line);
extern uint32_t esp_mesh_push_to_nwk_queue(void *message, uint32_t wait);

/* Capture the value left in a0, which the original returns unchanged. */
extern uint32_t mesh_free(void *ptr, const char *func, unsigned line);

uint32_t mesh_candidate_monitor_timeout(void)
{
    static const char func[] = "mesh_candidate_monitor_timeout";
    struct {
        uint32_t type;
        void *payload;
        uint8_t subtype;
        uint8_t untouched[179];
    } message;

    void *payload = mesh_malloc(8, func, 1832);
    if (payload == NULL)
        return 0;

    ((uint8_t *)payload)[0] = 6;
    ((uint32_t *)payload)[1] = 0;

    message.type = 21;
    message.payload = payload;
    message.subtype = 6;

    if (esp_mesh_push_to_nwk_queue(&message, 0) == 0)
        return 0;

    return mesh_free(payload, func, 1832);
}
