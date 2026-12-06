/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *mesh_malloc(uint32_t size, const char *caller, uint32_t line);
extern uint32_t mesh_free(void *ptr, const char *caller, uint32_t line);
extern uint32_t esp_mesh_push_to_nwk_queue(void *item, uint32_t wait);

uint32_t mesh_root_connect_timeout(void)
{
    static const char caller[] = "mesh_root_connect_timeout";

    struct timeout_payload {
        uint8_t kind;
        uint8_t reserved[3];
        uint32_t value;
    };

    struct {
        uint32_t event;
        struct timeout_payload *payload;
        uint8_t kind;
        uint8_t reserved[179];
    } item;

    struct timeout_payload *payload = mesh_malloc(8, caller, 1786);
    if (payload == 0)
        return 0;

    payload->kind = 5;
    payload->value = 0;

    item.event = 21;
    item.payload = payload;
    item.kind = 5;

    if (esp_mesh_push_to_nwk_queue(&item, 0) == 0)
        return 0;

    return mesh_free(payload, caller, 1786);
}
