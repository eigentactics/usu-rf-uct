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

_Static_assert(offsetof(struct net_buf_simple, len) == 4, "Expected ILP32 layout");
_Static_assert(offsetof(struct net_buf_simple, size) == 6, "Expected ILP32 layout");
_Static_assert(offsetof(struct net_buf_simple, __buf) == 8, "Expected ILP32 layout");
_Static_assert(sizeof(struct net_buf_simple) == 12, "Expected ILP32 layout");

extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg,
                                      uint32_t opcode);
extern int bt_mesh_ext_client_send_msg(void *params,
                                       struct net_buf_simple *msg,
                                       bool need_ack,
                                       void (*handler)(struct k_work *));

/* If this symbol is local in brc_cli.c.o, expose it when linking the replacement. */
extern void w60_brc_cli_timeout_handler(struct k_work *work);

extern void bt_mesh_lib_log_error(const char *fmt, ...);

int bt_mesh_bridging_table_size_get(void *params)
{
    if (params == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    uint8_t storage[6];
    struct net_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof(storage),
        .__buf = storage,
    };

    bt_mesh_ext_model_msg_init(&msg, UINT32_C(0x80bb));
    return bt_mesh_ext_client_send_msg(params, &msg, true, w60_brc_cli_timeout_handler);
}
