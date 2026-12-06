/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct bt_mesh_net_tx;

extern uint32_t bt_mesh_ext_net_tx_get_send_tag(struct bt_mesh_net_tx *tx);
extern uint32_t bt_mesh_tag_immutable_cred(uint32_t tag);
extern uint32_t bt_mesh_ext_net_tx_get_send_cred(struct bt_mesh_net_tx *tx);
extern uint32_t bt_mesh_ext_net_tx_get_net_idx(struct bt_mesh_net_tx *tx);
extern uint32_t bt_mesh_ext_net_tx_get_addr(struct bt_mesh_net_tx *tx);
extern uint32_t use_friend_cred(uint32_t net_idx, uint32_t addr);
extern const void *bt_mesh_ext_config_get(void);

typedef uint32_t config_word_t __attribute__((__may_alias__));

uint32_t bt_mesh_valid_security_cred(struct bt_mesh_net_tx *tx)
{
    uint32_t tag = bt_mesh_ext_net_tx_get_send_tag(tx);
    if (bt_mesh_tag_immutable_cred(tag) == 0)
        return 1;

    uint32_t cred = bt_mesh_ext_net_tx_get_send_cred(tx);
    if (cred > 2)
        return 0;

    if (cred == 1) {
        uint32_t net_idx = bt_mesh_ext_net_tx_get_net_idx(tx);
        uint32_t addr = bt_mesh_ext_net_tx_get_addr(tx);
        uint32_t result = use_friend_cred(net_idx, addr);
        if (result != 0)
            (void)bt_mesh_ext_config_get();
        return result;
    }

    const volatile config_word_t *config = bt_mesh_ext_config_get();
    uint32_t word = *config;
    return cred != 2 || ((word >> 21) & 1u) != 0;
}
