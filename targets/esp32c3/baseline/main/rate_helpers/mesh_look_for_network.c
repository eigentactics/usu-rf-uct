/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t g_is_standalone_sta;
extern int32_t esp_wifi_set_mode(int mode);
extern void esp_mesh_push_to_nwk_queue(void *message, uint32_t flags);

struct mesh_network_message {
    uint32_t type;
    uint8_t payload[180];
};

_Static_assert(offsetof(struct mesh_network_message, payload) == 4,
               "unexpected payload offset");
_Static_assert(sizeof(struct mesh_network_message) == 184,
               "unexpected message size");

uint32_t mesh_look_for_network(void)
{
    struct mesh_network_message message;

    memset(message.payload, 0, sizeof message.payload);
    message.type = 43;

    if (g_is_standalone_sta == 0)
        (void)esp_wifi_set_mode(1);

    esp_mesh_push_to_nwk_queue(&message, 0);
    return 0;
}
