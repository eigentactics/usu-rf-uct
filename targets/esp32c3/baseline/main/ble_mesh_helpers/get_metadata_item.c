/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct net_buf_simple;

extern void bt_mesh_ext_buf_simple_add_le16(struct net_buf_simple *buf,
                                           uint16_t value);
extern uint8_t *bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *buf,
                                            uint8_t value);
extern void *bt_mesh_ext_buf_simple_add_mem(struct net_buf_simple *buf,
                                          const void *data, size_t len);

static uint16_t load_le16(const unsigned char *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static const unsigned char *load_ptr32(const unsigned char *p)
{
    uint32_t address = (uint32_t)p[0]
                     | ((uint32_t)p[1] << 8)
                     | ((uint32_t)p[2] << 16)
                     | ((uint32_t)p[3] << 24);

    return (const unsigned char *)(uintptr_t)address;
}

void *get_metadata_item(struct net_buf_simple *buf, const void *item,
                        uint32_t include_first)
{
    const unsigned char *metadata = item;
    uint16_t value = load_le16(metadata);

    if (include_first != 0) {
        bt_mesh_ext_buf_simple_add_le16(buf, value);
        value = load_le16(metadata + 2);
    }

    bt_mesh_ext_buf_simple_add_le16(buf, value);

    /* The original leaves the last append helper's result in a0. */
    void *result = bt_mesh_ext_buf_simple_add_u8(buf, metadata[4]);

    for (unsigned int i = 0; i < metadata[4]; ++i) {
        const unsigned char *entry = load_ptr32(metadata + 8) + 8u * i;

        bt_mesh_ext_buf_simple_add_le16(buf, load_le16(entry));
        bt_mesh_ext_buf_simple_add_le16(buf, load_le16(entry + 2));

        uint16_t len = load_le16(entry);
        if (len != 0)
            result = bt_mesh_ext_buf_simple_add_mem(buf, load_ptr32(entry + 4),
                                                    len);
    }

    return result;
}
