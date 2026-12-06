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

extern uint32_t bt_mesh_ext_client_common_get_opcode(void *common);
extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg,
                                      uint32_t opcode);
extern int bt_mesh_ext_client_send_msg(void *common,
                                       struct net_buf_simple *msg,
                                       bool need_ack,
                                       void (*timeout)(struct k_work *));
extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * The link must make the original w60_sar_cli_timeout_handler available here. If it is
 * local to sar_cli.c.o, expose it through a link-visible alias.
 */
extern void w60_sar_cli_timeout_handler(struct k_work *work);

/*
 * Supply the exact NUL-terminated bytes referenced by .LC10 under this
 * symbol. The disassembly does not include those bytes.
 */

_Static_assert(offsetof(struct net_buf_simple, len) == 4 &&
               offsetof(struct net_buf_simple, size) == 6 &&
               offsetof(struct net_buf_simple, __buf) == 8 &&
               sizeof(struct net_buf_simple) == 12,
               "Expected the RV32 ILP32 net_buf_simple layout");

int w60_sar_cli_send_msg_with_none(void *common)
{
    uint8_t storage[6];
    struct net_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof(storage),
        .__buf = storage,
    };

    if (common == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", "send_msg_with_none");
        return -22;
    }

    uint32_t opcode = bt_mesh_ext_client_common_get_opcode(common);
    bt_mesh_ext_model_msg_init(&msg, opcode);
    return bt_mesh_ext_client_send_msg(common, &msg, true, w60_sar_cli_timeout_handler);
}
