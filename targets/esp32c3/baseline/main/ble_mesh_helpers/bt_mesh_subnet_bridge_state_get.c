/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const uint8_t *brc_srv;

uint8_t bt_mesh_subnet_bridge_state_get(void)
{
    const uint8_t *srv = brc_srv;
    return srv ? srv[4] : 0;
}
