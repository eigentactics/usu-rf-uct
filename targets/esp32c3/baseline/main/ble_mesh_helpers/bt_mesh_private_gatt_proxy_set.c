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

_Static_assert(sizeof(void *) == 4, "requires ILP32");
_Static_assert(offsetof(struct net_buf_simple, len) == 4, "unexpected len offset");
_Static_assert(offsetof(struct net_buf_simple, size) == 6, "unexpected size offset");
_Static_assert(offsetof(struct net_buf_simple, __buf) == 8, "unexpected backing pointer offset");
_Static_assert(sizeof(struct net_buf_simple) == 12, "unexpected buffer layout");

extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg,
                                       uint32_t opcode);
extern uint8_t *bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *msg,
                                             uint8_t value);
extern int bt_mesh_ext_client_send_msg(struct bt_mesh_client_common_param *param,
                                       struct net_buf_simple *msg,
                                       bool need_ack,
                                       void (*handler)(struct k_work *));
extern void bt_mesh_lib_log_error(const char *format, ...);

/* The link must expose the original timeout callback under this name. */
extern void w60_prb_cli_timeout_handler(struct k_work *work);

int bt_mesh_private_gatt_proxy_set(struct bt_mesh_client_common_param *param,
                                   uint8_t state)
{
    /* The original log strings are not present in the supplied disassembly. */
    if (param == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    if (state > 1u) {
        bt_mesh_lib_log_error("Invalid private_gatt_proxy 0x%02x", state);
        return -22;
    }

    uint8_t storage[7];
    struct net_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof(storage),
        .__buf = storage,
    };

    bt_mesh_ext_model_msg_init(&msg, UINT32_C(0x8064));
    (void)bt_mesh_ext_buf_simple_add_u8(&msg, state);
    return bt_mesh_ext_client_send_msg(param, &msg, true, w60_prb_cli_timeout_handler);
}
