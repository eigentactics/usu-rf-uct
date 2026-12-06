/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

struct bt_mesh_directed_control_set {
    uint16_t net_idx;
    uint8_t directed_forwarding;
    uint8_t directed_relay;
    uint8_t directed_proxy;
    uint8_t directed_proxy_use_default;
    uint8_t directed_friend;
};

_Static_assert(offsetof(struct bt_mesh_directed_control_set, net_idx) == 0 &&
               offsetof(struct bt_mesh_directed_control_set, directed_forwarding) == 2 &&
               offsetof(struct bt_mesh_directed_control_set, directed_relay) == 3 &&
               offsetof(struct bt_mesh_directed_control_set, directed_proxy) == 4 &&
               offsetof(struct bt_mesh_directed_control_set, directed_proxy_use_default) == 5 &&
               offsetof(struct bt_mesh_directed_control_set, directed_friend) == 6,
               "RV32 bt_mesh_directed_control_set layout");

struct k_work;

extern uint32_t bt_mesh_ext_client_common_get_opcode(const void *common);
extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg, uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_le16(struct net_buf_simple *buf, uint16_t val);
extern uint8_t *bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *buf, uint8_t val);
extern int bt_mesh_ext_client_send_msg(void *common, struct net_buf_simple *msg,
                                       bool need_ack, void (*cb)(struct k_work *));
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void w60_df_cli_timeout_handler(struct k_work *work);

int bt_mesh_directed_control_set(void *common, const struct bt_mesh_directed_control_set *set)
{
    if (common == NULL || set == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    if (set->net_idx > 0x0fffu) {
        bt_mesh_lib_log_error("Invalid NetKeyIndex 0x%04x", set->net_idx);
        return -22;
    }

    uint8_t df = set->directed_forwarding;
    uint8_t dr = set->directed_relay;
    uint8_t dp = set->directed_proxy;
    uint8_t dp_def = set->directed_proxy_use_default;
    uint8_t dfr = set->directed_friend;

    if ((df | dr) > 1u ||
        (uint8_t)(dp - 2u) <= 252u ||
        (uint8_t)(dp_def - 2u) <= 252u ||
        (uint8_t)(dfr - 2u) <= 252u) {
        bt_mesh_lib_log_error("Invalid directed control (0x%02x, 0x%02x, 0x%02x, 0x%02x, 0x%02x)",
                              df, dr, dp, dp_def, dfr);
        return -22;
    }

    if ((dp == 1u && dp_def == 0xffu) || (dp != 1u && dp_def != 0xffu)) {
        bt_mesh_lib_log_error("Invalid directed proxy (use default), 0x%02x, 0x%02x", dp, dp_def);
        return -22;
    }

    if (df == 0u && (dr == 1u || dp == 1u || dfr == 1u)) {
        bt_mesh_lib_log_error("Directed forwarding disabled, but other is enabled (0x%02x, 0x%02x, 0x%02x)",
                              dr, dp, dfr);
        return -22;
    }

    _Alignas(4) uint8_t storage[13];
    struct net_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof(storage),
        .__buf = storage,
    };

    uint32_t opcode = bt_mesh_ext_client_common_get_opcode(common);
    bt_mesh_ext_model_msg_init(&msg, opcode);
    bt_mesh_ext_buf_simple_add_le16(&msg, set->net_idx);
    bt_mesh_ext_buf_simple_add_u8(&msg, set->directed_forwarding);
    bt_mesh_ext_buf_simple_add_u8(&msg, set->directed_relay);
    bt_mesh_ext_buf_simple_add_u8(&msg, set->directed_proxy);
    bt_mesh_ext_buf_simple_add_u8(&msg, set->directed_proxy_use_default);
    bt_mesh_ext_buf_simple_add_u8(&msg, set->directed_friend);

    return bt_mesh_ext_client_send_msg(common, &msg, true, w60_df_cli_timeout_handler);
}
