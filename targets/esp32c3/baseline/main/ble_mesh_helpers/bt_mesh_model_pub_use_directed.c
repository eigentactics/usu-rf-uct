/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

struct bt_mesh_net_tx;
struct bt_mesh_subnet;

extern uint32_t bt_mesh_ext_net_tx_get_send_tag(struct bt_mesh_net_tx *tx);
extern const void *bt_mesh_ext_funcs_get(void);
extern struct bt_mesh_subnet *
bt_mesh_ext_net_tx_get_sub(struct bt_mesh_net_tx *tx);
extern uint32_t bt_mesh_ext_net_tx_set_send_tag(struct bt_mesh_net_tx *tx,
                                               uint8_t tag);

typedef uint32_t (*directed_check_fn)(struct bt_mesh_subnet *);

_Static_assert(sizeof(directed_check_fn) == 4,
               "Expected RV32 function pointers");

uint32_t bt_mesh_model_pub_use_directed(struct bt_mesh_net_tx *tx,
                                       uint32_t mode)
{
    uint32_t tag = bt_mesh_ext_net_tx_get_send_tag(tx);
    const unsigned char *funcs = bt_mesh_ext_funcs_get();
    directed_check_fn check;

    memcpy(&check, funcs + 360, sizeof check);

    struct bt_mesh_subnet *sub = bt_mesh_ext_net_tx_get_sub(tx);
    uint32_t result = check(sub);

    if (result != 1u)
        return result;

    if (mode == 1u)
        tag |= 4u;
    else if (mode == 0u)
        tag |= 2u;
    else
        return result;

    return bt_mesh_ext_net_tx_set_send_tag(tx, (uint8_t)tag);
}
