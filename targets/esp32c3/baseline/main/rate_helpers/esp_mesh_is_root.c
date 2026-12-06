/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_mesh_started;
extern uint32_t g_mesh_self_organized;
extern uint32_t g_mesh_is_root;

uint32_t esp_mesh_is_root(void)
{
    /* On this little-endian target, the first byte is the low byte. */
    if (g_is_mesh_started == 0 &&
        *(const unsigned char *)&g_mesh_self_organized != 0) {
        return 0;
    }

    return *(const unsigned char *)&g_mesh_is_root;
}
