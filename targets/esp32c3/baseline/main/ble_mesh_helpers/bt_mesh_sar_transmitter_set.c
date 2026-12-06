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

struct k_work;

extern uint32_t bt_mesh_ext_client_common_get_opcode(const void *common);
extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg,
                                      uint32_t opcode);
extern uint8_t *bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *msg,
                                             uint8_t value);
extern int bt_mesh_ext_client_send_msg(void *common,
                                      struct net_buf_simple *msg,
                                      bool need_ack,
                                      void (*on_timeout)(struct k_work *));
extern void w60_sar_cli_timeout_handler(struct k_work *work);

_Static_assert(offsetof(struct net_buf_simple, data) == 0 &&
               offsetof(struct net_buf_simple, len) == 4 &&
               offsetof(struct net_buf_simple, size) == 6 &&
               offsetof(struct net_buf_simple, __buf) == 8 &&
               sizeof(struct net_buf_simple) == 12,
               "Unexpected RV32 net_buf_simple layout");

extern void bt_mesh_lib_log_error(const char *fmt, ...);

int bt_mesh_sar_transmitter_set(void *common, const void *transmitter)
{
    _Alignas(4) uint8_t storage[10];
    struct net_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof storage,
        .__buf = storage,
    };
    const uint8_t *bytes = transmitter;

    if (common == NULL || bytes == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    uint32_t opcode = bt_mesh_ext_client_common_get_opcode(common);
    bt_mesh_ext_model_msg_init(&msg, opcode);

    bt_mesh_ext_buf_simple_add_u8(&msg, bytes[0]);
    bt_mesh_ext_buf_simple_add_u8(&msg, bytes[1]);
    bt_mesh_ext_buf_simple_add_u8(&msg, bytes[2]);
    bt_mesh_ext_buf_simple_add_u8(&msg, (uint8_t)(bytes[3] & 0x0fu));

    return bt_mesh_ext_client_send_msg(common, &msg, true, w60_sar_cli_timeout_handler);
}
