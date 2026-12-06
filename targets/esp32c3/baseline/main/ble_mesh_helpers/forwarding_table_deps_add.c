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
extern void *bt_mesh_ext_elem_find(uint16_t addr);
extern bool is_supporting_node(void *sub);
extern void bt_mesh_get_uar_from_raw_le(void *uar, const void *raw);
extern bool bt_mesh_uar_valid(const void *uar);
extern bool bt_mesh_addr_in_uar(const void *uar, uint16_t addr);
extern uint16_t bt_mesh_uar_size(const void *uar);
extern bool bt_mesh_uar_overlap(const void *uar1, const void *uar2);
extern void *find_path_entry(void *sub, const uint8_t *filter);
extern uint16_t bt_mesh_raw_uar_range_start_le(const void *raw);
extern uint8_t bt_mesh_raw_uar_selem_count_le(const void *raw);
extern uint16_t bt_mesh_raw_uar_size_le(const void *raw);
extern void *find_and_add_dependent_node(void *entry, uint16_t range_start,
                                         uint8_t selem_count, uint8_t is_origin,
                                         uint8_t *failed);
extern void update_forwarding_table_update_id(void *sub);
extern void send_forwarding_table_dep_status(void *model, void *ctx,
                                             uint8_t status, uint16_t net_idx,
                                             uint16_t path_origin, uint16_t dst);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern const char *bt_hex(const void *buf, size_t len);

static void store_u16(uint8_t *p, uint16_t v)
{
    memcpy(p, &v, sizeof(v));
}

void forwarding_table_deps_add(void *model, void *ctx, struct net_buf_simple *buf)
{
    uint8_t filter[10] = { 0 };
    uint16_t net_idx = bt_mesh_ext_buf_simple_pull_le16(buf);
    uint16_t path_origin;
    uint16_t dst;
    void *sub;
    uint8_t dep_orig_cnt;
    uint8_t dep_targ_cnt;
    const uint8_t *orig_raw = NULL;
    const uint8_t *targ_raw = NULL;
    uint16_t orig_len = 0;
    uint16_t targ_len = 0;
    void *entry;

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
        bt_mesh_lib_log_error("Prohibited Dependent Target Unicast Addr Range list size %d", dep_targ_cnt);
        return;
    }

    if ((uint8_t)(dep_orig_cnt | dep_targ_cnt) == 0U) {
        bt_mesh_lib_log_error("Origin and target unicast addr range list size are zero");
        return;
    }

    if (bt_mesh_ext_elem_find(path_origin) != NULL && dep_orig_cnt != 0U) {
        if (!is_supporting_node(sub)) {
            bt_mesh_lib_log_warn("Feature not supported, path origin 0x%04x", path_origin);
            send_forwarding_table_dep_status(model, ctx, 10U, net_idx, path_origin, dst);
            return;
        }
    }

    if ((int16_t)dst > 0 && bt_mesh_ext_elem_find(dst) != NULL && dep_targ_cnt != 0U) {
        if (!is_supporting_node(sub)) {
            bt_mesh_lib_log_warn("Feature not supported, dst 0x%04x", dst);
            send_forwarding_table_dep_status(model, ctx, 10U, net_idx, path_origin, dst);
            return;
        }
    }

    if (dep_orig_cnt != 0U) {
        for (uint16_t i = 0; i < dep_orig_cnt; i++) {
            uint32_t uar = 0;
            bt_mesh_get_uar_from_raw_le(&uar, buf->data + orig_len);
            if (!bt_mesh_uar_valid(&uar)) {
                bt_mesh_lib_log_error("Invalid Dependent Origin Unicast Addr Range (0x%04x, %d)", (uint16_t)(uar & 0xffffU) >> 1, (uint8_t)(uar >> 16));
                return;
            }
            if (bt_mesh_addr_in_uar(&uar, path_origin) ||
                bt_mesh_addr_in_uar(&uar, dst)) {
                bt_mesh_lib_log_error("Found same address in Dependent Origin Unicast Addr Range (0x%04x, 0x%04x, 0x%04x, %d)",
                                      path_origin, dst, (uint16_t)(uar & 0xffffU) >> 1, (uint8_t)(uar >> 16));
                return;
            }
            orig_len = (uint16_t)(orig_len + bt_mesh_uar_size(&uar));
        }

        if (buf->len < orig_len) {
            bt_mesh_lib_log_error("Invalid Dependent Origin Unicast Addr Range list length %d", buf->len);
            return;
        }
        if (dep_targ_cnt != 0U) {
            if ((uint16_t)(orig_len + 1U) >= buf->len) {
                bt_mesh_lib_log_error("Invalid Dependent Origin Unicast Addr Range list length %d", buf->len);
                return;
            }
        } else if (buf->len != orig_len) {
            bt_mesh_lib_log_error("Invalid Dependent Origin Unicast Addr Range list length %d", buf->len);
            return;
        }

        orig_raw = (const uint8_t *)bt_mesh_ext_buf_simple_pull_mem(buf, orig_len);
    }

    if (dep_targ_cnt != 0U) {
        for (uint16_t i = 0; i < dep_targ_cnt; i++) {
            uint32_t uar = 0;
            bt_mesh_get_uar_from_raw_le(&uar, buf->data + targ_len);
            if (!bt_mesh_uar_valid(&uar)) {
                bt_mesh_lib_log_error("Invalid Dependent Target Unicast Addr Range (0x%04x, %d)", (uint16_t)(uar & 0xffffU) >> 1, (uint8_t)(uar >> 16));
                return;
            }
            if (bt_mesh_addr_in_uar(&uar, path_origin) ||
                bt_mesh_addr_in_uar(&uar, dst)) {
                bt_mesh_lib_log_error("Found same address in Dependent Target Unicast Addr Range (0x%04x, 0x%04x, 0x%04x, %d)",
                                      path_origin, dst, (uint16_t)(uar & 0xffffU) >> 1, (uint8_t)(uar >> 16));
                return;
            }
            targ_len = (uint16_t)(targ_len + bt_mesh_uar_size(&uar));
        }

        if (buf->len != targ_len) {
            bt_mesh_lib_log_error("Invalid Dependent Target Unicast Addr Range length %d", buf->len);
            return;
        }

        targ_raw = (const uint8_t *)bt_mesh_ext_buf_simple_pull_mem(buf, targ_len);

        if (dep_orig_cnt != 0U) {
            uint16_t o_off = 0;
            for (uint16_t i = 0; i < dep_orig_cnt; i++) {
                uint32_t uar_o = 0;
                uint16_t t_off = 0;
                bt_mesh_get_uar_from_raw_le(&uar_o, orig_raw + o_off);
                for (uint16_t j = 0; j < dep_targ_cnt; j++) {
                    uint32_t uar_t = 0;
                    bt_mesh_get_uar_from_raw_le(&uar_t, targ_raw + t_off);
                    if (bt_mesh_uar_overlap(&uar_o, &uar_t)) {
                        bt_mesh_lib_log_warn("OverlapDepOri:%s:Tar:%s", bt_hex(orig_raw, orig_len), bt_hex(targ_raw, targ_len));
                        return;
                    }
                    t_off = (uint16_t)(t_off + bt_mesh_uar_size(&uar_t));
                }
                o_off = (uint16_t)(o_off + bt_mesh_uar_size(&uar_o));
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

    if (dep_orig_cnt != 0U) {
        const uint8_t *p = orig_raw;
        for (uint16_t i = 0; i < dep_orig_cnt; i++) {
            uint16_t r_start = bt_mesh_raw_uar_range_start_le(p);
            uint8_t r_selem = bt_mesh_raw_uar_selem_count_le(p);
            uint8_t failed = 0;
            if (find_and_add_dependent_node(entry, r_start, r_selem, 1U, &failed) == NULL &&
                failed != 0U) {
                bt_mesh_lib_log_error("Failed to add address to dep_origin_list");
                send_forwarding_table_dep_status(model, ctx, 5U, net_idx, path_origin, dst);
                return;
            }
            p += bt_mesh_raw_uar_size_le(p);
        }
    }

    if (dep_targ_cnt != 0U) {
        const uint8_t *p = targ_raw;
        for (uint16_t i = 0; i < dep_targ_cnt; i++) {
            uint16_t r_start = bt_mesh_raw_uar_range_start_le(p);
            uint8_t r_selem = bt_mesh_raw_uar_selem_count_le(p);
            uint8_t failed = 0;
            if (find_and_add_dependent_node(entry, r_start, r_selem, 0U, &failed) == NULL &&
                failed != 0U) {
                bt_mesh_lib_log_error("Failed to add address to dep_target_list");
                send_forwarding_table_dep_status(model, ctx, 5U, net_idx, path_origin, dst);
                return;
            }
            p += bt_mesh_raw_uar_size_le(p);
        }
    }

    update_forwarding_table_update_id(sub);
    send_forwarding_table_dep_status(model, ctx, 0U, net_idx, path_origin, dst);
}
