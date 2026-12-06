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

_Static_assert(offsetof(struct net_buf_simple, len) == 4, "RV32 layout required");
_Static_assert(offsetof(struct net_buf_simple, size) == 6, "RV32 layout required");
_Static_assert(offsetof(struct net_buf_simple, __buf) == 8, "RV32 layout required");
_Static_assert(sizeof(struct net_buf_simple) == 12, "RV32 layout required");

struct k_work;

extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg,
                                       uint32_t opcode);
extern int bt_mesh_ext_client_send_msg(void *param, struct net_buf_simple *msg,
                                       bool need_ack,
                                       void (*handler)(struct k_work *));
extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * Bind these references to the original object symbols. If they are local,
 * expose them when integrating this replacement. The disassembly does not
 * include the bytes of .LC0, so the null path uses the original format string.
 */
extern void w60_brc_cli_timeout_handler(struct k_work *work);

int bt_mesh_subnet_bridge_get(void *param)
{
    if (param == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    _Alignas(4) uint8_t storage[6];
    struct net_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof storage,
        .__buf = storage,
    };

    bt_mesh_ext_model_msg_init(&msg, UINT32_C(0x80b1));
    return bt_mesh_ext_client_send_msg(param, &msg, true, w60_brc_cli_timeout_handler);
}
