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
extern void bt_mesh_pull_uar_le(struct net_buf_simple *buf, void *uar);
extern bool bt_mesh_uar_valid(const void *uar);
extern uint16_t bt_mesh_uar_range_start(const void *uar);
extern uint8_t bt_mesh_uar_selem_count(const void *uar);
extern uint16_t bt_mesh_raw_uar_size_le(const void *raw);
extern bool bt_mesh_uar_overlap(const void *uar1, const void *uar2);
extern void *bt_mesh_ext_subnet_get(uint16_t net_idx);
extern const uint8_t *bt_mesh_ext_config_get(void);
extern const uint8_t *bt_mesh_ext_funcs_get(void);
extern bool multicast_dst_subscribed(void *sub, uint16_t dst);
extern uint16_t bt_mesh_ext_primary_addr(void);
extern uint8_t bt_mesh_ext_elem_count(void);
extern void *find_path_entry(void *sub, const uint8_t *filter);
extern void update_forwarding_table_update_id(void *sub);
extern uint16_t bt_mesh_get_forwarding_table_entry_cnt(void *sub, uint8_t fixed);
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_ext_free(void *ptr);
extern void bt_mesh_ext_mutex_create(void *mutex);
extern void bt_mesh_ext_r_mutex_lock(void *mutex);
extern void bt_mesh_ext_r_mutex_unlock(void *mutex);
extern void send_forwarding_table_status(void *model, void *ctx,
                                         uint8_t status, uint16_t net_idx,
                                         uint16_t path_origin, uint16_t dst);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);

/* The retail source passes __LINE__ to "InvBr:%d". The standard build passes
 * the line (df_srv.c.o: li a1,886 before bt_mesh_lib_log_warn). The
 * log_compressed build's ble_log_compress.py turns a __LINE__ argument into an
 * @line token of the log template and passes nothing (log_compressed
 * df_srv.c.o +0x34a: li a2,0; li a1,717; li a0,2;
 * ble_mesh_lib_compressed_out). MESH_LINE(n) is the argument, MESH_LINE_FMT(n)
 * its conversion: under BLE_MESH_LOG_COMPRESSED the number is part of the text
 * and no argument is passed. */
#ifdef BLE_MESH_LOG_COMPRESSED
#define MESH_LINE_FMT(n) #n
#define MESH_LINE(n)
#else
#define MESH_LINE_FMT(n) "%d"
#define MESH_LINE(n) , n
#endif

static uint32_t load_u32(const uint8_t *p)
{
    uint32_t v;
    memcpy(&v, p, sizeof(v));
    return v;
}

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

static void store_ptr(uint8_t *p, void *v)
{
    memcpy(p, &v, sizeof(v));
}

static void *load_ptr(const uint8_t *p)
{
    void *v;
    memcpy(&v, p, sizeof(v));
    return v;
}

void forwarding_table_add(void *model, void *ctx, struct net_buf_simple *buf)
{
    uint8_t filter[10] = { 0 };
    uint8_t orig_uar[8] = { 0 };
    uint8_t dst_uar[4] = { 0 };
    uint16_t raw0 = bt_mesh_ext_buf_simple_pull_le16(buf);
    uint32_t unicast_dst;
    uint32_t backward_valid;
    uint16_t net_idx;
    uint16_t orig_start;
    uint8_t orig_selem;
    uint16_t dst;
    uint8_t dst_selem = 0;
    uint16_t bearer_orig;
    uint16_t bearer_dst;
    void *sub;
    uint8_t *entry;
    bool check_bearer_2 = true;

    if ((raw0 & 0x3000U) != 0U) {
        bt_mesh_lib_log_error("Prohibited field");
        return;
    }

    unicast_dst = (raw0 >> 14) & 1U;
    backward_valid = (raw0 >> 15) & 1U;
    if (unicast_dst == 0U && backward_valid != 0U) {
        bt_mesh_lib_log_error("Invalid Backward_Path_Validated_Flag 1");
        return;
    }

    net_idx = raw0 & 0x0fffU;

    bt_mesh_pull_uar_le(buf, orig_uar);
    if (!bt_mesh_uar_valid(orig_uar)) {
        bt_mesh_lib_log_error("Invalid Path Origin Unicast Addr Range (0x%04x, %d)", load_u16(orig_uar) >> 1, orig_uar[2]);
        return;
    }

    orig_start = bt_mesh_uar_range_start(orig_uar);
    orig_selem = bt_mesh_uar_selem_count(orig_uar);

    if (unicast_dst == 0U) {
        if (buf->len != 6U) {
            bt_mesh_lib_log_error("Invalid Forwarding Table Add (left len %d)", buf->len);
            return;
        }
        dst = bt_mesh_ext_buf_simple_pull_le16(buf);
        if ((uint16_t)(dst - 0x8000U) > 0x7ffdU || (uint16_t)(dst + 256U) < 252U) {
            bt_mesh_lib_log_error("Invalid multicast dst 0x%04x", dst);
            return;
        }
    } else {
        uint16_t raw_sz = bt_mesh_raw_uar_size_le(buf->data);
        if (buf->len != (uint16_t)(raw_sz + 4U)) {
            bt_mesh_lib_log_error("Invalid Forwarding Table Add (left len %d)", buf->len);
            return;
        }
        bt_mesh_pull_uar_le(buf, dst_uar);
        if (!bt_mesh_uar_valid(dst_uar)) {
            bt_mesh_lib_log_error("Invalid Path Target Unicast Addr Range (0x%04x, %d)", load_u16(dst_uar) >> 1, dst_uar[2]);
            return;
        }
        dst = bt_mesh_uar_range_start(dst_uar);
        dst_selem = bt_mesh_uar_selem_count(dst_uar);
        if (bt_mesh_uar_overlap(orig_uar, dst_uar)) {
            bt_mesh_lib_log_error("Path Origin (0x%04x, %d) overlaps with Path Target (0x%04x, %d)",
                                  load_u16(orig_uar) >> 1, orig_uar[2], load_u16(dst_uar) >> 1, dst_uar[2]);
            return;
        }
    }

    bearer_orig = bt_mesh_ext_buf_simple_pull_le16(buf);
    bearer_dst = bt_mesh_ext_buf_simple_pull_le16(buf);
    if (bearer_orig >= 3U || bearer_dst >= 3U) {
        bt_mesh_lib_log_error("Invalid bearer, bearer toward path origin 0x%04x, bearer toward path target 0x%04x", bearer_orig, bearer_dst);
        send_forwarding_table_status(model, ctx, 21U, net_idx, orig_start, dst);
        return;
    }

    sub = bt_mesh_ext_subnet_get(net_idx);
    if (sub == NULL) {
        send_forwarding_table_status(model, ctx, 4U, net_idx, orig_start, dst);
        return;
    }

    if ((load_u32(bt_mesh_ext_config_get()) & 0x80U) != 0U) {
        uint32_t (*fn376)(void *);
        memcpy(&fn376, bt_mesh_ext_funcs_get() + 376, sizeof(fn376));
        if (fn376(sub) != 0U) {
            check_bearer_2 = false;
        }
    }

    if (check_bearer_2 && (bearer_orig == 2U || bearer_dst == 2U)) {
        bt_mesh_lib_log_warn("InvBr:" MESH_LINE_FMT(886) MESH_LINE(886));
        bt_mesh_lib_log_error("Invalid bearer, bearer toward path origin 0x%04x, bearer toward path target 0x%04x", bearer_orig, bearer_dst);
        send_forwarding_table_status(model, ctx, 21U, net_idx, orig_start, dst);
        return;
    }

    if (unicast_dst == 0U) {
        bool mcast = multicast_dst_subscribed(sub, dst);
        bool orig_local = false;

        if (bearer_orig == 0U && mcast) {
            bt_mesh_lib_log_warn("InvBr:" MESH_LINE_FMT(897) MESH_LINE(897));
            bt_mesh_lib_log_error("Invalid bearer, bearer toward path origin 0x%04x, bearer toward path target 0x%04x", 0, bearer_dst);
            send_forwarding_table_status(model, ctx, 21U, net_idx, orig_start, dst);
            return;
        }

        if ((int32_t)orig_start < (int32_t)(bt_mesh_ext_primary_addr() + bt_mesh_ext_elem_count())) {
            if ((int32_t)(orig_start + orig_selem) >= (int32_t)bt_mesh_ext_primary_addr()) {
                orig_local = true;
            }
        }

        if (!orig_local && !multicast_dst_subscribed(sub, dst) &&
            (bearer_dst == 0U || bearer_orig == 0U)) {
            bt_mesh_lib_log_warn("InvBr:" MESH_LINE_FMT(912) MESH_LINE(912));
            bt_mesh_lib_log_error("Invalid bearer, bearer toward path origin 0x%04x, bearer toward path target 0x%04x", bearer_orig, bearer_dst);
            send_forwarding_table_status(model, ctx, 21U, net_idx, orig_start, dst);
            return;
        }

        if ((int32_t)orig_start < (int32_t)(bt_mesh_ext_primary_addr() + bt_mesh_ext_elem_count()) &&
            (int32_t)(orig_start + orig_selem) >= (int32_t)bt_mesh_ext_primary_addr() &&
            (bearer_orig != 0U || bearer_dst == 0U)) {
            bt_mesh_lib_log_warn("InvBr:" MESH_LINE_FMT(924) MESH_LINE(924));
            bt_mesh_lib_log_error("Invalid bearer, bearer toward path origin 0x%04x, bearer toward path target 0x%04x", bearer_orig, bearer_dst);
            send_forwarding_table_status(model, ctx, 21U, net_idx, orig_start, dst);
            return;
        }

        store_u16(filter, 293U);
        store_u16(filter + 2, orig_start);
        filter[4] = orig_selem;
        store_u16(filter + 6, dst);
    } else {
        bool orig_local = false;

        if ((int32_t)orig_start < (int32_t)(bt_mesh_ext_primary_addr() + bt_mesh_ext_elem_count()) &&
            (int32_t)(orig_start + orig_selem) >= (int32_t)bt_mesh_ext_primary_addr() &&
            (bearer_orig != 0U || bearer_dst == 0U)) {
            bt_mesh_lib_log_warn("InvBr:" MESH_LINE_FMT(924) MESH_LINE(924));
            bt_mesh_lib_log_error("Invalid bearer, bearer toward path origin 0x%04x, bearer toward path target 0x%04x", bearer_orig, bearer_dst);
            send_forwarding_table_status(model, ctx, 21U, net_idx, orig_start, dst);
            return;
        }

        if ((int32_t)dst < (int32_t)(bt_mesh_ext_primary_addr() + bt_mesh_ext_elem_count()) &&
            (int32_t)(dst + dst_selem) >= (int32_t)bt_mesh_ext_primary_addr() &&
            (bearer_orig == 0U || bearer_dst != 0U)) {
            bt_mesh_lib_log_warn("InvBr:" MESH_LINE_FMT(936) MESH_LINE(936));
            bt_mesh_lib_log_error("Invalid bearer, bearer toward path origin 0x%04x, bearer toward path target 0x%04x", bearer_orig, bearer_dst);
            send_forwarding_table_status(model, ctx, 21U, net_idx, orig_start, dst);
            return;
        }

        if ((int32_t)orig_start < (int32_t)(bt_mesh_ext_primary_addr() + bt_mesh_ext_elem_count())) {
            if ((int32_t)(orig_start + orig_selem) >= (int32_t)bt_mesh_ext_primary_addr()) {
                orig_local = true;
            }
        }

        if (!orig_local) {
            bool dst_local = false;
            if ((int32_t)dst < (int32_t)(bt_mesh_ext_primary_addr() + bt_mesh_ext_elem_count())) {
                if ((int32_t)(dst + dst_selem) >= (int32_t)bt_mesh_ext_primary_addr()) {
                    dst_local = true;
                }
            }
            if (!dst_local && (bearer_orig == 0U || bearer_dst == 0U)) {
                bt_mesh_lib_log_warn("InvBr:" MESH_LINE_FMT(949) MESH_LINE(949));
                bt_mesh_lib_log_error("Invalid bearer, bearer toward path origin 0x%04x, bearer toward path target 0x%04x", bearer_orig, bearer_dst);
                send_forwarding_table_status(model, ctx, 21U, net_idx, orig_start, dst);
                return;
            }
        }

        store_u16(filter, 277U);
        store_u16(filter + 2, orig_start);
        filter[4] = orig_selem;
        store_u16(filter + 6, dst);
        filter[8] = dst_selem;
    }

    entry = (uint8_t *)find_path_entry(sub, filter);
    if (entry != NULL) {
        update_forwarding_table_update_id(sub);
        bt_mesh_lib_log_info("UpdFwBwv:%02x:Bto:%02x:Btt:%02x", backward_valid, bearer_orig, bearer_dst);
        store_u16(entry + 52, bearer_orig);
        store_u16(entry + 54, bearer_dst);
        entry[16] = (uint8_t)((entry[16] & ~2U) | ((backward_valid & 1U) << 1));
        send_forwarding_table_status(model, ctx, 0U, net_idx, orig_start, dst);
        return;
    }

    {
        uint16_t cnt_fixed = bt_mesh_get_forwarding_table_entry_cnt(sub, 1U);
        uint16_t cnt_nonfixed = bt_mesh_get_forwarding_table_entry_cnt(sub, 0U);
        int32_t total_cnt = (int32_t)(cnt_fixed + cnt_nonfixed);
        uint16_t (*fn508)(void *);
        void *dep_mutex;
        void *(*fn536)(void *);
        uint8_t **(*fn540)(void *);
        uint8_t **list;
        uint8_t *tail;

        memcpy(&fn508, bt_mesh_ext_funcs_get() + 508, sizeof(fn508));
        if (total_cnt >= (int32_t)fn508(sub)) {
            bt_mesh_lib_log_error("Forwarding table is full");
            bt_mesh_lib_log_error("Failed to add fixed path entry, path origin 0x%04x, path target 0x%04x", orig_start, dst);
            send_forwarding_table_status(model, ctx, 5U, net_idx, orig_start, dst);
            return;
        }

        entry = (uint8_t *)bt_mesh_ext_calloc(68U);
        if (entry == NULL) {
            bt_mesh_lib_log_error("%s, Out of memory", "add_fixed_path_entry");
            bt_mesh_lib_log_error("Failed to add fixed path entry, path origin 0x%04x, path target 0x%04x", orig_start, dst);
            send_forwarding_table_status(model, ctx, 5U, net_idx, orig_start, dst);
            return;
        }

        dep_mutex = bt_mesh_ext_calloc(bt_mesh_ext_config_get()[43]);
        store_ptr(entry + 20, dep_mutex);
        if (dep_mutex == NULL) {
            bt_mesh_ext_free(entry);
            bt_mesh_lib_log_error("%s, Out of memory", "add_fixed_path_entry");
            bt_mesh_lib_log_error("Failed to add fixed path entry, path origin 0x%04x, path target 0x%04x", orig_start, dst);
            send_forwarding_table_status(model, ctx, 5U, net_idx, orig_start, dst);
            return;
        }

        bt_mesh_ext_mutex_create(dep_mutex);
        store_ptr(entry + 28, NULL);
        store_ptr(entry + 32, NULL);
        store_ptr(entry + 40, NULL);
        store_ptr(entry + 44, NULL);

        update_forwarding_table_update_id(sub);

        store_ptr(entry + 4, sub);
        store_u16(entry + 24, orig_start);
        entry[26] = orig_selem;
        store_u16(entry + 36, dst);
        entry[38] = (unicast_dst != 0U) ? dst_selem : 0U;
        entry[16] = (uint8_t)((entry[16] & ~7U) | ((backward_valid & 1U) << 1) | 1U);
        store_u16(entry + 52, bearer_orig);
        store_u16(entry + 54, bearer_dst);
        entry[49] = 0U;
        entry[50] = 1U;

        memcpy(&fn536, bt_mesh_ext_funcs_get() + 536, sizeof(fn536));
        bt_mesh_ext_r_mutex_lock(fn536(sub));

        memcpy(&fn540, bt_mesh_ext_funcs_get() + 540, sizeof(fn540));
        list = fn540(sub);
        tail = list[1];
        store_ptr(entry, NULL);
        if (tail == NULL) {
            list[1] = entry;
            list[0] = entry;
        } else {
            store_ptr(tail, entry);
            list[1] = entry;
        }

        memcpy(&fn536, bt_mesh_ext_funcs_get() + 536, sizeof(fn536));
        bt_mesh_ext_r_mutex_unlock(fn536(sub));

        bt_mesh_lib_log_info("FixedPathAdded:Src:%04x:Br:%02x:Dst:%04x:Br:%02x:Bwv:%02x", orig_start, load_u16(entry + 52), dst, load_u16(entry + 54),
                             (load_u32(entry + 16) >> 1) & 1U);
        send_forwarding_table_status(model, ctx, 0U, net_idx, orig_start, dst);
    }
}
