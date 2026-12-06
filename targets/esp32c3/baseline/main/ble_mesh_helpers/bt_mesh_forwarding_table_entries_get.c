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

struct bt_mesh_forwarding_table_entries_get {
    uint16_t net_idx:12,
             filter_mask:4;
    uint16_t start_index;
    uint16_t path_origin;
    uint16_t dst;
    bool include_id;
    uint16_t update_id;
};

_Static_assert(offsetof(struct bt_mesh_forwarding_table_entries_get, start_index) == 2 &&
               offsetof(struct bt_mesh_forwarding_table_entries_get, path_origin) == 4 &&
               offsetof(struct bt_mesh_forwarding_table_entries_get, dst) == 6 &&
               offsetof(struct bt_mesh_forwarding_table_entries_get, include_id) == 8 &&
               offsetof(struct bt_mesh_forwarding_table_entries_get, update_id) == 10,
               "RV32 bt_mesh_forwarding_table_entries_get layout");

struct k_work;

extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg, uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_le16(struct net_buf_simple *buf, uint16_t val);
extern int bt_mesh_ext_client_send_msg(void *common, struct net_buf_simple *msg,
                                       bool need_ack, void (*cb)(struct k_work *));
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void w60_df_cli_timeout_handler(struct k_work *work);

int bt_mesh_forwarding_table_entries_get(void *common, const struct bt_mesh_forwarding_table_entries_get *get)
{
    if (common == NULL || get == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    if ((get->filter_mask & 3u) == 0u) {
        bt_mesh_lib_log_error("Invalid filter mask 0x%02x", get->filter_mask);
        return -22;
    }

    if ((get->filter_mask & 4u) != 0u) {
        if ((int16_t)get->path_origin <= 0) {
            bt_mesh_lib_log_error("Invalid Path Origin 0x%04x", get->path_origin);
            return -22;
        }
    }

    if ((get->filter_mask & 8u) != 0u) {
        if (get->dst == 0u || get->dst == 0xfffbu) {
            bt_mesh_lib_log_error("Invalid Destination 0x%04x", get->dst);
            return -22;
        }
        if ((get->filter_mask & 4u) != 0u && get->path_origin == get->dst) {
            bt_mesh_lib_log_error("Path Origin equals to Destination (addr 0x%04x)", get->path_origin);
            return -22;
        }
    }

    _Alignas(4) uint8_t storage[16];
    struct net_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof(storage),
        .__buf = storage,
    };

    bt_mesh_ext_model_msg_init(&msg, UINT32_C(0x808e));
    uint16_t val = (uint16_t)(((uint16_t)get->filter_mask << 12) | get->net_idx);
    bt_mesh_ext_buf_simple_add_le16(&msg, val);
    bt_mesh_ext_buf_simple_add_le16(&msg, get->start_index);
    if ((get->filter_mask & 4u) != 0u) {
        bt_mesh_ext_buf_simple_add_le16(&msg, get->path_origin);
    }
    if ((get->filter_mask & 8u) != 0u) {
        bt_mesh_ext_buf_simple_add_le16(&msg, get->dst);
    }
    if (get->include_id) {
        bt_mesh_ext_buf_simple_add_le16(&msg, get->update_id);
    }

    return bt_mesh_ext_client_send_msg(common, &msg, true, w60_df_cli_timeout_handler);
}
