/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_mesh_ext_cfg[208];
extern int __ctzsi2(uint32_t);

uint32_t mesh_ps_control_set_sleep(void *arg)
{
    unsigned char *p = arg;
    uint32_t pending = (uint32_t)p[0] | ((uint32_t)p[1] << 8);
    const int limit = g_mesh_ext_cfg[189];

    while (pending != 0) {
        const int bit = __ctzsi2(pending);

        if (bit < limit)
            p[37 + 4 * bit] &= 0xfd;

        if (bit == 11)
            p[33] = 0;
        else if (bit == 12)
            p[27] = 0;

        pending &= ~(UINT32_C(1) << bit);
    }

    return 0;
}
