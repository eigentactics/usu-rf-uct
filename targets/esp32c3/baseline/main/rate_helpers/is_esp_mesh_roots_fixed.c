/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t is_esp_mesh_roots_fixed(void *arg)
{
    const unsigned char *bytes = arg;

    if (bytes[1] <= 3)
        return 0;

    const uint32_t value = (uint32_t)bytes[2]
                         | ((uint32_t)bytes[3] << 8)
                         | ((uint32_t)bytes[4] << 16)
                         | ((uint32_t)bytes[5] << 24);

    return value == UINT32_C(0x0A34FE18);
}
