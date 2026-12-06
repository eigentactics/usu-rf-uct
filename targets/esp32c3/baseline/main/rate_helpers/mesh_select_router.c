/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint16_t s_mesh_last_layer;
extern void mesh_update_current_parent(void *);

uint32_t mesh_select_router(void *arg)
{
    const unsigned char *input = arg;
    unsigned char *node;
    unsigned char *selected = 0;

    memcpy(&node, input, sizeof node);
    if (node == 0 || input[4] == 0)
        return 0;

    do {
        uint32_t field;

        memcpy(&field, node + 92, sizeof field);
        if (field == 0)
            selected = node;

        memcpy(&node, node + 112, sizeof node);
    } while (node != 0);

    if (selected != 0) {
        s_mesh_last_layer = 1;
        mesh_update_current_parent(selected);
    }

    return (uint32_t)(uintptr_t)selected;
}
