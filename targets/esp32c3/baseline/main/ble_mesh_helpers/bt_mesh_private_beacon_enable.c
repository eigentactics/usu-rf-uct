/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef void (*beacon_callback_t)(void *, uint32_t);
typedef beacon_callback_t beacon_slot_t __attribute__((__may_alias__));

_Static_assert(sizeof(beacon_slot_t) == 4, "Expected RV32 function pointers");

extern uint32_t bt_mesh_ext_rx_netkey_size(void);
extern void *bt_mesh_ext_rx_netkey_get(uint32_t index);
extern uint32_t bt_mesh_ext_sub_get_net_idx(void *subnet);
extern const void *bt_mesh_ext_funcs_get(void);
extern uint32_t bt_mesh_ext_net_flags(void *subnet);
extern uint32_t bt_mesh_ext_net_get_iv_index(void);
extern void bt_mesh_private_beacon_update_random(void *subnet);
extern int bt_mesh_timer_submit(void *timer, uint32_t delay);
extern void *mpb_timer;

static inline beacon_callback_t beacon_callback_at(const void *table,
                                                    uint32_t offset)
{
    return *(const beacon_slot_t *)((const unsigned char *)table + offset);
}

int bt_mesh_private_beacon_enable(void)
{
    const uint32_t count = bt_mesh_ext_rx_netkey_size();

    for (uint32_t i = 0; i != count; ++i) {
        void *subnet = bt_mesh_ext_rx_netkey_get(i);
        if (subnet == 0 || bt_mesh_ext_sub_get_net_idx(subnet) == UINT32_C(0xffff))
            continue;

        beacon_callback_at(bt_mesh_ext_funcs_get(), 616)(subnet, 0);
        beacon_callback_at(bt_mesh_ext_funcs_get(), 624)(subnet, 0);

        beacon_callback_t set_flags =
            beacon_callback_at(bt_mesh_ext_funcs_get(), 636);
        uint32_t flags = bt_mesh_ext_net_flags(subnet);
        set_flags(subnet, flags);

        beacon_callback_t set_iv_bit =
            beacon_callback_at(bt_mesh_ext_funcs_get(), 644);
        uint32_t iv_index = bt_mesh_ext_net_get_iv_index();
        set_iv_bit(subnet, iv_index & UINT32_C(1));

        bt_mesh_private_beacon_update_random(subnet);
    }

    return bt_mesh_timer_submit(mpb_timer, 0);
}
