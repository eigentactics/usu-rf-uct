/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t *df_srv;

int8_t bt_mesh_default_rssi_threshold_get(void)
{
    if (df_srv == 0) {
        return -80;
    }
    return *(const int8_t *)(df_srv + 6);
}
