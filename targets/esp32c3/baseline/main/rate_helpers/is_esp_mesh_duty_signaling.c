/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t is_esp_mesh_duty_signaling(void *input)
{
    const unsigned char *p = input;

    if (p[1] <= 3)
        return 0;

    const uint32_t tag = (uint32_t)p[2]
                       | ((uint32_t)p[3] << 8)
                       | ((uint32_t)p[4] << 16)
                       | ((uint32_t)p[5] << 24);

    return tag == UINT32_C(0x0f34fe18);
}
