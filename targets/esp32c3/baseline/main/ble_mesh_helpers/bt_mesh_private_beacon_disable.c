/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* Model the values in a0 as full RV32 register words. */
extern uintptr_t bt_mesh_ext_net_is_ivu_initiator(void);
extern uintptr_t bt_mesh_timer_cancel(uintptr_t timer);
extern uintptr_t mpb_timer;

uintptr_t bt_mesh_private_beacon_disable(void)
{
    uintptr_t result = bt_mesh_ext_net_is_ivu_initiator();

    if (result != 0)
        return result;

    return bt_mesh_timer_cancel(mpb_timer);
}
