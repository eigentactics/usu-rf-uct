/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern void path_echo_interval_act(void *model, void *ctx, struct net_buf_simple *buf, uint32_t op);

void path_echo_interval_get(void *model, void *ctx, struct net_buf_simple *buf)
{
    if (buf->len != 2U) {
        bt_mesh_lib_log_warn("Invalid Path Echo Interval Get (len %d)", buf->len);
        return;
    }
    path_echo_interval_act(model, ctx, buf, 0x8096U);
}
