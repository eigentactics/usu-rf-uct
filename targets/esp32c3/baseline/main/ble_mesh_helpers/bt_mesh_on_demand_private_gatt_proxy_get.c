/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const unsigned char *odp_srv;

uint8_t bt_mesh_on_demand_private_gatt_proxy_get(void)
{
    const unsigned char *srv = odp_srv;
    return srv ? srv[4] : 0;
}
