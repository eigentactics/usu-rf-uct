/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

struct k_work;

extern uint32_t bt_mesh_ext_client_common_get_opcode(void *common);
extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg,
                                       uint32_t opcode);
extern int bt_mesh_ext_client_send_msg(void *common,
                                      struct net_buf_simple *msg,
                                      bool need_ack,
                                      void (*handler)(struct k_work *));
extern void w60_rpr_cli_timeout_handler(struct k_work *work);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

int w60_rpr_cli_send_msg_with_none(void *common)
{
    /* rpr_cli.c.o +0x48: .LC23 with __func__.7 (the retail static's name). */
    if (common == 0) {
        bt_mesh_lib_log_error("%s, Invalid parameter", "send_msg_with_none");
        return -22;
    }

    _Alignas(4) uint8_t storage[6];
    struct net_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof storage,
        .__buf = storage,
    };

    uint32_t opcode = bt_mesh_ext_client_common_get_opcode(common);
    bt_mesh_ext_model_msg_init(&msg, opcode);
    return bt_mesh_ext_client_send_msg(common, &msg, true, w60_rpr_cli_timeout_handler);
}
