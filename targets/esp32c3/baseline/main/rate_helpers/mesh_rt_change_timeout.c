/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *mesh_malloc(size_t size, const char *caller, unsigned line);
extern uint32_t esp_mesh_push_to_nwk_queue(void *item, uint32_t wait);
/* Capture the value left in RV32 a0 by mesh_free. */
extern uint32_t mesh_free(void *ptr, const char *caller, unsigned line);

uint32_t mesh_rt_change_timeout(void)
{
    static const char caller[] = "mesh_rt_change_timeout";
    struct {
        uint32_t event;
        void *payload;
        uint8_t subtype;
        uint8_t untouched[175];
    } item;

    void *payload = mesh_malloc(8, caller, 92);
    if (payload == NULL)
        return 0;

    ((uint8_t *)payload)[0] = 7;
    *(uint32_t *)((uint8_t *)payload + 4) = 0;

    item.event = 21;
    item.payload = payload;
    item.subtype = 7;

    uint32_t result = esp_mesh_push_to_nwk_queue(&item, 0);
    if (result == 0)
        return result;

    return mesh_free(payload, caller, 92);
}
