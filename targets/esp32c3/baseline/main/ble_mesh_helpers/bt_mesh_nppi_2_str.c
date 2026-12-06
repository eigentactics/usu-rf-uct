/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

const char *bt_mesh_nppi_2_str(uint32_t nppi)
{
    switch (nppi) {
    case 0:
        return "DevKey Refresh";
    case 1:
        return "Node Addr Refresh";
    case 2:
        return "Node Comp Refresh";
    default:
        return "Unknown NPPI";
    }
}
