/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

struct net_buf_simple;

extern void *bt_mesh_ext_buf_simple_pull_mem(struct net_buf_simple *buf,
                                            size_t len);

typedef uint16_t uar_halfword __attribute__((__may_alias__));

void *bt_mesh_pull_uar_be(struct net_buf_simple *buf, void *uar)
{
    const unsigned char *head;
    memcpy(&head, buf, sizeof head);

    size_t len = 2u + ((unsigned int)head[0] >> 7);
    void *pulled = bt_mesh_ext_buf_simple_pull_mem(buf, len);

    const volatile unsigned char *src = pulled;
    volatile unsigned char *dst = uar;
    volatile uar_halfword *field = uar;

    uint16_t old = *field;
    unsigned int high = src[0];
    *field = (uint16_t)((old & 0xfffeu) | (high >> 7));

    high = src[0];
    unsigned int low = src[1];
    unsigned int flag = *field & 1u;
    uint16_t value = (uint16_t)((((high & 0x7fu) << 8) | low) << 1);
    value = (uint16_t)(value | flag);
    *field = value;

    if (value & 1u)
        dst[2] = src[2];

    return pulled;
}
