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

struct bt_mesh_forwarding_table_deps_del {
    uint16_t net_idx;
    uint16_t path_origin;
    uint16_t dst;
    uint8_t dep_origin_list_size;
    uint8_t dep_target_list_size;
    uint16_t *dep_origin_list;
    uint16_t *dep_target_list;
};

_Static_assert(offsetof(struct bt_mesh_forwarding_table_deps_del, net_idx) == 0 &&
               offsetof(struct bt_mesh_forwarding_table_deps_del, path_origin) == 2 &&
               offsetof(struct bt_mesh_forwarding_table_deps_del, dst) == 4 &&
               offsetof(struct bt_mesh_forwarding_table_deps_del, dep_origin_list_size) == 6 &&
               offsetof(struct bt_mesh_forwarding_table_deps_del, dep_target_list_size) == 7 &&
               offsetof(struct bt_mesh_forwarding_table_deps_del, dep_origin_list) == 8 &&
               offsetof(struct bt_mesh_forwarding_table_deps_del, dep_target_list) == 12,
               "RV32 bt_mesh_forwarding_table_deps_del layout");

struct k_work;

extern struct net_buf_simple *bt_mesh_ext_alloc_buf(uint16_t size);
extern void bt_mesh_ext_free_buf(struct net_buf_simple *buf);
extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg, uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_le16(struct net_buf_simple *buf, uint16_t val);
extern uint8_t *bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *buf, uint8_t val);
extern void *bt_mesh_ext_buf_simple_add_mem(struct net_buf_simple *buf, const void *mem, size_t len);
extern int bt_mesh_ext_client_send_msg(void *common, struct net_buf_simple *msg,
                                       bool need_ack, void (*cb)(struct k_work *));
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern const char *bt_hex(const void *buf, size_t len);
extern void w60_df_cli_timeout_handler(struct k_work *work);

int bt_mesh_forwarding_table_deps_del(void *common, const struct bt_mesh_forwarding_table_deps_del *del)
{
    if (common == NULL || del == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    if (del->net_idx > 0x0fffu) {
        bt_mesh_lib_log_error("Invalid NetKeyIndex 0x%04x", del->net_idx);
        return -22;
    }

    if ((int16_t)del->path_origin <= 0) {
        bt_mesh_lib_log_error("Invalid Path Origin 0x%04x", del->path_origin);
        return -22;
    }

    if (del->dst == 0u || del->dst == 0xfffbu) {
        bt_mesh_lib_log_error("Invalid Destination 0x%04x", del->dst);
        return -22;
    }

    if (del->path_origin == del->dst) {
        bt_mesh_lib_log_error("Path Origin equals to Destination (addr 0x%04x)", del->path_origin);
        return -22;
    }

    if ((del->dep_origin_list_size != 0u && del->dep_origin_list == NULL) ||
        (del->dep_target_list_size != 0u && del->dep_target_list == NULL)) {
        bt_mesh_lib_log_error("Invalid dependents list");
        return -22;
    }

    if (del->dep_target_list_size != 0u && (int16_t)del->dst <= 0) {
        bt_mesh_lib_log_error("Prohibited Dependent Target list size %d", del->dep_target_list_size);
        return -22;
    }

    for (uint8_t i = 0; i < del->dep_origin_list_size; i++) {
        uint16_t addr = *(const uint16_t *)((const uint8_t *)del->dep_origin_list + (size_t)i * 4u);
        if ((int16_t)addr <= 0 || addr == del->path_origin || addr == del->dst) {
            bt_mesh_lib_log_error("Invalid Dependent Origin address 0x%04x", addr);
            return -22;
        }
    }

    for (uint8_t i = 0; i < del->dep_target_list_size; i++) {
        uint16_t addr = *(const uint16_t *)((const uint8_t *)del->dep_target_list + (size_t)i * 4u);
        if ((int16_t)addr <= 0 || addr == del->path_origin || addr == del->dst) {
            bt_mesh_lib_log_error("Invalid Dependent Target address 0x%04x", addr);
            return -22;
        }
    }

    if (del->dep_origin_list_size != 0u && del->dep_target_list_size != 0u) {
        for (uint8_t i = 0; i < del->dep_origin_list_size; i++) {
            uint16_t o_addr = *(const uint16_t *)((const uint8_t *)del->dep_origin_list + (size_t)i * 4u);
            for (uint8_t j = 0; j < del->dep_target_list_size; j++) {
                uint16_t t_addr = *(const uint16_t *)((const uint8_t *)del->dep_target_list + (size_t)j * 4u);
                if (t_addr == o_addr) {
                    bt_mesh_lib_log_warn("Dependent Origin:%s", bt_hex(del->dep_origin_list, (size_t)del->dep_origin_list_size * 2u));
                    bt_mesh_lib_log_warn("Dependent Target:%s", bt_hex(del->dep_target_list, (size_t)del->dep_target_list_size * 2u));
                    return -22;
                }
            }
        }
    }

    uint16_t size = (uint16_t)(((uint16_t)del->dep_origin_list_size +
                                (uint16_t)del->dep_target_list_size + 7u) * 2u);
    struct net_buf_simple *msg = bt_mesh_ext_alloc_buf(size);
    if (msg == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    bt_mesh_ext_model_msg_init(msg, UINT32_C(0x8088));
    bt_mesh_ext_buf_simple_add_le16(msg, del->net_idx);
    bt_mesh_ext_buf_simple_add_le16(msg, del->path_origin);
    bt_mesh_ext_buf_simple_add_le16(msg, del->dst);
    bt_mesh_ext_buf_simple_add_u8(msg, del->dep_origin_list_size);
    bt_mesh_ext_buf_simple_add_u8(msg, del->dep_target_list_size);
    if (del->dep_origin_list_size != 0u) {
        bt_mesh_ext_buf_simple_add_mem(msg, del->dep_origin_list, (size_t)del->dep_origin_list_size * 2u);
    }
    if (del->dep_target_list_size != 0u) {
        bt_mesh_ext_buf_simple_add_mem(msg, del->dep_target_list, (size_t)del->dep_target_list_size * 2u);
    }

    int err = bt_mesh_ext_client_send_msg(common, msg, true, w60_df_cli_timeout_handler);
    bt_mesh_ext_free_buf(msg);
    return err;
}
