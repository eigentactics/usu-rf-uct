/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>
#include <string.h>

typedef const unsigned char *(*bridge_entry_get_fn)(void *, uint8_t);

/* ABI declarations for the ESP32-C3 archive symbols. */
extern void *brc_srv;
extern const unsigned char *bt_mesh_ext_config_get(void);
extern const unsigned char *bt_mesh_ext_funcs_get(void);
extern uint32_t bt_mesh_get_directed_forwarding_state(uint16_t net_idx);
extern uint32_t bt_mesh_ext_sub_get_net_idx(const void *subnet);

static uint16_t bridge_load_u16(const unsigned char *p)
{
    uint16_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

bool bt_mesh_subnet_bridge_match(const void *subnet, uint16_t addr)
{
    uint32_t i = 0;
    uint16_t count = bridge_load_u16(bt_mesh_ext_config_get() + 20);

    while (i < count) {
        const unsigned char *funcs = bt_mesh_ext_funcs_get();
        bridge_entry_get_fn get_entry;
        memcpy(&get_entry, funcs + 668, sizeof get_entry);

        const unsigned char *entry = get_entry(brc_srv, (uint8_t)i);

        if (entry[0] != 0 &&
            (bridge_load_u16(entry + 4) == addr ||
             bridge_load_u16(entry + 6) == addr)) {
            uint16_t middle = entry[2];
            uint16_t net_idx2 = (uint16_t)(((entry[3] << 8) | middle) >> 4);
            uint16_t net_idx1 = (uint16_t)(entry[1] | ((middle & 0x0f) << 8));

            if (bt_mesh_get_directed_forwarding_state(net_idx1) != 0 ||
                bt_mesh_get_directed_forwarding_state(net_idx2) != 0) {
                if (entry[0] != 1)
                    return true;

                if (bt_mesh_ext_sub_get_net_idx(subnet) != net_idx2 &&
                    bridge_load_u16(entry + 4) != addr)
                    return true;
            }
        }

        count = bridge_load_u16(bt_mesh_ext_config_get() + 20);
        ++i;
    }

    return false;
}
