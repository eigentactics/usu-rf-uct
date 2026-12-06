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

_Static_assert(sizeof(void *) == 4, "requires RV32 ILP32");
_Static_assert(offsetof(struct net_buf_simple, data) == 0, "unexpected buffer layout");
_Static_assert(offsetof(struct net_buf_simple, len) == 4, "unexpected buffer layout");
_Static_assert(offsetof(struct net_buf_simple, size) == 6, "unexpected buffer layout");
_Static_assert(offsetof(struct net_buf_simple, __buf) == 8, "unexpected buffer layout");
_Static_assert(sizeof(struct net_buf_simple) == 12, "unexpected buffer layout");

extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *buf,
                                      uint32_t opcode);
extern uint8_t *bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *buf,
                                             uint8_t value);
extern int bt_mesh_ext_client_send_msg(
    struct bt_mesh_client_common_param *common,
    struct net_buf_simple *buf,
    bool need_ack,
    void (*timeout)(struct k_work *));

/* The link must expose brc_cli.c.o's original callback under this name
 * if the symbol is local in the archive member. */
extern void w60_brc_cli_timeout_handler(struct k_work *work);

extern void bt_mesh_lib_log_error(const char *fmt, ...);

int bt_mesh_subnet_bridge_set(struct bt_mesh_client_common_param *common,
                              uint32_t bridge)
{
    if (common == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }
    if (bridge > 1u) {
        bt_mesh_lib_log_error("Invalid subnet_bridge 0x%02x", bridge);
        return -22;
    }

    _Alignas(4) uint8_t storage[7];
    struct net_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof(storage),
        .__buf = storage,
    };

    bt_mesh_ext_model_msg_init(&msg, 0x80B2u);
    (void)bt_mesh_ext_buf_simple_add_u8(&msg, (uint8_t)bridge);
    return bt_mesh_ext_client_send_msg(common, &msg, true, w60_brc_cli_timeout_handler);
}
