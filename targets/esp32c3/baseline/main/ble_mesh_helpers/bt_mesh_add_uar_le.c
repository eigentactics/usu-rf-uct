/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

struct net_buf_simple;

extern uint8_t *bt_mesh_ext_buf_simple_add(struct net_buf_simple *buf,
                                           size_t len);

/* Model the RV32 ABI directly: the original leaves this call's a0 intact. */
extern uintptr_t bt_mesh_ext_put_le16(uint16_t value, uint8_t *dst);

static inline uint16_t uar_load_le16(const unsigned char *src)
{
    uint16_t value;
    memcpy(&value, src, sizeof value);
    return value;
}

uintptr_t bt_mesh_add_uar_le(struct net_buf_simple *buf, const void *uar)
{
    const unsigned char *src = uar;
    size_t len = 2u + (uar_load_le16(src) & 1u);
    uint8_t *dst = bt_mesh_ext_buf_simple_add(buf, len);
    uintptr_t result = bt_mesh_ext_put_le16(uar_load_le16(src), dst);

    if (uar_load_le16(src) & 1u)
        dst[2] = src[2];

    return result;
}
