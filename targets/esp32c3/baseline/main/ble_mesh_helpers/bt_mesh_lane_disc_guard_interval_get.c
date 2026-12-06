/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t *df_srv;

uint8_t bt_mesh_lane_disc_guard_interval_get(void)
{
    if (df_srv == 0) {
        return 1;
    }
    return (df_srv[20] >> 1) & 1U;
}
