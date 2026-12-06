/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void bt_mesh_ext_beacon_update_observation(uint32_t);
extern uint32_t bt_mesh_ext_timer_get_32(void);
extern uint32_t bt_mesh_ext_rx_netkey_size(void);
extern void *bt_mesh_ext_rx_netkey_get(uint32_t);
extern uint32_t bt_mesh_ext_sub_get_net_idx(void *);
extern const void *bt_mesh_ext_funcs_get(void);
extern const void *bt_mesh_ext_config_get(void);

extern unsigned char __meshlib_var_BLE_MESH_ADV_BEACON;
extern const unsigned char prb_send_cb[] __asm__("send_cb.1");

extern void *bt_mesh_ext_adv_create(uint32_t, uint32_t);
extern void *bt_mesh_ext_buf_get_simple(void *);
extern void bt_mesh_private_beacon_create(void *, void *);
extern void bt_mesh_ext_adv_send(void *, uint32_t, const void *, uint32_t);
extern void bt_mesh_ext_buf_unref(void *);
extern void bt_mesh_lib_log_error(const char *, ...);

extern uint32_t bt_mesh_private_beacon_state_get(void);
extern uint32_t bt_mesh_ext_net_is_ivu_initiator(void);
extern void *mpb_timer;
extern uint32_t bt_mesh_timer_submit(void *, uint32_t);

typedef uint32_t __attribute__((__may_alias__)) alias_word;
typedef uint32_t (*subnet_query)(void *);
typedef uint32_t (*subnet_flag_query)(void *, uint32_t);
typedef subnet_query __attribute__((__may_alias__)) alias_subnet_query;
typedef subnet_flag_query __attribute__((__may_alias__)) alias_subnet_flag_query;

uint32_t prb_send_timeout(void)
{
    bt_mesh_ext_beacon_update_observation(1);
    const uint32_t now = bt_mesh_ext_timer_get_32();
    const uint32_t count = bt_mesh_ext_rx_netkey_size();

    for (uint32_t i = 0; i != count; ++i) {
        void *sub = bt_mesh_ext_rx_netkey_get(i);
        if (sub == 0 || bt_mesh_ext_sub_get_net_idx(sub) == UINT32_C(0xffff))
            continue;

        const unsigned char *funcs = bt_mesh_ext_funcs_get();
        subnet_query last_sent = *(const alias_subnet_query *)(funcs + 604);
        const uint32_t elapsed = now - last_sent(sub);

        if (elapsed <= UINT32_C(0x927bf)) {
            funcs = bt_mesh_ext_funcs_get();
            subnet_query observation = *(const alias_subnet_query *)(funcs + 612);
            const uint32_t threshold =
                observation(sub) * UINT32_C(10000) + UINT32_C(5000);
            if (elapsed < threshold)
                continue;
        }

        const alias_word *config = bt_mesh_ext_config_get();
        if ((*config & UINT32_C(64)) != 0) {
            funcs = bt_mesh_ext_funcs_get();
            subnet_flag_query skip =
                *(const alias_subnet_flag_query *)(funcs + 200);
            if (skip(sub, 1) != 0)
                continue;
        }

        void *adv = bt_mesh_ext_adv_create(__meshlib_var_BLE_MESH_ADV_BEACON, 0);
        if (adv == 0) {
            bt_mesh_lib_log_error("Out of private beacon buffer");
            break;
        }

        void *simple = bt_mesh_ext_buf_get_simple(adv);
        bt_mesh_private_beacon_create(sub, simple);
        const uint32_t net_idx = bt_mesh_ext_sub_get_net_idx(sub);
        bt_mesh_ext_adv_send(adv, 8, prb_send_cb, net_idx);
        bt_mesh_ext_buf_unref(adv);
    }

    if (bt_mesh_private_beacon_state_get() != 1 &&
        bt_mesh_ext_net_is_ivu_initiator() == 0)
        return 0;

    return bt_mesh_timer_submit(mpb_timer, UINT32_C(10000));
}
