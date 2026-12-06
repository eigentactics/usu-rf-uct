/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

const char *bt_mesh_rpr_state_2_str(uint32_t state)
{
    switch (state) {
    case 0:
        return "Idle";
    case 1:
        return "Opening";
    case 2:
        return "Active";
    case 3:
        return "Outbound Packet Transfer";
    case 4:
        return "Closing";
    default:
        return "Unknown state";
    }
}
