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

struct bt_mesh_forwarding_table_deps_add {
    uint16_t net_idx;
    uint16_t path_origin;
    uint16_t dst;
    uint8_t dep_origin_uar_list_size;
    uint8_t dep_target_uar_list_size;
    struct bt_mesh_uar *dep_origin_uar_list;
    struct bt_mesh_uar *dep_target_uar_list;
};

_Static_assert(sizeof(struct bt_mesh_uar) == 4 &&
               offsetof(struct bt_mesh_forwarding_table_deps_add, net_idx) == 0 &&
               offsetof(struct bt_mesh_forwarding_table_deps_add, path_origin) == 2 &&
               offsetof(struct bt_mesh_forwarding_table_deps_add, dst) == 4 &&
               offsetof(struct bt_mesh_forwarding_table_deps_add, dep_origin_uar_list_size) == 6 &&
               offsetof(struct bt_mesh_forwarding_table_deps_add, dep_target_uar_list_size) == 7 &&
               offsetof(struct bt_mesh_forwarding_table_deps_add, dep_origin_uar_list) == 8 &&
               offsetof(struct bt_mesh_forwarding_table_deps_add, dep_target_uar_list) == 12,
               "RV32 bt_mesh_forwarding_table_deps_add layout");

struct k_work;

extern bool bt_mesh_uar_valid(const struct bt_mesh_uar *uar);
extern bool bt_mesh_addr_in_uar(const struct bt_mesh_uar *uar, uint16_t addr);
extern bool bt_mesh_uar_overlap(const struct bt_mesh_uar *a, const struct bt_mesh_uar *b);
extern struct net_buf_simple *bt_mesh_ext_alloc_buf(uint16_t size);
extern void bt_mesh_ext_free_buf(struct net_buf_simple *buf);
extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg, uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_le16(struct net_buf_simple *buf, uint16_t val);
extern uint8_t *bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *buf, uint8_t val);
extern void bt_mesh_add_uar_le(struct net_buf_simple *buf, const struct bt_mesh_uar *uar);
extern int bt_mesh_ext_client_send_msg(void *common, struct net_buf_simple *msg,
                                       bool need_ack, void (*cb)(struct k_work *));
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void w60_df_cli_timeout_handler(struct k_work *work);

int bt_mesh_forwarding_table_deps_add(void *common, const struct bt_mesh_forwarding_table_deps_add *add)
{
    if (common == NULL || add == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    if (add->net_idx > 0x0fffu) {
        bt_mesh_lib_log_error("Invalid NetKeyIndex 0x%04x", add->net_idx);
        return -22;
    }

    if ((int16_t)add->path_origin <= 0) {
        bt_mesh_lib_log_error("Invalid Path Origin 0x%04x", add->path_origin);
        return -22;
    }

    if (add->dst == 0u || add->dst == 0xfffbu) {
        bt_mesh_lib_log_error("Invalid Destination 0x%04x", add->dst);
        return -22;
    }

    if (add->path_origin == add->dst) {
        bt_mesh_lib_log_error("Path Origin equals to Destination (addr 0x%04x)", add->path_origin);
        return -22;
    }

    if ((add->dep_origin_uar_list_size != 0u && add->dep_origin_uar_list == NULL) ||
        (add->dep_target_uar_list_size != 0u && add->dep_target_uar_list == NULL)) {
        bt_mesh_lib_log_error("Invalid Unicast Addr Range list");
        return -22;
    }

    for (uint8_t i = 0; i < add->dep_origin_uar_list_size; i++) {
        const struct bt_mesh_uar *uar = &add->dep_origin_uar_list[i];
        if (!bt_mesh_uar_valid(uar)) {
            bt_mesh_lib_log_error("Invalid Dependent Origin Unicast Addr Range (0x%04x, %d)",
                                  uar->range_start, uar->range_length);
            return -22;
        }
        if (bt_mesh_addr_in_uar(uar, add->path_origin) ||
            bt_mesh_addr_in_uar(uar, add->dst)) {
            bt_mesh_lib_log_error("Same address in Dependent Origin UAR, 0x%04x, 0x%04x",
                                  add->path_origin, add->dst);
            return -22;
        }
    }

    for (uint8_t i = 0; i < add->dep_target_uar_list_size; i++) {
        const struct bt_mesh_uar *uar = &add->dep_target_uar_list[i];
        if (!bt_mesh_uar_valid(uar)) {
            bt_mesh_lib_log_error("Invalid Dependent Target Unicast Addr Range (0x%04x, %d)",
                                  uar->range_start, uar->range_length);
            return -22;
        }
        if (bt_mesh_addr_in_uar(uar, add->path_origin) ||
            bt_mesh_addr_in_uar(uar, add->dst)) {
            bt_mesh_lib_log_error("Same address in Dependent Target UAR, 0x%04x, 0x%04x",
                                  add->path_origin, add->dst);
            return -22;
        }
    }

    if (add->dep_origin_uar_list_size != 0u && add->dep_target_uar_list_size != 0u) {
        for (uint8_t i = 0; i < add->dep_origin_uar_list_size; i++) {
            for (uint8_t j = 0; j < add->dep_target_uar_list_size; j++) {
                if (bt_mesh_uar_overlap(&add->dep_origin_uar_list[i],
                                        &add->dep_target_uar_list[j])) {
                    bt_mesh_lib_log_error("Dependent Origin & Dependent Target overlap, origin 0x%04x %d, target 0x%04x %d",
                                          add->dep_origin_uar_list[i].range_start,
                                          add->dep_origin_uar_list[i].range_length,
                                          add->dep_target_uar_list[j].range_start,
                                          add->dep_target_uar_list[j].range_length);
                    return -22;
                }
            }
        }
    }

    uint16_t size = (uint16_t)(14u + ((uint16_t)add->dep_origin_uar_list_size +
                                      (uint16_t)add->dep_target_uar_list_size) * 3u);
    struct net_buf_simple *msg = bt_mesh_ext_alloc_buf(size);
    if (msg == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    bt_mesh_ext_model_msg_init(msg, UINT32_C(0x8087));
    bt_mesh_ext_buf_simple_add_le16(msg, add->net_idx);
    bt_mesh_ext_buf_simple_add_le16(msg, add->path_origin);
    bt_mesh_ext_buf_simple_add_le16(msg, add->dst);
    bt_mesh_ext_buf_simple_add_u8(msg, add->dep_origin_uar_list_size);
    bt_mesh_ext_buf_simple_add_u8(msg, add->dep_target_uar_list_size);

    for (uint8_t i = 0; i < add->dep_origin_uar_list_size; i++) {
        bt_mesh_add_uar_le(msg, &add->dep_origin_uar_list[i]);
    }

    for (uint8_t i = 0; i < add->dep_target_uar_list_size; i++) {
        bt_mesh_add_uar_le(msg, &add->dep_target_uar_list[i]);
    }

    int err = bt_mesh_ext_client_send_msg(common, msg, true, w60_df_cli_timeout_handler);
    bt_mesh_ext_free_buf(msg);
    return err;
}
