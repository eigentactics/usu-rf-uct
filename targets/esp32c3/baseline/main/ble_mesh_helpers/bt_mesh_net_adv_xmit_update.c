/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* Use full RV32 register values at the external ABI boundary. */
extern uint32_t bt_mesh_ext_net_tx_get_app_idx(void *tx);
extern uint32_t bt_mesh_ext_net_tx_get_send_tag(void *tx);
extern uint32_t bt_mesh_ext_net_tx_get_send_cred(void *tx);
extern uint32_t bt_mesh_tag_friendship(uint32_t tag);
extern uint32_t bt_mesh_tag_relay(uint32_t tag);
extern const void *bt_mesh_ext_config_get(void);
extern uint32_t bt_mesh_ext_net_transmit_get(void);
extern uint32_t bt_mesh_ext_relay_retransmit_get(void);
extern uint32_t bt_mesh_direct_net_transmit_get(void);
extern uint32_t bt_mesh_direct_relay_retransmit_get(void);
extern uint32_t bt_mesh_direct_ctl_net_transmit_get(void);
extern uint32_t bt_mesh_direct_ctl_relay_retransmit_get(void);
extern uint32_t bt_mesh_ext_net_tx_set_xmit(void *tx, uint32_t xmit);

/* Read the aligned first word without assuming the config object's C type. */
typedef uint32_t config_word_t __attribute__((__may_alias__));

uint32_t bt_mesh_net_adv_xmit_update(void *tx)
{
    const uint32_t app_idx = bt_mesh_ext_net_tx_get_app_idx(tx);
    const uint32_t tag = bt_mesh_ext_net_tx_get_send_tag(tx);
    uint32_t xmit;

    if (bt_mesh_tag_friendship(tag) != 0u) {
        const uint32_t net_xmit = bt_mesh_ext_net_transmit_get();
        const uint32_t interval = (uint8_t)(10u * ((net_xmit >> 3) + 1u));
        /* On a byte input, mulhu by 0xCCCCCCCD computes floor(4*x/5). */
        const uint32_t scaled = (4u * interval) / 5u;
        xmit = ((scaled & 0xf8u) - 8u) & 0xf8u;
    } else if (bt_mesh_ext_net_tx_get_send_cred(tx) != 2u) {
        if (bt_mesh_tag_relay(tag) != 0u)
            xmit = bt_mesh_ext_relay_retransmit_get();
        else
            xmit = bt_mesh_ext_net_transmit_get();
    } else {
        const config_word_t config =
            *(const config_word_t *)bt_mesh_ext_config_get();

        if ((config & (UINT32_C(1) << 21)) == 0u) {
            xmit = bt_mesh_ext_net_transmit_get();
        } else if (bt_mesh_tag_relay(tag) != 0u) {
            if (app_idx == 0xffffu)
                xmit = bt_mesh_direct_ctl_relay_retransmit_get();
            else
                xmit = bt_mesh_direct_relay_retransmit_get();
        } else {
            if (app_idx == 0xffffu)
                xmit = bt_mesh_direct_ctl_net_transmit_get();
            else
                xmit = bt_mesh_direct_net_transmit_get();
        }
    }

    return bt_mesh_ext_net_tx_set_xmit(tx, xmit);
}
