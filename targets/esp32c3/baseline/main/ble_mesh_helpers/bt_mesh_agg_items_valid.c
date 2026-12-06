/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#pragma GCC push_options
#pragma GCC optimize("O2")
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

struct net_buf_simple {
    const uint8_t *data;
    uint16_t len;
};

extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);

bool bt_mesh_agg_items_valid(const struct net_buf_simple *buf, uint32_t check)
{
    uint16_t offset = 0;
    uint8_t count = 0;

    if (!buf || !buf->len) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return false;
    }

    while (offset < buf->len) {
        const uint8_t *p = buf->data + offset;
        uint8_t hdr = *p;
        uint16_t len = hdr >> 1;
        if (hdr & 1u) {
            uint16_t next2 = (uint16_t)(offset + 2u);
            if (next2 >= buf->len) {
                return false;
            }
            len |= (uint16_t)p[1] << 7;
            offset = (uint16_t)(next2 + len);
        } else {
            offset = (uint16_t)((offset + 1u) + len);
        }
        count++;
        if (offset > buf->len) {
            bt_mesh_lib_log_warn("TotalLenOf:%d:%d", offset, buf->len);
            return false;
        }
    }

    if (check & (uint32_t)(count < 2u)) {
        bt_mesh_lib_log_warn("Too small aggregator items count %d", count);
        return false;
    }

    bt_mesh_lib_log_info("ItmsCnt:%d", count);
    return true;
}
#pragma GCC pop_options
