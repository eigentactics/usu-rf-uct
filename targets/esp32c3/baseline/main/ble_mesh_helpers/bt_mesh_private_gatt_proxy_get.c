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

_Static_assert(sizeof(void *) == 4, "Requires ILP32");
_Static_assert(sizeof(struct net_buf_simple) == 12, "Unexpected buffer layout");
_Static_assert(offsetof(struct net_buf_simple, len) == 4, "Unexpected len offset");
_Static_assert(offsetof(struct net_buf_simple, size) == 6, "Unexpected size offset");
_Static_assert(offsetof(struct net_buf_simple, __buf) == 8, "Unexpected __buf offset");

extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg,
                                      uint32_t opcode);
extern int bt_mesh_ext_client_send_msg(struct bt_mesh_client_common_param *param,
                                      struct net_buf_simple *msg,
                                      bool need_ack,
                                      void (*handler)(struct k_work *work));
extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * If w60_prb_cli_timeout_handler is local in prb_cli.c.o, expose it to this unit when
 * linking. Bind prb_cli_null_param_format to that member's .LC0; the
 * disassembly gives its relocation target but not its string contents.
 */
extern void w60_prb_cli_timeout_handler(struct k_work *work);
extern const char prb_cli_null_param_format[];

int bt_mesh_private_gatt_proxy_get(struct bt_mesh_client_common_param *param)
{
    if (param == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    _Alignas(4) uint8_t storage[6];
    struct net_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof(storage),
        .__buf = storage,
    };

    bt_mesh_ext_model_msg_init(&msg, UINT32_C(0x8063));
    return bt_mesh_ext_client_send_msg(param, &msg, true, w60_prb_cli_timeout_handler);
}
