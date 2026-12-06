/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>
#include <string.h>

struct bt_mesh_net_rx;
struct bt_mesh_rpl;

typedef struct bt_mesh_rpl *(*bridge_rpl_at_fn)(uint16_t index);

extern const void *bt_mesh_ext_config_get(void);
extern const void *bt_mesh_ext_funcs_get(void);
extern uint32_t bt_mesh_ext_rpl_get_src(const struct bt_mesh_rpl *rpl);
extern uint32_t bt_mesh_ext_net_rx_get_addr(const struct bt_mesh_net_rx *rx);
extern uint32_t bt_mesh_ext_net_rx_get_old_iv(const struct bt_mesh_net_rx *rx);
extern uint32_t bt_mesh_ext_rpl_get_old_iv(const struct bt_mesh_rpl *rpl);
extern uint32_t bt_mesh_ext_rpl_get_seq(const struct bt_mesh_rpl *rpl);
extern uint32_t bt_mesh_ext_net_rx_get_seq(const struct bt_mesh_net_rx *rx);
extern void bt_mesh_ext_update_rpl(struct bt_mesh_rpl *rpl,
                                   struct bt_mesh_net_rx *rx);
extern void bt_mesh_ext_net_rx_set_sbr_rpl(struct bt_mesh_net_rx *rx,
                                           bool value);
extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * The listing gives the relocation to .LC35, but not the literal's bytes.
 * Override this default with the archived literal for exact log output.
 */
#ifndef BT_MESH_BRIDGE_RPL_FULL_MESSAGE
#define BT_MESH_BRIDGE_RPL_FULL_MESSAGE "RPL is full!"
#endif

bool bt_mesh_bridge_rpl_find(struct bt_mesh_net_rx *rx)
{
    for (uint32_t index = 0; ; ++index) {
        const unsigned char *config = bt_mesh_ext_config_get();
        uint16_t count;
        memcpy(&count, config + 22, sizeof count);

        if (index >= count) {
            bt_mesh_lib_log_error("Bridge RPL is full!");
            return false;
        }

        const unsigned char *funcs = bt_mesh_ext_funcs_get();
        bridge_rpl_at_fn at;
        memcpy(&at, funcs + 672, sizeof at);
        struct bt_mesh_rpl *rpl = at((uint16_t)index);

        if (bt_mesh_ext_rpl_get_src(rpl) == 0) {
            bt_mesh_ext_update_rpl(rpl, rx);
            return false;
        }

        uint32_t src = bt_mesh_ext_rpl_get_src(rpl);
        uint32_t addr = bt_mesh_ext_net_rx_get_addr(rx);
        if (src != addr)
            continue;

        if (bt_mesh_ext_net_rx_get_old_iv(rx) != 0 &&
            bt_mesh_ext_rpl_get_old_iv(rpl) == 0) {
            bt_mesh_ext_net_rx_set_sbr_rpl(rx, true);
            return true;
        }

        uint32_t rx_old_iv = bt_mesh_ext_net_rx_get_old_iv(rx);
        uint32_t rpl_old_iv = bt_mesh_ext_rpl_get_old_iv(rpl);
        if (rx_old_iv == rpl_old_iv) {
            uint32_t rpl_seq = bt_mesh_ext_rpl_get_seq(rpl);
            uint32_t rx_seq = bt_mesh_ext_net_rx_get_seq(rx);
            if (rpl_seq >= rx_seq) {
                bt_mesh_ext_net_rx_set_sbr_rpl(rx, true);
                return true;
            }
        }

        bt_mesh_ext_update_rpl(rpl, rx);
        return false;
    }
}
