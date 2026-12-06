/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/*
 * Link against the exact relocation targets from the pinned prb_cli.c.o,
 * exported under the names below. The disassembly does not contain the log
 * strings or the timeout handler body, so this unit does not substitute for
 * them. If retaining prb_cli.c.o in the link, rename its original
 * bt_mesh_private_beacon_set definition to avoid a duplicate symbol.
 */

struct k_work;
extern void prb_cli_original_timeout_handler(struct k_work *work);

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

_Static_assert(sizeof(void *) == 4 && sizeof(int) == 4, "requires ILP32");
_Static_assert(offsetof(struct net_buf_simple, data) == 0, "data offset");
_Static_assert(offsetof(struct net_buf_simple, len) == 4, "len offset");
_Static_assert(offsetof(struct net_buf_simple, size) == 6, "size offset");
_Static_assert(offsetof(struct net_buf_simple, __buf) == 8, "backing offset");
_Static_assert(sizeof(struct net_buf_simple) == 12, "buffer descriptor size");

extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg,
                                       uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *msg,
                                           uint8_t value);
extern int bt_mesh_ext_client_send_msg(void *params, struct net_buf_simple *msg,
                                       bool need_ack,
                                       void (*timeout)(struct k_work *));
extern void bt_mesh_lib_log_debug(const char *format, ...);
extern void bt_mesh_lib_log_error(const char *format, ...);

int bt_mesh_private_beacon_set(void *params, const void *set)
{
    const uint8_t *fields = set;

    if (params == NULL || fields == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    if (fields[0] > 1u) {
        bt_mesh_lib_log_error("Invalid private_beacon 0x%02x", fields[0]);
        return -22;
    }

    _Alignas(4) uint8_t backing[8];
    struct net_buf_simple msg = {
        .data = backing,
        .len = 0,
        .size = sizeof(backing),
        .__buf = backing,
    };

    bt_mesh_ext_model_msg_init(&msg, 0x8061u);
    bt_mesh_ext_buf_simple_add_u8(&msg, fields[0]);

    if (fields[1] != 0u) {
        bt_mesh_lib_log_debug("Random Update Interval Steps state is present.");
        bt_mesh_ext_buf_simple_add_u8(&msg, fields[2]);
    }

    return bt_mesh_ext_client_send_msg(params, &msg, true,
                                       prb_cli_original_timeout_handler);
}
