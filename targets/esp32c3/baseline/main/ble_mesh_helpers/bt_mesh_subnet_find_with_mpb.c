/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

struct bt_mesh_subnet;

typedef const void *(*mpb_key_get_fn)(struct bt_mesh_subnet *, bool);

struct mesh_ext_funcs_abi {
    uint8_t reserved[656];
    mpb_key_get_fn mpb_key_get;
};

_Static_assert(sizeof(void *) == 4 && sizeof(mpb_key_get_fn) == 4,
               "This translation unit requires the RV32 ILP32 ABI");
_Static_assert(offsetof(struct mesh_ext_funcs_abi, mpb_key_get) == 656,
               "Unexpected extension table layout");

extern uint32_t bt_mesh_ext_rx_netkey_size(void);
extern struct bt_mesh_subnet *bt_mesh_ext_rx_netkey_get(uint32_t index);
extern uint32_t bt_mesh_ext_sub_get_net_idx(struct bt_mesh_subnet *sub);
extern uint32_t bt_mesh_ext_sub_get_kr_phase(struct bt_mesh_subnet *sub);
extern const struct mesh_ext_funcs_abi *bt_mesh_ext_funcs_get(void);
extern int bt_mesh_private_beacon_deobfuscate(void *mpb, const void *key);

struct bt_mesh_subnet *bt_mesh_subnet_find_with_mpb(void *mpb, bool *new_key)
{
    uint32_t count = bt_mesh_ext_rx_netkey_size();

    for (uint32_t i = 0; i != count; ++i) {
        struct bt_mesh_subnet *sub = bt_mesh_ext_rx_netkey_get(i);
        if (sub == NULL || bt_mesh_ext_sub_get_net_idx(sub) == UINT16_MAX) {
            continue;
        }

        const struct mesh_ext_funcs_abi *funcs = bt_mesh_ext_funcs_get();
        const void *key = funcs->mpb_key_get(sub, false);
        if (bt_mesh_private_beacon_deobfuscate(mpb, key) == 0) {
            *new_key = false;
            return sub;
        }

        if (bt_mesh_ext_sub_get_kr_phase(sub) == 0) {
            continue;
        }

        funcs = bt_mesh_ext_funcs_get();
        key = funcs->mpb_key_get(sub, true);
        if (bt_mesh_private_beacon_deobfuscate(mpb, key) == 0) {
            *new_key = true;
            return sub;
        }
    }

    return NULL;
}
