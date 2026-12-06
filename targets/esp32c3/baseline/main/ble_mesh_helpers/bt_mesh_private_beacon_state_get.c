/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *prb_srv;

uint8_t bt_mesh_private_beacon_state_get(void)
{
    const unsigned char *srv = prb_srv;

    return srv ? srv[4] : 0;
}
