/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct sar_msg_buf {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

_Static_assert(offsetof(struct sar_msg_buf, len) == 4, "unexpected len offset");
_Static_assert(offsetof(struct sar_msg_buf, size) == 6, "unexpected size offset");
_Static_assert(offsetof(struct sar_msg_buf, __buf) == 8, "unexpected base offset");
_Static_assert(sizeof(struct sar_msg_buf) == 12, "unexpected buffer layout");

struct k_work;
typedef void (*sar_timeout_fn)(struct k_work *);

extern uint32_t bt_mesh_ext_client_common_get_opcode(void *common);
extern void bt_mesh_ext_model_msg_init(struct sar_msg_buf *msg, uint32_t opcode);
extern uint8_t *bt_mesh_ext_buf_simple_add_u8(struct sar_msg_buf *msg,
                                             uint8_t value);
extern int bt_mesh_ext_client_send_msg(void *common, struct sar_msg_buf *msg,
                                       int need_ack, sar_timeout_fn timeout);

/* Bind this reference to the original callback. If w60_sar_cli_timeout_handler is
 * object-local in sar_cli.c.o, expose it at link time under this name. */
extern void w60_sar_cli_timeout_handler(struct k_work *work);

extern void bt_mesh_lib_log_error(const char *fmt, ...);

int bt_mesh_sar_receiver_set(void *common, const void *receiver)
{
    uint8_t storage[9];
    struct sar_msg_buf msg = {
        .data = storage,
        .len = 0,
        .size = sizeof(storage),
        .__buf = storage,
    };
    const uint8_t *bytes = receiver;

    if (common == NULL || bytes == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    uint32_t opcode = bt_mesh_ext_client_common_get_opcode(common);
    bt_mesh_ext_model_msg_init(&msg, opcode);
    bt_mesh_ext_buf_simple_add_u8(&msg, bytes[0]);
    bt_mesh_ext_buf_simple_add_u8(&msg, bytes[1]);
    bt_mesh_ext_buf_simple_add_u8(&msg, (uint8_t)(bytes[2] & 3u));

    return bt_mesh_ext_client_send_msg(common, &msg, 1, w60_sar_cli_timeout_handler);
}
