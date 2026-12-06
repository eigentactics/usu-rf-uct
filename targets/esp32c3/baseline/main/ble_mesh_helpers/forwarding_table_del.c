/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint16_t bt_mesh_ext_buf_simple_pull_le16(void *buf);
extern void *bt_mesh_ext_subnet_get(uint16_t net_idx);
extern const uint8_t *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_ext_r_mutex_lock(void *mutex);
extern void bt_mesh_ext_r_mutex_unlock(void *mutex);
extern bool path_origin_match(const void *entry, const uint8_t *filter);
extern bool path_dst_match(const void *entry, const uint8_t *filter);
extern void remove_forwarding_table_entry(void *entry);
extern void update_forwarding_table_update_id(void *sub);
extern void send_forwarding_table_status(void *model, void *ctx,
                                         uint8_t status, uint16_t net_idx,
                                         uint16_t path_origin, uint16_t dst);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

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

void forwarding_table_del(void *model, void *ctx, void *buf)
{
    uint8_t filter[10] = { 0 };
    uint16_t net_idx = bt_mesh_ext_buf_simple_pull_le16(buf);
    uint16_t path_origin;
    uint16_t dst;
    void *sub;
    void *(*fn536)(void *);
    uint8_t **(*fn540)(void *);
    uint8_t *entry;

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
        send_forwarding_table_status(model, ctx, 4U, net_idx, path_origin, dst);
        return;
    }

    filter[0] = 10U;
    store_u16(filter + 2, path_origin);
    store_u16(filter + 6, dst);

    memcpy(&fn536, bt_mesh_ext_funcs_get() + 536, sizeof(fn536));
    bt_mesh_ext_r_mutex_lock(fn536(sub));

    memcpy(&fn540, bt_mesh_ext_funcs_get() + 540, sizeof(fn540));
    entry = *fn540(sub);

    while (entry != NULL) {
        uint8_t *next = (uint8_t *)load_ptr(entry);
        if (path_origin_match(entry, filter) && path_dst_match(entry, filter)) {
            remove_forwarding_table_entry(entry);
            update_forwarding_table_update_id(sub);
        }
        entry = next;
    }

    memcpy(&fn536, bt_mesh_ext_funcs_get() + 536, sizeof(fn536));
    bt_mesh_ext_r_mutex_unlock(fn536(sub));

    send_forwarding_table_status(model, ctx, 0U, net_idx, path_origin, dst);
}
