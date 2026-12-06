/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

struct bt_mesh_client_common_param;
struct k_work;

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

_Static_assert(sizeof(struct net_buf_simple) == 12, "RV32 buffer layout");
_Static_assert(offsetof(struct net_buf_simple, len) == 4, "length offset");
_Static_assert(offsetof(struct net_buf_simple, size) == 6, "capacity offset");
_Static_assert(offsetof(struct net_buf_simple, __buf) == 8, "backing pointer offset");

extern uint32_t bt_mesh_ext_client_common_get_opcode(
    struct bt_mesh_client_common_param *common);
extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg,
                                      uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *msg,
                                        uint8_t value);
extern int bt_mesh_ext_client_send_msg(
    struct bt_mesh_client_common_param *common, struct net_buf_simple *msg,
    bool need_ack, void (*handler)(struct k_work *));

/*
 * The link must bind this reference to the original timeout callback.
 * If w60_odp_cli_timeout_handler is object-local, expose it under this name when linking.
 */
extern void w60_odp_cli_timeout_handler(struct k_work *work);

extern void bt_mesh_lib_log_error(const char *fmt, ...);

int bt_mesh_odp_set(struct bt_mesh_client_common_param *common, uint8_t value)
{
    uint8_t storage[7];
    struct net_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof storage,
        .__buf = storage,
    };

    if (common == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    uint32_t opcode = bt_mesh_ext_client_common_get_opcode(common);
    bt_mesh_ext_model_msg_init(&msg, opcode);
    bt_mesh_ext_buf_simple_add_u8(&msg, value);
    return bt_mesh_ext_client_send_msg(common, &msg, true, w60_odp_cli_timeout_handler);
}
