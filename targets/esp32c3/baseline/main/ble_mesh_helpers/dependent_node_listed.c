/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>
#include <string.h>

extern uint16_t bt_mesh_ext_net_rx_get_recv_dst(void *rx);
extern uint16_t bt_mesh_ext_net_rx_get_addr(void *rx);
extern uint16_t bt_mesh_ext_primary_addr(void);
extern uint32_t bt_mesh_addr_in_dep_list(void *entry, uint16_t addr,
                                         bool list_selector);

static uint16_t load_u16(const unsigned char *p)
{
    uint16_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

uint32_t dependent_node_listed(void *entry, void *rx)
{
    const unsigned char *bytes = entry;
    const uint16_t dst = bt_mesh_ext_net_rx_get_recv_dst(rx);
    const uint16_t src = bt_mesh_ext_net_rx_get_addr(rx);
    uint16_t primary = bt_mesh_ext_primary_addr();

    if (load_u16(bytes + 24) == primary) {
        uint32_t result = bt_mesh_addr_in_dep_list(entry, src, true);
        if (result != 0)
            return result;
    }

    if ((bytes[16] & 0x02u) != 0) {
        primary = bt_mesh_ext_primary_addr();
        if (load_u16(bytes + 36) == primary) {
            uint32_t result = bt_mesh_addr_in_dep_list(entry, src, false);
            if (result != 0)
                return result;
        }
    }

    return dst == 0xFFFBu;
}
