/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

struct bt_mesh_ext_client_common_param;
struct bt_mesh_uar;
struct k_work;

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

extern bool bt_mesh_uar_valid(const struct bt_mesh_uar *uar);
extern uint32_t bt_mesh_ext_client_common_get_opcode(
    struct bt_mesh_ext_client_common_param *common);
extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg,
                                      uint32_t opcode);
extern void bt_mesh_add_uar_le(struct net_buf_simple *msg,
                              const struct bt_mesh_uar *uar);

/* If w60_srpl_cli_timeout_handler is archive-local, expose it when linking this TU. */
extern void w60_srpl_cli_timeout_handler(struct k_work *work);
extern int bt_mesh_ext_client_send_msg(
    struct bt_mesh_ext_client_common_param *common,
    struct net_buf_simple *msg,
    bool acknowledged,
    void (*timeout)(struct k_work *));

extern void bt_mesh_lib_log_error(const char *fmt, ...);

int bt_mesh_solic_pdu_rpl_items_clear(
    struct bt_mesh_ext_client_common_param *common,
    const struct bt_mesh_uar *uar)
{
    uint8_t storage[9];
    struct net_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof storage,
        .__buf = storage,
    };
    uint32_t opcode;

    if (!common || !uar) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }
    if (!bt_mesh_uar_valid(uar)) {
        const uint8_t *raw = (const uint8_t *)uar;
        uint16_t range_start = (uint16_t)(raw[0] | (raw[1] << 8));
        bt_mesh_lib_log_error("Invalid Unicast Address Range (%d, 0x%04x, %d)",
                              range_start & 1u, range_start >> 1, raw[2]);
        return -22;
    }

    opcode = bt_mesh_ext_client_common_get_opcode(common);
    bt_mesh_ext_model_msg_init(&msg, opcode);
    bt_mesh_add_uar_le(&msg, uar);

    opcode = bt_mesh_ext_client_common_get_opcode(common);
    return bt_mesh_ext_client_send_msg(common, &msg,
                                       opcode == UINT32_C(0x8078),
                                       w60_srpl_cli_timeout_handler);
}
