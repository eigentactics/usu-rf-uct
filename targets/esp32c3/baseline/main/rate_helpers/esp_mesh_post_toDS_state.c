/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint32_t g_mesh_is_root;
extern uint8_t g_mesh_ie[58];
extern uint32_t esp_mesh_push_to_nwk_queue(void *, uint32_t);

struct mesh_nwk_message {
    uint32_t event_id;
    uint8_t payload[180];
};

_Static_assert(offsetof(struct mesh_nwk_message, payload) == 4,
               "Unexpected mesh message layout");

uint32_t esp_mesh_post_toDS_state(uint32_t state)
{
    if (((const unsigned char *)&g_mesh_is_root)[0] == 0)
        return UINT32_C(0x4006);

    if ((uint32_t)g_mesh_ie[57] == state)
        return 0;

    struct mesh_nwk_message message;
    memset(message.payload, 0, sizeof message.payload);
    message.event_id = 35;
    message.payload[0] = (uint8_t)state;
    return esp_mesh_push_to_nwk_queue(&message, 0);
}
