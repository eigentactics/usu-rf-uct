/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

struct df_uar {
    uint16_t range_start;
    uint8_t range_length;
    uint8_t pad;
};

struct forwarding_table_entry {
    uint16_t flags;
    uint8_t lane_counter;
    uint8_t pad3;
    uint16_t path_remaining_time;
    uint8_t forwarding_number;
    uint8_t pad7;
    struct df_uar origin;
    uint16_t dep_origin_list_cnt;
    uint16_t bearer_toward_path_origin;
    struct df_uar dst;
    uint16_t multicast_dst;
    uint16_t dep_target_list_cnt;
    uint16_t bearer_toward_path_dst;
};

struct forwarding_table_entries_status_payload {
    uint8_t status;
    uint8_t pad1;
    uint16_t net_idx_flags;
    uint16_t start_index;
    uint16_t path_origin;
    uint16_t path_dst;
    uint8_t update_id_present;
    uint8_t pad11;
    uint16_t update_id;
    uint8_t entry_list_cnt;
    uint8_t pad15;
    struct forwarding_table_entry *entry_list;
};

_Static_assert(sizeof(struct forwarding_table_entry) == 26, "entry size");
_Static_assert(offsetof(struct forwarding_table_entry, lane_counter) == 2, "lane_counter offset");
_Static_assert(offsetof(struct forwarding_table_entry, path_remaining_time) == 4, "path_rem offset");
_Static_assert(offsetof(struct forwarding_table_entry, forwarding_number) == 6, "fwd_num offset");
_Static_assert(offsetof(struct forwarding_table_entry, origin) == 8, "origin offset");
_Static_assert(offsetof(struct forwarding_table_entry, dep_origin_list_cnt) == 12, "dep_orig offset");
_Static_assert(offsetof(struct forwarding_table_entry, bearer_toward_path_origin) == 14, "bearer_orig offset");
_Static_assert(offsetof(struct forwarding_table_entry, dst) == 16, "dst offset");
_Static_assert(offsetof(struct forwarding_table_entry, multicast_dst) == 20, "mcast offset");
_Static_assert(offsetof(struct forwarding_table_entry, dep_target_list_cnt) == 22, "dep_targ offset");
_Static_assert(offsetof(struct forwarding_table_entry, bearer_toward_path_dst) == 24, "bearer_dst offset");
_Static_assert(sizeof(struct forwarding_table_entries_status_payload) == 20, "payload size");
_Static_assert(offsetof(struct forwarding_table_entries_status_payload, entry_list) == 16, "entry_list offset");

extern uint8_t bt_mesh_ext_buf_simple_pull_u8(struct net_buf_simple *buf);
extern uint16_t bt_mesh_ext_buf_simple_pull_le16(struct net_buf_simple *buf);
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_ext_free(void *ptr);
extern uint32_t bt_mesh_raw_uar_size_le(const void *data);
extern void bt_mesh_pull_uar_le(struct net_buf_simple *buf, struct df_uar *uar);
extern void df_client_recv(void *model, void *ctx, const void *data, size_t len);
extern const char *bt_hex(const void *buf, size_t len);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

void forwarding_table_entries_status(void *model, void *ctx, struct net_buf_simple *buf)
{
    _Alignas(4) struct forwarding_table_entries_status_payload status = {0};

    status.status = bt_mesh_ext_buf_simple_pull_u8(buf);

    uint16_t raw = bt_mesh_ext_buf_simple_pull_le16(buf);
    uint16_t filter_mask = (uint16_t)(raw >> 12);
    status.net_idx_flags = (uint16_t)((filter_mask << 12) | (raw & 0x0fffu));
    if ((filter_mask & 3u) == 0u) {
        bt_mesh_lib_log_warn("Invalid filter mask 0x%02x", filter_mask);
        return;
    }

    status.start_index = bt_mesh_ext_buf_simple_pull_le16(buf);

    if ((status.net_idx_flags & 0x4000u) != 0u) {
        if (buf->len <= 1u) {
            bt_mesh_lib_log_warn("Invalid Forward Table Entries Status (len %d)", buf->len);
            return;
        }
        status.path_origin = bt_mesh_ext_buf_simple_pull_le16(buf);
        if ((int16_t)status.path_origin <= 0) {
            bt_mesh_lib_log_warn("Invalid Path Origin 0x%04x", status.path_origin);
            return;
        }
    }

    if ((status.net_idx_flags & 0x8000u) != 0u) {
        if (buf->len <= 1u) {
            bt_mesh_lib_log_warn("Invalid Forward Table Entries Status (len %d)", buf->len);
            return;
        }
        status.path_dst = bt_mesh_ext_buf_simple_pull_le16(buf);
        if (status.path_dst == 0u) {
            bt_mesh_lib_log_warn("Invalid Destination 0x0000");
            return;
        }
    }

    uint8_t update_present = (status.status == 0u || status.status == 20u) ? 1u : 0u;
    if (update_present != 0u) {
        if (buf->len <= 1u) {
            bt_mesh_lib_log_warn("Invalid Forward Table Entries Status (len %d)", buf->len);
            return;
        }
        status.update_id = bt_mesh_ext_buf_simple_pull_le16(buf);
    }

    status.update_id_present = update_present;

    uint16_t rem = buf->len;
    if (rem == 0u) {
        goto recv;
    }

    if (rem <= 5u) {
        bt_mesh_lib_log_warn("Invalid Forwarding Table Entries Status (len %d)", rem);
        return;
    }

    uint8_t max_entries = (uint8_t)(rem / 6u);
    if ((rem % 6u) != 0u) {
        max_entries++;
    }

    status.entry_list = bt_mesh_ext_calloc((size_t)max_entries * sizeof(struct forwarding_table_entry));
    if (status.entry_list == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return;
    }

    for (uint32_t i = 0; i < max_entries; i++) {
        struct forwarding_table_entry *e = &status.entry_list[i];

        if (buf->len <= 1u) {
            bt_mesh_lib_log_error("Invalid path entry header:%s", bt_hex(buf->data, buf->len));
            goto free_out;
        }

        uint16_t hdr = bt_mesh_ext_buf_simple_pull_le16(buf);
        e->flags = (uint16_t)((e->flags & ~0x1ffu) | (hdr & 0x1ffu));

        if ((e->flags & 0x60u) == 0x60u || (e->flags & 0x180u) == 0x180u) {
            bt_mesh_lib_log_warn("Prohibited Dependent List Size Indicator 0b11");
            goto free_out;
        }
        if ((e->flags & 2u) == 0u && (e->flags & 0x180u) != 0u) {
            bt_mesh_lib_log_warn("Unexpected Dependent Target List Size Indicator 0x%02x", (hdr >> 7) & 3u);
            goto free_out;
        }

        if ((e->flags & 1u) != 0u) {
            if (buf->len <= 3u) {
                bt_mesh_lib_log_error("Invalid non-fixed path entry:%s", bt_hex(buf->data, buf->len));
                goto free_out;
            }
            e->lane_counter = bt_mesh_ext_buf_simple_pull_u8(buf);
            e->path_remaining_time = bt_mesh_ext_buf_simple_pull_le16(buf);
            e->forwarding_number = bt_mesh_ext_buf_simple_pull_u8(buf);
        }

        if (buf->len < bt_mesh_raw_uar_size_le(buf->data)) {
            bt_mesh_lib_log_error("Invalid Path Origin UAR:%s", bt_hex(buf->data, buf->len));
            goto free_out;
        }
        bt_mesh_pull_uar_le(buf, &e->origin);

        if ((e->flags & 0x60u) != 0u) {
            uint32_t need = (e->flags >> 5) & 3u;
            if (buf->len < need) {
                bt_mesh_lib_log_error("Invalid Dependent Origin List Size:%s", bt_hex(buf->data, buf->len));
                goto free_out;
            }
            if ((e->flags & 0x60u) == 0x20u) {
                e->dep_origin_list_cnt = bt_mesh_ext_buf_simple_pull_u8(buf);
            } else {
                e->dep_origin_list_cnt = bt_mesh_ext_buf_simple_pull_le16(buf);
            }
        }

        if ((e->flags & 8u) != 0u) {
            if (buf->len <= 1u) {
                bt_mesh_lib_log_error("Invalid Bearer Toward Path Origin:%s", bt_hex(buf->data, buf->len));
                goto free_out;
            }
            e->bearer_toward_path_origin = bt_mesh_ext_buf_simple_pull_le16(buf);
        }

        if ((e->flags & 2u) != 0u) {
            if (buf->len < bt_mesh_raw_uar_size_le(buf->data)) {
                bt_mesh_lib_log_error("Invalid Path Target UAR:%s", bt_hex(buf->data, buf->len));
                goto free_out;
            }
            bt_mesh_pull_uar_le(buf, &e->dst);

            if ((e->flags & 0x180u) != 0u) {
                uint32_t need = (e->flags >> 7) & 3u;
                if (buf->len < need) {
                    bt_mesh_lib_log_error("Invalid Dependent Target List Size:%s", bt_hex(buf->data, buf->len));
                    goto free_out;
                }
                if ((e->flags & 0x180u) == 0x80u) {
                    e->dep_target_list_cnt = bt_mesh_ext_buf_simple_pull_u8(buf);
                } else {
                    e->dep_target_list_cnt = bt_mesh_ext_buf_simple_pull_le16(buf);
                }
            }
        } else {
            if (buf->len <= 1u) {
                bt_mesh_lib_log_error("Invalid Multicast Destination:%s", bt_hex(buf->data, buf->len));
                goto free_out;
            }
            e->multicast_dst = bt_mesh_ext_buf_simple_pull_le16(buf);
        }

        if ((e->flags & 16u) != 0u) {
            if (buf->len <= 1u) {
                bt_mesh_lib_log_error("Invalid Bearer Toward Path Target:%s", bt_hex(buf->data, buf->len));
                goto free_out;
            }
            e->bearer_toward_path_dst = bt_mesh_ext_buf_simple_pull_le16(buf);
        }

        status.entry_list_cnt++;
    }

recv:
    df_client_recv(model, ctx, &status, sizeof(status));

free_out:
    bt_mesh_ext_free(status.entry_list);
}
