/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_mesh_init_ps_type;

uint32_t is_esp_mesh_ext_assoc(void *arg)
{
    const unsigned char *p = arg;
    uint32_t len = p[1];

    if (len <= 3u)
        return 0;

    uint32_t tag = (uint32_t)p[2]
                 | ((uint32_t)p[3] << 8)
                 | ((uint32_t)p[4] << 16)
                 | ((uint32_t)p[5] << 24);

    if (tag != 0x0c34fe18u || len <= 6u)
        return 0;

    uint32_t type = (uint32_t)p[6] >> 1;
    uint32_t expected_type = 1u + (g_mesh_init_ps_type != 0u);

    if (type != expected_type)
        return 0;

    return len == 21u;
}
