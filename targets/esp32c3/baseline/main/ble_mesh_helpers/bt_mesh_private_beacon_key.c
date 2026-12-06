/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int bt_mesh_ext_id128(const uint8_t key[16], const char *label,
                            uint8_t out[16]);

int bt_mesh_private_beacon_key(const uint8_t net_key[16], uint8_t out[16])
{
    return bt_mesh_ext_id128(net_key, "nkpk", out);
}
