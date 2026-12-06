/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* df_cli.c.o: the NetKeyIndex-checked "get" request shared by the Directed
 * Forwarding client getters.
 *
 * Retail send_msg_with_le16 builds a 2-byte-payload request (8-byte buffer:
 * opcode + le16 + MIC headroom) and sends it acknowledged with the client
 * timeout handler. Every getter first rejects net_idx > 0x0fff. The two
 * archive builds lay this out differently: the standard build inlines the
 * helper into bt_mesh_directed_control_get and folds the six identical
 * getters onto it (tail call); the log-compressed build keeps separate
 * getter bodies, each with its own log id, tail-calling send_msg_with_le16.
 * The C keeps one inline body so both layouts are reproduced.
 */
#ifndef BLE_MESH_DF_CLI_SEND_H
#define BLE_MESH_DF_CLI_SEND_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

_Static_assert(offsetof(struct net_buf_simple, data) == 0 &&
               offsetof(struct net_buf_simple, len) == 4 &&
               offsetof(struct net_buf_simple, size) == 6 &&
               offsetof(struct net_buf_simple, __buf) == 8 &&
               sizeof(struct net_buf_simple) == 12,
               "RV32 net_buf_simple layout");

struct k_work;

#define BT_MESH_KEY_IDX_MAX 0x0fffu
#define BLE_MESH_EINVAL 22

extern uint32_t bt_mesh_ext_client_common_get_opcode(const void *common);
extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg, uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_le16(struct net_buf_simple *buf, uint16_t val);
extern int bt_mesh_ext_client_send_msg(void *common, struct net_buf_simple *msg,
                                       bool need_ack, void (*cb)(struct k_work *));
extern void bt_mesh_lib_log_error(const char *fmt, ...);
/* df_cli.c.o local timeout_handler, renamed by the firmware link map. */
extern void w60_df_cli_timeout_handler(struct k_work *work);

static inline int df_cli_send_msg_with_le16(void *common, uint16_t val)
{
    if (common == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", "send_msg_with_le16");
        return -BLE_MESH_EINVAL;
    }

    _Alignas(4) uint8_t storage[8];
    struct net_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof(storage),
        .__buf = storage,
    };

    bt_mesh_ext_model_msg_init(&msg, bt_mesh_ext_client_common_get_opcode(common));
    bt_mesh_ext_buf_simple_add_le16(&msg, val);
    return bt_mesh_ext_client_send_msg(common, &msg, true, w60_df_cli_timeout_handler);
}

static inline int df_cli_net_idx_get(void *common, uint16_t net_idx)
{
    if (net_idx > BT_MESH_KEY_IDX_MAX) {
        bt_mesh_lib_log_error("Invalid NetKeyIndex 0x%04x", net_idx);
        return -BLE_MESH_EINVAL;
    }
    return df_cli_send_msg_with_le16(common, net_idx);
}

#endif
