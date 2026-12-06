/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct mesh_monitor_queue_item {
    uint32_t event;
    void *payload;
    uint8_t reason;
    uint8_t opaque[179];
};

_Static_assert(offsetof(struct mesh_monitor_queue_item, payload) == 4,
               "Expected RV32 ILP32 pointer layout");
_Static_assert(offsetof(struct mesh_monitor_queue_item, reason) == 8,
               "Unexpected queue item layout");

extern void *mesh_malloc(size_t size, const char *function, unsigned line);
extern uint32_t esp_mesh_push_to_nwk_queue(void *item, uint32_t flags);

/* The original returns with a0 unchanged after calling mesh_free. */
extern uint32_t mesh_free(void *ptr, const char *function, unsigned line);

uint32_t mesh_ie_monitor_timeout(void)
{
    uint8_t *payload = mesh_malloc(8, __func__, 1748);
    if (payload == NULL)
        return 0;

    payload[0] = 3;
    *(uint32_t *)(payload + 4) = 0;

    struct mesh_monitor_queue_item item;
    item.event = 21;
    item.payload = payload;
    item.reason = 3;

    if (esp_mesh_push_to_nwk_queue(&item, 0) == 0)
        return 0;

    return mesh_free(payload, __func__, 1748);
}
