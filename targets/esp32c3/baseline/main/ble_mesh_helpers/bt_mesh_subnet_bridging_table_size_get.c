/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const unsigned char *brc_srv;

uint16_t bt_mesh_subnet_bridging_table_size_get(void)
{
    const unsigned char *srv = brc_srv;

    if (srv == 0) {
        return 0;
    }

    return (uint16_t)((uint16_t)srv[6] | ((uint16_t)srv[7] << 8));
}
