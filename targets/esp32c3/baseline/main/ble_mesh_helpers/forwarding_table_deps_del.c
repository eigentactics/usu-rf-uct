/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

extern uint16_t bt_mesh_ext_buf_simple_pull_le16(struct net_buf_simple *buf);
extern uint8_t bt_mesh_ext_buf_simple_pull_u8(struct net_buf_simple *buf);
extern void *bt_mesh_ext_buf_simple_pull_mem(struct net_buf_simple *buf, uint16_t len);
extern void *bt_mesh_ext_subnet_get(uint16_t net_idx);
extern void *find_path_entry(void *sub, const uint8_t *filter);
extern bool find_and_remove_dependent_node(void *entry, uint16_t addr, uint8_t is_origin);
extern void update_forwarding_table_update_id(void *sub);
extern void send_forwarding_table_dep_status(void *model, void *ctx,
                                             uint8_t status, uint16_t net_idx,
                                             uint16_t path_origin, uint16_t dst);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);

static uint16_t load_u16(const uint8_t *p)
{
    uint16_t v;
    memcpy(&v, p, sizeof(v));
    return v;
}

static void store_u16(uint8_t *p, uint16_t v)
{
    memcpy(p, &v, sizeof(v));
}

void forwarding_table_deps_del(void *model, void *ctx, struct net_buf_simple *buf)
{
    uint8_t filter[10] = { 0 };
    uint16_t net_idx;
    uint16_t path_origin;
    uint16_t dst;
    void *sub;
    uint8_t dep_orig_cnt;
    uint8_t dep_targ_cnt;
    const uint8_t *dep_orig_addrs = NULL;
    const uint8_t *dep_targ_addrs = NULL;
    void *entry;
    bool removed = false;

    if ((buf->len & 1U) != 0U) {
        bt_mesh_lib_log_error("Invalid Forward Table Dependents Delete (len %d)", buf->len);
        return;
    }

    net_idx = bt_mesh_ext_buf_simple_pull_le16(buf);
    if (net_idx >= 0x1000U) {
        bt_mesh_lib_log_error("Invalid NetKeyIndex 0x%04x", net_idx);
        return;
    }

    path_origin = bt_mesh_ext_buf_simple_pull_le16(buf);
    if ((int16_t)path_origin <= 0) {
        bt_mesh_lib_log_error("Prohibited Path Origin 0x%04x", path_origin);
        return;
    }

    dst = bt_mesh_ext_buf_simple_pull_le16(buf);
    if ((uint16_t)(dst - 1U) > 0xfffcU || dst == 0xfffbU) {
        bt_mesh_lib_log_error("Prohibited Destination 0x%04x", dst);
        return;
    }

    if (path_origin == dst) {
        bt_mesh_lib_log_error("Path Origin equals to Destination (addr 0x%04x)", path_origin);
        return;
    }

    sub = bt_mesh_ext_subnet_get(net_idx);
    if (sub == NULL) {
        send_forwarding_table_dep_status(model, ctx, 4U, net_idx, path_origin, dst);
        return;
    }

    dep_orig_cnt = bt_mesh_ext_buf_simple_pull_u8(buf);
    dep_targ_cnt = bt_mesh_ext_buf_simple_pull_u8(buf);

    if ((int16_t)dst <= 0 && dep_targ_cnt != 0U) {
        bt_mesh_lib_log_error("Prohibited Dependent Target list size %d", dep_targ_cnt);
        return;
    }

    if ((uint8_t)(dep_orig_cnt | dep_targ_cnt) == 0U) {
        bt_mesh_lib_log_error("Origin and target list size are zero");
        return;
    }

    if (dep_orig_cnt != 0U) {
        uint16_t orig_bytes;

        for (uint16_t i = 0; i < dep_orig_cnt; i++) {
            uint16_t addr = load_u16(buf->data + i * 2U);
            if ((int16_t)addr <= 0 || addr == path_origin || addr == dst) {
                bt_mesh_lib_log_error("Invalid Dependent Origin address 0x%04x", addr);
                return;
            }
        }

        orig_bytes = (uint16_t)(dep_orig_cnt * 2U);
        if (buf->len < orig_bytes) {
            bt_mesh_lib_log_error("Invalid Dependent Origin list length %d", buf->len);
            return;
        }
        if (dep_targ_cnt != 0U) {
            if ((uint16_t)(orig_bytes + 1U) >= buf->len) {
                bt_mesh_lib_log_error("Invalid Dependent Origin list length %d", buf->len);
                return;
            }
        } else if (buf->len != orig_bytes) {
            bt_mesh_lib_log_error("Invalid Dependent Origin list length %d", buf->len);
            return;
        }

        dep_orig_addrs = (const uint8_t *)bt_mesh_ext_buf_simple_pull_mem(buf, orig_bytes);
    }

    if (dep_targ_cnt != 0U) {
        uint16_t targ_bytes = (uint16_t)(dep_targ_cnt * 2U);

        if (buf->len != targ_bytes) {
            bt_mesh_lib_log_error("Invalid Dependent Target list length %d", buf->len);
            return;
        }

        for (uint16_t i = 0; i < dep_targ_cnt; i++) {
            uint16_t addr = load_u16(buf->data + i * 2U);
            if ((int16_t)addr <= 0 || addr == path_origin || addr == dst) {
                bt_mesh_lib_log_error("Invalid Dependent Target address 0x%04x", addr);
                return;
            }
        }

        dep_targ_addrs = (const uint8_t *)bt_mesh_ext_buf_simple_pull_mem(buf, targ_bytes);

        if (dep_orig_cnt != 0U) {
            for (uint16_t i = 0; i < dep_orig_cnt; i++) {
                uint16_t oa = load_u16(dep_orig_addrs + i * 2U);
                for (uint16_t j = 0; j < dep_targ_cnt; j++) {
                    if (load_u16(dep_targ_addrs + j * 2U) == oa) {
                        bt_mesh_lib_log_warn("DupDepOriWithDepTar:Addr:%04x", oa);
                        return;
                    }
                }
            }
        }
    }

    store_u16(filter, 267U);
    store_u16(filter + 2, path_origin);
    store_u16(filter + 6, dst);
    entry = find_path_entry(sub, filter);
    if (entry == NULL) {
        bt_mesh_lib_log_warn("Fixed path entry not found, path origin 0x%04x, dst 0x%04x", path_origin, dst);
        send_forwarding_table_dep_status(model, ctx, 18U, net_idx, path_origin, dst);
        return;
    }

    for (uint16_t i = 0; i < dep_orig_cnt; i++) {
        removed = find_and_remove_dependent_node(entry, load_u16(dep_orig_addrs + i * 2U), 1U);
    }
    for (uint16_t i = 0; i < dep_targ_cnt; i++) {
        removed = find_and_remove_dependent_node(entry, load_u16(dep_targ_addrs + i * 2U), 0U);
    }

    if (removed) {
        update_forwarding_table_update_id(sub);
    }

    send_forwarding_table_dep_status(model, ctx, 0U, net_idx, path_origin, dst);
}
