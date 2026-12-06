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
extern void bt_mesh_ext_r_mutex_lock(void *mutex);
extern void bt_mesh_ext_r_mutex_unlock(void *mutex);
extern bool path_origin_match(const void *entry, const uint8_t *filter);
extern bool path_dst_match(const void *entry, const uint8_t *filter);
extern struct net_buf_simple *bt_mesh_ext_alloc_buf(uint16_t len);
extern void bt_mesh_ext_free_buf(struct net_buf_simple *buf);
extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg, uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *buf, uint8_t val);
extern void bt_mesh_ext_buf_simple_add_le16(struct net_buf_simple *buf, uint16_t val);
extern uint16_t bt_mesh_ext_primary_addr(void);
extern uint16_t get_dependent_node_list_size(void *entry, uint8_t is_origin);
extern int32_t bt_mesh_timer_remaining_get(void *timer);
extern void bt_mesh_add_uar_le(struct net_buf_simple *buf, const void *uar);
extern int bt_mesh_ext_model_send(void *model, void *ctx, struct net_buf_simple *msg,
                                  const void *cb, void *cb_data);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern void bt_mesh_lib_log_debug(const char *fmt, ...);

static uint16_t load_u16(const uint8_t *p)
{
    uint16_t v;
    memcpy(&v, p, sizeof(v));
    return v;
}

static int16_t load_s16(const uint8_t *p)
{
    int16_t v;
    memcpy(&v, p, sizeof(v));
    return v;
}

static uint32_t load_u32(const uint8_t *p)
{
    uint32_t v;
    memcpy(&v, p, sizeof(v));
    return v;
}

static void *load_ptr(const uint8_t *p)
{
    void *v;
    memcpy(&v, p, sizeof(v));
    return v;
}

static void store_u16(uint8_t *p, uint16_t v)
{
    memcpy(p, &v, sizeof(v));
}

void forwarding_table_entries_get(void *model, void *ctx, struct net_buf_simple *buf)
{
    uint8_t filter[10] = { 0 };
    uint16_t raw0 = bt_mesh_ext_buf_simple_pull_le16(buf);
    uint16_t top4 = (uint16_t)((uint32_t)(raw0 << 4) >> 16);
    uint16_t path_match = top4 & 3U;
    uint16_t start_index;
    uint16_t path_origin = 0;
    uint16_t dst = 0;
    uint16_t net_idx;
    void *sub;
    uint8_t status = 0;
    uint16_t matched_cnt = 0;
    uint16_t alloc_len = 17U;
    struct net_buf_simple *msg;

    if (path_match == 0U) {
        bt_mesh_lib_log_error("Invalid filter mask 0x%02x", path_match);
        return;
    }

    start_index = bt_mesh_ext_buf_simple_pull_le16(buf);

    if ((top4 & 4U) != 0U) {
        if (buf->len <= 1U) {
            bt_mesh_lib_log_error("Invalid Forward Table Entries Get (len %d)", buf->len);
            return;
        }
        path_origin = bt_mesh_ext_buf_simple_pull_le16(buf);
        if ((int16_t)path_origin <= 0) {
            bt_mesh_lib_log_error("Invalid Path Origin 0x%04x", path_origin);
            return;
        }
    }

    if ((top4 & 8U) != 0U) {
        if (buf->len <= 1U) {
            bt_mesh_lib_log_error("Invalid Forward Table Entries Get (len %d)", buf->len);
            return;
        }
        dst = bt_mesh_ext_buf_simple_pull_le16(buf);
        if ((uint16_t)(dst - 1U) > 0xfffcU || dst == 0xfffbU) {
            bt_mesh_lib_log_error("Invalid Destination 0x%04x", dst);
            return;
        }
        if (path_origin != 0U && path_origin == dst) {
            bt_mesh_lib_log_error("Path Origin equals to Destination (addr 0x%04x)", path_origin);
            return;
        }
    }

    net_idx = raw0 & 0x0fffU;
    sub = bt_mesh_ext_subnet_get(net_idx);
    if (sub == NULL) {
        status = 4U;
        alloc_len = 17U;
        goto alloc_and_send;
    }

    if (buf->len == 2U) {
        uint16_t update_id = bt_mesh_ext_buf_simple_pull_le16(buf);
        uint16_t (*fn524)(void *);
        memcpy(&fn524, bt_mesh_ext_funcs_get() + 524, sizeof(fn524));
        if (fn524(sub) != update_id) {
            status = 20U;
            alloc_len = 17U;
            goto alloc_and_send;
        }
    }

    if (path_match == 1U) {
        filter[0] = 1U;
        filter[1] = 1U;
    } else if (path_match == 2U) {
        filter[0] = 1U;
        filter[1] = 0U;
    } else {
        filter[0] = 0U;
    }

    if ((top4 & 4U) != 0U) {
        filter[0] |= 2U;
        store_u16(filter + 2, path_origin);
    }
    if ((top4 & 8U) != 0U) {
        filter[0] |= 8U;
        store_u16(filter + 6, dst);
    }

    {
        void *(*fn536)(void *);
        uint8_t **(*fn540)(void *);
        uint8_t *entry;

        memcpy(&fn536, bt_mesh_ext_funcs_get() + 536, sizeof(fn536));
        bt_mesh_ext_r_mutex_lock(fn536(sub));

        memcpy(&fn540, bt_mesh_ext_funcs_get() + 540, sizeof(fn540));
        entry = *fn540(sub);

        while (entry != NULL) {
            if ((filter[0] & 1U) == 0U || (load_u32(entry + 16) & 1U) == filter[1]) {
                if (path_origin_match(entry, filter)) {
                    matched_cnt = (uint16_t)(matched_cnt + path_dst_match(entry, filter));
                }
            }
            entry = (uint8_t *)load_ptr(entry);
        }

        memcpy(&fn536, bt_mesh_ext_funcs_get() + 536, sizeof(fn536));
        bt_mesh_ext_r_mutex_unlock(fn536(sub));
    }

    bt_mesh_lib_log_debug("FndBim:%02x:Fixed:%02x:Src:%04x:Dst:%04x:Cnt:%d", filter[0], filter[1], path_origin, dst, matched_cnt);

    if (matched_cnt == 0U) {
        alloc_len = 17U;
    } else if (start_index >= matched_cnt) {
        bt_mesh_lib_log_warn("Too large start index %d, path entry count %d", start_index, matched_cnt);
        alloc_len = 17U;
    } else {
        alloc_len = (uint16_t)((matched_cnt - start_index) * 22U + 17U);
    }

alloc_and_send:
    msg = bt_mesh_ext_alloc_buf(alloc_len);
    if (msg == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return;
    }

    bt_mesh_ext_model_msg_init(msg, 0x808fU);
    bt_mesh_ext_buf_simple_add_u8(msg, status);
    bt_mesh_ext_buf_simple_add_le16(msg, raw0);
    bt_mesh_ext_buf_simple_add_le16(msg, start_index);

    if (path_origin != 0U) {
        bt_mesh_ext_buf_simple_add_le16(msg, path_origin);
    }
    if (dst != 0U) {
        bt_mesh_ext_buf_simple_add_le16(msg, dst);
    }

    if (status == 0U || status == 20U) {
        uint16_t (*fn524)(void *);
        memcpy(&fn524, bt_mesh_ext_funcs_get() + 524, sizeof(fn524));
        bt_mesh_ext_buf_simple_add_le16(msg, fn524(sub));

        if (status == 0U && start_index < matched_cnt) {
            void *(*fn536)(void *);
            uint8_t **(*fn540)(void *);
            uint8_t *entry;
            uint16_t skip = 0;

            memcpy(&fn536, bt_mesh_ext_funcs_get() + 536, sizeof(fn536));
            bt_mesh_ext_r_mutex_lock(fn536(sub));

            memcpy(&fn540, bt_mesh_ext_funcs_get() + 540, sizeof(fn540));
            entry = *fn540(sub);

            while (entry != NULL) {
                if ((filter[0] & 1U) != 0U && (load_u32(entry + 16) & 1U) != filter[1]) {
                    entry = (uint8_t *)load_ptr(entry);
                    continue;
                }
                if (!path_origin_match(entry, filter) || !path_dst_match(entry, filter)) {
                    entry = (uint8_t *)load_ptr(entry);
                    continue;
                }
                if (skip < start_index) {
                    skip++;
                    entry = (uint8_t *)load_ptr(entry);
                    continue;
                }

                {
                    uint32_t e_flags = load_u32(entry + 16);
                    int16_t e_dst_s = load_s16(entry + 36);
                    uint16_t hdr = (uint16_t)((e_flags & 1U) | ((e_flags & 2U) << 1));
                    uint16_t dep_orig_sz;
                    uint16_t dep_targ_sz = 0;
                    uint8_t uar_buf[4];

                    if (e_dst_s > 0) {
                        hdr |= 2U;
                    }
                    if (load_u16(entry + 24) != bt_mesh_ext_primary_addr()) {
                        hdr |= 8U;
                    }
                    if (load_u16(entry + 36) != bt_mesh_ext_primary_addr()) {
                        hdr |= 16U;
                    }

                    dep_orig_sz = get_dependent_node_list_size(entry, 1U);
                    if ((uint16_t)(dep_orig_sz - 1U) <= 254U) {
                        hdr |= 32U;
                    } else if (dep_orig_sz > 255U) {
                        hdr |= 64U;
                    }

                    if ((hdr & 2U) != 0U) {
                        dep_targ_sz = get_dependent_node_list_size(entry, 0U);
                        if ((uint16_t)(dep_targ_sz - 1U) <= 254U) {
                            hdr |= 128U;
                        } else if (dep_targ_sz > 255U) {
                            hdr |= 256U;
                        }
                    }

                    bt_mesh_lib_log_debug("GenFtdEntryHdr:%04x", hdr);
                    bt_mesh_ext_buf_simple_add_le16(msg, hdr);

                    if ((entry[16] & 1U) == 0U) {
                        int32_t rem_ms;
                        bt_mesh_ext_buf_simple_add_u8(msg, entry[50]);
                        rem_ms = bt_mesh_timer_remaining_get(load_ptr(entry + 56));
                        bt_mesh_ext_buf_simple_add_le16(msg, (uint16_t)(rem_ms / 60000));
                        bt_mesh_ext_buf_simple_add_u8(msg, entry[48]);
                    }

                    {
                        uint8_t selem = entry[26];
                        uint16_t addr = load_u16(entry + 24);
                        store_u16(uar_buf, (uint16_t)((addr << 1) | (selem != 0U ? 1U : 0U)));
                        uar_buf[2] = (uint8_t)(selem + 1U);
                        bt_mesh_add_uar_le(msg, uar_buf);
                    }

                    {
                        uint8_t ind = (uint8_t)((hdr >> 5) & 3U);
                        if (ind == 1U) {
                            bt_mesh_ext_buf_simple_add_u8(msg, (uint8_t)dep_orig_sz);
                        } else if (ind == 2U) {
                            bt_mesh_ext_buf_simple_add_le16(msg, dep_orig_sz);
                        }
                    }

                    if ((hdr & 8U) != 0U) {
                        bt_mesh_ext_buf_simple_add_le16(msg, load_u16(entry + 52));
                    }

                    if ((hdr & 2U) != 0U) {
                        uint8_t selem = entry[38];
                        uint16_t addr = load_u16(entry + 36);
                        store_u16(uar_buf, (uint16_t)((addr << 1) | (selem != 0U ? 1U : 0U)));
                        uar_buf[2] = (uint8_t)(selem + 1U);
                        bt_mesh_add_uar_le(msg, uar_buf);
                    } else {
                        bt_mesh_ext_buf_simple_add_le16(msg, load_u16(entry + 36));
                    }

                    {
                        uint16_t ind = (uint16_t)(hdr >> 7);
                        if (ind == 1U) {
                            bt_mesh_ext_buf_simple_add_u8(msg, (uint8_t)dep_targ_sz);
                        } else if (ind == 2U) {
                            bt_mesh_ext_buf_simple_add_le16(msg, dep_targ_sz);
                        }
                    }

                    if ((hdr & 16U) != 0U) {
                        bt_mesh_ext_buf_simple_add_le16(msg, load_u16(entry + 54));
                    }
                }

                entry = (uint8_t *)load_ptr(entry);
            }

            memcpy(&fn536, bt_mesh_ext_funcs_get() + 536, sizeof(fn536));
            bt_mesh_ext_r_mutex_unlock(fn536(sub));
        }
    }

    if (bt_mesh_ext_model_send(model, ctx, msg, NULL, NULL) != 0) {
        bt_mesh_lib_log_error("Failed to send Forwarding Table Entries Status");
    }
    bt_mesh_ext_free_buf(msg);
}
