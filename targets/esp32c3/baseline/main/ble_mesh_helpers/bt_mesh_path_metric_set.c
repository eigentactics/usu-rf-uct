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

struct bt_mesh_path_metric_set {
    uint16_t net_idx;
    uint8_t path_metric_type:3,
            path_lifetime:2;
};

_Static_assert(offsetof(struct bt_mesh_path_metric_set, net_idx) == 0 &&
               sizeof(struct bt_mesh_path_metric_set) == 4,
               "RV32 bt_mesh_path_metric_set layout");

struct k_work;

extern uint32_t bt_mesh_ext_client_common_get_opcode(const void *common);
extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg, uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_le16(struct net_buf_simple *buf, uint16_t val);
extern uint8_t *bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *buf, uint8_t val);
extern int bt_mesh_ext_client_send_msg(void *common, struct net_buf_simple *msg,
                                       bool need_ack, void (*cb)(struct k_work *));
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void w60_df_cli_timeout_handler(struct k_work *work);

int bt_mesh_path_metric_set(void *common, const struct bt_mesh_path_metric_set *set)
{
    if (common == NULL || set == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    if (set->net_idx > 0x0fffu) {
        bt_mesh_lib_log_error("Invalid NetKeyIndex 0x%04x", set->net_idx);
        return -22;
    }

    if (set->path_metric_type != 0u) {
        bt_mesh_lib_log_error("RFU path metric 0x%02x", set->path_metric_type);
        return -22;
    }

    _Alignas(4) uint8_t storage[9];
    struct net_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof(storage),
        .__buf = storage,
    };

    uint32_t opcode = bt_mesh_ext_client_common_get_opcode(common);
    bt_mesh_ext_model_msg_init(&msg, opcode);
    bt_mesh_ext_buf_simple_add_le16(&msg, set->net_idx);
    uint8_t val = (uint8_t)(((uint8_t)set->path_lifetime << 3) | set->path_metric_type);
    bt_mesh_ext_buf_simple_add_u8(&msg, val);

    return bt_mesh_ext_client_send_msg(common, &msg, true, w60_df_cli_timeout_handler);
}
