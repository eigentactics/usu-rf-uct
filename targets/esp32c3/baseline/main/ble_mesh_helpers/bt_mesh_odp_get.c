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
typedef void (*mesh_timeout_fn)(struct k_work *);

extern uint32_t bt_mesh_ext_client_common_get_opcode(void *common);
extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg,
                                       uint32_t opcode);
extern int bt_mesh_ext_client_send_msg(void *common,
                                       struct net_buf_simple *msg,
                                       bool need_ack,
                                       mesh_timeout_fn on_timeout);
extern void w60_odp_cli_timeout_handler(struct k_work *work);
extern void bt_mesh_lib_log_error(const char *format, ...);

/* The listing does not include the bytes of .LC8. Override this with the
 * extracted literal if exact null-input log output is required. */
#ifndef BT_MESH_ODP_GET_NULL_FORMAT
#define BT_MESH_ODP_GET_NULL_FORMAT "%s, Invalid parameter"
#endif

int bt_mesh_odp_get(void *common)
{
    struct {
        uint8_t storage[6];
        struct net_buf_simple msg;
    } frame;

    if (common == 0) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    frame.msg.data = frame.storage;
    frame.msg.len = 0;
    frame.msg.size = sizeof frame.storage;
    frame.msg.__buf = frame.storage;

    uint32_t opcode = bt_mesh_ext_client_common_get_opcode(common);
    bt_mesh_ext_model_msg_init(&frame.msg, opcode);
    return bt_mesh_ext_client_send_msg(common, &frame.msg, true,
                                      w60_odp_cli_timeout_handler);
}
