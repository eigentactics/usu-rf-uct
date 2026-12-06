/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_mesh_topology;
extern uint32_t g_mesh_init_ps_type;

int is_esp_mesh_assoc(const uint8_t *ie)
{
    const uint32_t topology = g_mesh_topology;
    const uint8_t length = ie[1];

    if (length <= 3)
        return 0;

    const uint32_t tag = (uint32_t)ie[2]
                       | ((uint32_t)ie[3] << 8)
                       | ((uint32_t)ie[4] << 16)
                       | ((uint32_t)ie[5] << 24);
    const uint32_t expected_tag = topology == 1
                                ? UINT32_C(0x0d34fe18)
                                : UINT32_C(0x0134fe18);

    if (tag != expected_tag || length <= 6)
        return 0;

    const unsigned ps_type = ie[6] >> 1;
    const unsigned expected_ps_type = 1u + (g_mesh_init_ps_type != 0);

    if (ps_type != expected_ps_type)
        return 0;

    return length == 69;
}
