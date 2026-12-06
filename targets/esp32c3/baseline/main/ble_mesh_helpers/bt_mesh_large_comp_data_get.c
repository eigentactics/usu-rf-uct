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

_Static_assert(offsetof(struct net_buf_simple, len) == 4, "RV32 layout required");
_Static_assert(offsetof(struct net_buf_simple, size) == 6, "RV32 layout required");
_Static_assert(offsetof(struct net_buf_simple, __buf) == 8, "RV32 layout required");
_Static_assert(sizeof(struct net_buf_simple) == 12, "RV32 layout required");

extern uint32_t bt_mesh_ext_client_common_get_opcode(
    struct bt_mesh_client_common_param *param);
extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *buf,
                                       uint32_t opcode);
extern uint8_t *bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *buf,
                                              uint8_t value);
extern uint8_t *bt_mesh_ext_buf_simple_add_le16(struct net_buf_simple *buf,
                                                uint16_t value);
extern int bt_mesh_ext_client_send_msg(
    struct bt_mesh_client_common_param *param, struct net_buf_simple *buf,
    bool need_ack, void (*handler)(struct k_work *));

/* If this symbol is local in lcd_cli.c.o, expose it when linking this replacement. */
extern void w60_lcd_cli_timeout_handler(struct k_work *work);

extern void bt_mesh_lib_log_error(const char *fmt, ...);

int bt_mesh_large_comp_data_get(struct bt_mesh_client_common_param *param,
                                uint8_t page, uint16_t offset)
{
    _Alignas(8) uint8_t storage[9];
    struct net_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof(storage),
        .__buf = storage,
    };

    if (param == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    uint32_t opcode = bt_mesh_ext_client_common_get_opcode(param);
    bt_mesh_ext_model_msg_init(&msg, opcode);
    bt_mesh_ext_buf_simple_add_u8(&msg, page);
    bt_mesh_ext_buf_simple_add_le16(&msg, offset);
    return bt_mesh_ext_client_send_msg(param, &msg, true, w60_lcd_cli_timeout_handler);
}
