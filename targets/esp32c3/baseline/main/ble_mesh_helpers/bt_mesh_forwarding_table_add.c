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

struct bt_mesh_uar {
    uint16_t len_present:1,
             range_start:15;
    uint8_t range_length;
};

struct bt_mesh_forwarding_table_add {
    uint16_t net_idx:12,
             unicast_dst:1,
             bw_path_validated:1;
    struct bt_mesh_uar path_origin;
    union {
        struct bt_mesh_uar path_target;
        uint16_t multicast_dst;
    };
    uint16_t bearer_twd_path_origin;
    uint16_t bearer_twd_path_target;
};

_Static_assert(sizeof(struct bt_mesh_uar) == 4 &&
               offsetof(struct bt_mesh_forwarding_table_add, path_origin) == 2 &&
               offsetof(struct bt_mesh_forwarding_table_add, path_target) == 6 &&
               offsetof(struct bt_mesh_forwarding_table_add, multicast_dst) == 6 &&
               offsetof(struct bt_mesh_forwarding_table_add, bearer_twd_path_origin) == 10 &&
               offsetof(struct bt_mesh_forwarding_table_add, bearer_twd_path_target) == 12,
               "RV32 bt_mesh_forwarding_table_add layout");

struct k_work;

extern bool bt_mesh_uar_valid(const struct bt_mesh_uar *uar);
extern bool bt_mesh_uar_overlap(const struct bt_mesh_uar *a, const struct bt_mesh_uar *b);
extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg, uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_le16(struct net_buf_simple *buf, uint16_t val);
extern void bt_mesh_add_uar_le(struct net_buf_simple *buf, const struct bt_mesh_uar *uar);
extern int bt_mesh_ext_client_send_msg(void *common, struct net_buf_simple *msg,
                                       bool need_ack, void (*cb)(struct k_work *));
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void w60_df_cli_timeout_handler(struct k_work *work);

int bt_mesh_forwarding_table_add(void *common, const struct bt_mesh_forwarding_table_add *add)
{
    if (common == NULL || add == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    if (!add->unicast_dst && add->bw_path_validated) {
        bt_mesh_lib_log_error("Invalid Forward Table Add flag");
        return -22;
    }

    if (!bt_mesh_uar_valid(&add->path_origin)) {
        bt_mesh_lib_log_error("Invalid Path Origin Unicast Addr Range (0x%04x, %d)",
                              add->path_origin.range_start, add->path_origin.range_length);
        return -22;
    }

    if (add->unicast_dst) {
        if (!bt_mesh_uar_valid(&add->path_target)) {
            bt_mesh_lib_log_error("Invalid Path Target Unicast Addr Range (0x%04x, %d)",
                                  add->path_target.range_start, add->path_target.range_length);
            return -22;
        }
        if (bt_mesh_uar_overlap(&add->path_origin, &add->path_target)) {
            bt_mesh_lib_log_error("Path Origin & Path Target overlap");
            return -22;
        }
    } else {
        if (add->multicast_dst == 0xfffbu || add->multicast_dst < 0x8000u) {
            bt_mesh_lib_log_error("Invalid multicast dst 0x%04x", add->multicast_dst);
            return -22;
        }
    }

    _Alignas(4) uint8_t storage[20];
    struct net_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof(storage),
        .__buf = storage,
    };

    bt_mesh_ext_model_msg_init(&msg, UINT32_C(0x8084));
    uint16_t header = (uint16_t)(((uint16_t)add->bw_path_validated << 15) |
                                 ((uint16_t)add->unicast_dst << 14) |
                                 add->net_idx);
    bt_mesh_ext_buf_simple_add_le16(&msg, header);
    bt_mesh_add_uar_le(&msg, &add->path_origin);
    if (add->unicast_dst) {
        bt_mesh_add_uar_le(&msg, &add->path_target);
    } else {
        bt_mesh_ext_buf_simple_add_le16(&msg, add->multicast_dst);
    }
    bt_mesh_ext_buf_simple_add_le16(&msg, add->bearer_twd_path_origin);
    bt_mesh_ext_buf_simple_add_le16(&msg, add->bearer_twd_path_target);

    return bt_mesh_ext_client_send_msg(common, &msg, true, w60_df_cli_timeout_handler);
}
