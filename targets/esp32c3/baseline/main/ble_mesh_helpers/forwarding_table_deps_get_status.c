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

struct forwarding_table_deps_get_status_payload {
    uint8_t status;
    uint8_t pad1;
    uint16_t net_idx_flags;
    uint16_t start_index;
    uint16_t path_origin;
    uint16_t path_dst;
    uint8_t dep_update_id_present;
    uint8_t pad11;
    uint16_t dep_update_id;
    uint8_t dep_origin_list_size;
    uint8_t dep_target_list_size;
    struct df_uar *dep_origin_list;
    struct df_uar *dep_target_list;
};

_Static_assert(sizeof(struct df_uar) == 4, "uar size");
_Static_assert(sizeof(struct forwarding_table_deps_get_status_payload) == 24, "payload size");
_Static_assert(offsetof(struct forwarding_table_deps_get_status_payload, dep_origin_list) == 16, "orig offset");
_Static_assert(offsetof(struct forwarding_table_deps_get_status_payload, dep_target_list) == 20, "targ offset");

extern uint8_t bt_mesh_ext_buf_simple_pull_u8(struct net_buf_simple *buf);
extern uint16_t bt_mesh_ext_buf_simple_pull_le16(struct net_buf_simple *buf);
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_ext_free(void *ptr);
extern uint32_t bt_mesh_raw_uar_size_le(const void *data);
extern void bt_mesh_pull_uar_le(struct net_buf_simple *buf, struct df_uar *uar);
extern int bt_mesh_uar_valid(const struct df_uar *uar);
extern void df_client_recv(void *model, void *ctx, const void *data, size_t len);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

void forwarding_table_deps_get_status(void *model, void *ctx, struct net_buf_simple *buf)
{
    _Alignas(4) struct forwarding_table_deps_get_status_payload status = {0};

    status.status = bt_mesh_ext_buf_simple_pull_u8(buf);

    uint16_t raw = bt_mesh_ext_buf_simple_pull_le16(buf);
    status.net_idx_flags = (uint16_t)((status.net_idx_flags & ~0x3fffu) | (raw & 0x3fffu));
    if ((status.net_idx_flags & 0x3000u) == 0u) {
        bt_mesh_lib_log_warn("Invalid dependents list mask 0");
        return;
    }
    status.net_idx_flags = (uint16_t)((status.net_idx_flags & ~0x4000u) | (raw & 0x4000u));

    status.start_index = bt_mesh_ext_buf_simple_pull_le16(buf);

    status.path_origin = bt_mesh_ext_buf_simple_pull_le16(buf);
    if ((int16_t)status.path_origin <= 0) {
        bt_mesh_lib_log_warn("Invalid Path Origin 0x%04x", status.path_origin);
        return;
    }

    status.path_dst = bt_mesh_ext_buf_simple_pull_le16(buf);
    if (status.path_dst == 0u) {
        bt_mesh_lib_log_warn("Invalid Destination 0");
        return;
    }
    if ((int16_t)status.path_dst <= 0 && ((status.net_idx_flags >> 12) & 3u) > 1u) {
        bt_mesh_lib_log_warn("Multicast dst with dep_list_mask bit 1 set");
        return;
    }

    if (status.status == 0u || status.status == 20u) {
        if (buf->len <= 1u) {
            bt_mesh_lib_log_warn("Invalid Forward Table Dependents Get Status (len %d)", buf->len);
            return;
        }
        status.dep_update_id = bt_mesh_ext_buf_simple_pull_le16(buf);
        status.dep_update_id_present = 1u;

        if (status.status != 0u) {
            if (buf->len != 0u) {
                bt_mesh_lib_log_warn("Invalid Forward Table Dependents Get Status (len %d)", buf->len);
                return;
            }
            goto recv;
        }

        if (buf->len <= 1u) {
            bt_mesh_lib_log_warn("Invalid Forward Table Dependents Get Status (len %d)", buf->len);
            return;
        }

        status.dep_origin_list_size = bt_mesh_ext_buf_simple_pull_u8(buf);
        if ((status.net_idx_flags & 0x1000u) == 0u && status.dep_origin_list_size != 0u) {
            bt_mesh_lib_log_warn("Invalid Dependent Origin UAR list size %d", status.dep_origin_list_size);
            return;
        }

        status.dep_target_list_size = bt_mesh_ext_buf_simple_pull_u8(buf);
        if (((status.net_idx_flags >> 12) & 3u) < 2u && status.dep_target_list_size != 0u) {
            bt_mesh_lib_log_warn("Invalid Dependent Target UAR list size %d", status.dep_target_list_size);
            return;
        }

        if ((int)buf->len < (int)((status.dep_origin_list_size + status.dep_target_list_size) << 1)) {
            bt_mesh_lib_log_warn("Invalid Forward Table Dependents Get Status (len %d)", buf->len);
            return;
        }

        if (status.dep_origin_list_size != 0u) {
            status.dep_origin_list = bt_mesh_ext_calloc((size_t)status.dep_origin_list_size * 4u);
            if (status.dep_origin_list == NULL) {
                bt_mesh_lib_log_error("%s, Out of memory", __func__);
                return;
            }

            for (uint32_t i = 0; i < status.dep_origin_list_size; i++) {
                if (buf->len < bt_mesh_raw_uar_size_le(buf->data)) {
                    bt_mesh_lib_log_warn("Invalid Dependent Origin Unicast Addr Range list (len %d)", buf->len);
                    goto free_out;
                }
                bt_mesh_pull_uar_le(buf, &status.dep_origin_list[i]);
                if (!bt_mesh_uar_valid(&status.dep_origin_list[i])) {
                    bt_mesh_lib_log_warn("Invalid Dependent Origin Unicast Addr Range (0x%04x, %d)", status.dep_origin_list[i].range_start >> 1,
                                         status.dep_origin_list[i].range_length);
                    goto free_out;
                }
            }
        }

        if (status.dep_target_list_size != 0u) {
            status.dep_target_list = bt_mesh_ext_calloc((size_t)status.dep_target_list_size * 4u);
            if (status.dep_target_list == NULL) {
                bt_mesh_lib_log_error("%s, Out of memory", __func__);
                goto free_out;
            }

            for (uint32_t i = 0; i < status.dep_target_list_size; i++) {
                if (buf->len < bt_mesh_raw_uar_size_le(buf->data)) {
                    bt_mesh_lib_log_warn("Invalid Dependent Target Unicast Addr Range list (len %d)", buf->len);
                    goto free_out;
                }
                bt_mesh_pull_uar_le(buf, &status.dep_target_list[i]);
                if (!bt_mesh_uar_valid(&status.dep_target_list[i])) {
                    bt_mesh_lib_log_warn("Invalid Dependent Target Unicast Addr Range (0x%04x, %d)", status.dep_target_list[i].range_start >> 1,
                                         status.dep_target_list[i].range_length);
                    goto free_out;
                }
            }
        }
    } else {
        status.dep_update_id_present = 0u;
        if (buf->len != 0u) {
            bt_mesh_lib_log_warn("Invalid Forward Table Dependents Get Status (len %d)", buf->len);
            return;
        }
    }

recv:
    df_client_recv(model, ctx, &status, sizeof(status));

free_out:
    bt_mesh_ext_free(status.dep_origin_list);
    bt_mesh_ext_free(status.dep_target_list);
}
