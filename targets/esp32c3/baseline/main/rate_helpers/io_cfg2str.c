/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t io_cfg2str(uint32_t cfg)
{
    const char *str;

    switch (cfg) {
    case 0:
        str = "MESH_IO_CFG_SELF_ORGANIZED";
        break;
    case 1:
        str = "MESH_IO_CFG_MESH_ID";
        break;
    case 2:
        str = "MESH_IO_GET_SUBNET_NODES_NUM";
        break;
    case 3:
        str = "MESH_IO_GET_SUBNET_NODES_LIST";
        break;
    case 13:
        str = "MESH_IO_CFG_MAX";
        break;
    default:
        str = "Unknown";
        break;
    }

    return (uint32_t)(uintptr_t)str;
}
