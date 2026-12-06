/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct bt_mesh_subnet;

struct prb_srv_layout {
    unsigned char reserved_0[5];
    uint8_t random_interval;
    unsigned char reserved_6[2];
    uintptr_t timer;
};

_Static_assert(offsetof(struct prb_srv_layout, random_interval) == 5,
               "unexpected random interval offset");
_Static_assert(offsetof(struct prb_srv_layout, timer) == 8,
               "unexpected timer offset");
_Static_assert(sizeof(uintptr_t) == 4, "requires a 32-bit target");

extern struct prb_srv_layout *prb_srv;

extern uint32_t bt_mesh_ext_rx_netkey_size(void);
extern struct bt_mesh_subnet *bt_mesh_ext_rx_netkey_get(uint32_t index);
extern uint16_t bt_mesh_ext_sub_get_net_idx(struct bt_mesh_subnet *subnet);
extern void bt_mesh_private_beacon_update_random(struct bt_mesh_subnet *subnet);
extern int bt_mesh_timer_submit(uintptr_t timer, uint32_t delay);

int update_private_beacon_random(void)
{
    const uint32_t count = bt_mesh_ext_rx_netkey_size();

    for (uint32_t i = 0; i != count; ++i) {
        struct bt_mesh_subnet *subnet = bt_mesh_ext_rx_netkey_get(i);

        if (subnet != NULL && bt_mesh_ext_sub_get_net_idx(subnet) != UINT16_MAX) {
            bt_mesh_private_beacon_update_random(subnet);
        }
    }

    const struct prb_srv_layout *srv = prb_srv;
    const uint32_t delay = (uint32_t)srv->random_interval * UINT32_C(10000);
    return bt_mesh_timer_submit(srv->timer, delay);
}
