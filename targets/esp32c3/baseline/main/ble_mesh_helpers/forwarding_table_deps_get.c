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
extern void *bt_mesh_ext_subnet_get(uint16_t net_idx);
extern const uint8_t *bt_mesh_ext_funcs_get(void);
extern void *find_path_entry(void *sub, const uint8_t *filter);
extern uint16_t get_dependent_node_list_size(void *entry, uint8_t is_origin);
extern struct net_buf_simple *bt_mesh_ext_alloc_buf(uint16_t len);
extern void bt_mesh_ext_free_buf(struct net_buf_simple *buf);
extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg, uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *buf, uint8_t val);
extern void bt_mesh_ext_buf_simple_add_le16(struct net_buf_simple *buf, uint16_t val);
extern void bt_mesh_ext_mutex_lock(void *mutex);
extern void bt_mesh_ext_mutex_unlock(void *mutex);
extern void bt_mesh_add_uar_le(struct net_buf_simple *buf, const void *uar);
extern int bt_mesh_ext_model_send(void *model, void *ctx, struct net_buf_simple *msg,
                                  const void *cb, void *cb_data);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern void bt_mesh_lib_log_debug(const char *fmt, ...);

static void store_u16(uint8_t *p, uint16_t v)
{
    memcpy(p, &v, sizeof(v));
}

static void *load_ptr(const uint8_t *p)
{
    void *v;
    memcpy(&v, p, sizeof(v));
    return v;
}

static void add_dep_list(struct net_buf_simple *msg, const uint8_t *entry,
                         size_t list_off, uint16_t skip_count)
{
    uint8_t *node;
    uint16_t idx = 0;

    bt_mesh_ext_mutex_lock(load_ptr(entry + 20));
    node = (uint8_t *)load_ptr(entry + list_off);
    while (node != NULL) {
        if (idx < skip_count) {
            idx++;
        } else {
            bt_mesh_add_uar_le(msg, node + 4);
        }
        node = (uint8_t *)load_ptr(node);
    }
    bt_mesh_ext_mutex_unlock(load_ptr(entry + 20));
}

void forwarding_table_deps_get(void *model, void *ctx, struct net_buf_simple *buf)
{
    uint8_t filter[10] = { 0 };
    uint16_t raw0 = bt_mesh_ext_buf_simple_pull_le16(buf);
    uint8_t top4 = (uint8_t)(raw0 >> 12);
    uint16_t start_index;
    uint16_t path_origin;
    uint16_t dst;
    uint16_t net_idx;
    void *sub;
    uint8_t *entry = NULL;
    uint8_t status = 0;
    uint16_t orig_cnt = 0;
    uint16_t targ_cnt = 0;
    uint16_t total_deps = 0;
    uint16_t alloc_len = 19U;
    struct net_buf_simple *msg;

    if ((int16_t)raw0 < 0) {
        bt_mesh_lib_log_error("Prohibited field");
        return;
    }

    if ((top4 & 3U) == 0U) {
        bt_mesh_lib_log_error("Invalid dependents list mask 0b00");
        return;
    }

    start_index = bt_mesh_ext_buf_simple_pull_le16(buf);
    path_origin = bt_mesh_ext_buf_simple_pull_le16(buf);
    if ((int16_t)path_origin <= 0) {
        bt_mesh_lib_log_error("Invalid Path Origin 0x%04x", path_origin);
        return;
    }

    dst = bt_mesh_ext_buf_simple_pull_le16(buf);
    if ((uint16_t)(dst - 1U) > 0xfffcU || dst == 0xfffbU) {
        bt_mesh_lib_log_error("Invalid Destination 0x%04x", dst);
        return;
    }

    if ((int16_t)dst <= 0 && (top4 & 2U) != 0U) {
        bt_mesh_lib_log_error("Multicast dst with dep_list_mask bit 1 set");
        return;
    }

    if (path_origin == dst) {
        bt_mesh_lib_log_error("Path Origin equals to Destination (addr 0x%04x)", path_origin);
        return;
    }

    net_idx = raw0 & 0x0fffU;
    sub = bt_mesh_ext_subnet_get(net_idx);
    if (sub == NULL) {
        msg = bt_mesh_ext_alloc_buf(19U);
        if (msg == NULL) {
            bt_mesh_lib_log_error("%s, Out of memory", __func__);
            return;
        }
        bt_mesh_ext_model_msg_init(msg, 0x808bU);
        bt_mesh_ext_buf_simple_add_u8(msg, 4U);
        bt_mesh_ext_buf_simple_add_le16(msg, raw0);
        bt_mesh_ext_buf_simple_add_le16(msg, start_index);
        bt_mesh_ext_buf_simple_add_le16(msg, path_origin);
        bt_mesh_ext_buf_simple_add_le16(msg, dst);
        goto send_and_free;
    }

    if (buf->len == 2U) {
        uint16_t update_id = bt_mesh_ext_buf_simple_pull_le16(buf);
        uint16_t (*fn524)(void *);
        memcpy(&fn524, bt_mesh_ext_funcs_get() + 524, sizeof(fn524));
        if (fn524(sub) != update_id) {
            status = 20U;
            alloc_len = 19U;
            goto alloc_msg;
        }
    }

    filter[0] = 11U;
    filter[1] = (uint8_t)((raw0 >> 14) & 1U);
    store_u16(filter + 2, path_origin);
    store_u16(filter + 6, dst);
    entry = (uint8_t *)find_path_entry(sub, filter);
    if (entry == NULL) {
        bt_mesh_lib_log_warn("Path entry not found, path origin 0x%04x, dst 0x%04x", path_origin, dst);
        msg = bt_mesh_ext_alloc_buf(19U);
        if (msg == NULL) {
            bt_mesh_lib_log_error("%s, Out of memory", __func__);
            return;
        }
        bt_mesh_ext_model_msg_init(msg, 0x808bU);
        bt_mesh_ext_buf_simple_add_u8(msg, 18U);
        bt_mesh_ext_buf_simple_add_le16(msg, raw0);
        bt_mesh_ext_buf_simple_add_le16(msg, start_index);
        bt_mesh_ext_buf_simple_add_le16(msg, path_origin);
        bt_mesh_ext_buf_simple_add_le16(msg, dst);
        goto send_and_free;
    }

    if ((top4 & 1U) != 0U) {
        orig_cnt = get_dependent_node_list_size(entry, 1U);
        total_deps = orig_cnt;
    }
    if ((top4 & 2U) != 0U) {
        targ_cnt = get_dependent_node_list_size(entry, 0U);
        total_deps = (uint16_t)(total_deps + targ_cnt);
    }

    bt_mesh_lib_log_debug("DepTolSz:%d", total_deps);
    if (total_deps == 0U) {
        alloc_len = 19U;
    } else if (start_index >= total_deps) {
        bt_mesh_lib_log_warn("Too large start index %d, total size %d", start_index, total_deps);
        alloc_len = 19U;
    } else {
        alloc_len = (uint16_t)((total_deps - start_index) * 3U + 19U);
    }

alloc_msg:
    msg = bt_mesh_ext_alloc_buf(alloc_len);
    if (msg == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return;
    }

    bt_mesh_ext_model_msg_init(msg, 0x808bU);
    bt_mesh_ext_buf_simple_add_u8(msg, status);
    bt_mesh_ext_buf_simple_add_le16(msg, raw0);
    bt_mesh_ext_buf_simple_add_le16(msg, start_index);
    bt_mesh_ext_buf_simple_add_le16(msg, path_origin);
    bt_mesh_ext_buf_simple_add_le16(msg, dst);

    {
        uint16_t (*fn524)(void *);
        memcpy(&fn524, bt_mesh_ext_funcs_get() + 524, sizeof(fn524));
        bt_mesh_ext_buf_simple_add_le16(msg, fn524(sub));
    }

    if (status == 0U) {
        bool has_more_targ = (start_index < total_deps) && (targ_cnt != 0U);

        if (start_index < orig_cnt) {
            bt_mesh_ext_buf_simple_add_u8(msg, (uint8_t)(orig_cnt - start_index));
            bt_mesh_ext_buf_simple_add_u8(msg, has_more_targ ? (uint8_t)targ_cnt : 0U);
            add_dep_list(msg, entry, 28U, start_index);
            if (targ_cnt != 0U) {
                add_dep_list(msg, entry, 40U, 0U);
            }
        } else {
            bt_mesh_ext_buf_simple_add_u8(msg, 0U);
            if (has_more_targ) {
                uint16_t skip_t = (uint16_t)(start_index - orig_cnt);
                bt_mesh_ext_buf_simple_add_u8(msg, (uint8_t)(total_deps - start_index));
                add_dep_list(msg, entry, 40U, skip_t);
            } else {
                bt_mesh_ext_buf_simple_add_u8(msg, 0U);
            }
        }
    }

send_and_free:
    if (bt_mesh_ext_model_send(model, ctx, msg, NULL, NULL) != 0) {
        bt_mesh_lib_log_error("Failed to send Forwarding Table Dependents Get Status");
    }
    bt_mesh_ext_free_buf(msg);
}
