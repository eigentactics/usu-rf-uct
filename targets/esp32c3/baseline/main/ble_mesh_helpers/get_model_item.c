/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

struct net_buf_simple;

extern uint8_t *bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *buf,
                                             uint8_t value);

static unsigned model_item_count(const unsigned char *model)
{
    uint32_t header;
    memcpy(&header, model, sizeof header);
    return (header >> 2) & 0x3fu;
}

uint8_t *get_model_item(struct net_buf_simple *buf, const void *model_data)
{
    const unsigned char *model = model_data;
    uint8_t *result = bt_mesh_ext_buf_simple_add_u8(buf, model[0]);

    if (model[0] & 1u)
        result = bt_mesh_ext_buf_simple_add_u8(buf, model[1]);

    for (unsigned i = 0; i < model_item_count(model); ++i) {
        unsigned flags = model[0];
        const unsigned char *items;
        memcpy(&items, model + 4, sizeof items);

        const unsigned char *item = items + 2u * i;
        unsigned first = item[0];

        if (flags & 2u) {
            bt_mesh_ext_buf_simple_add_u8(buf, (uint8_t)first);
            result = bt_mesh_ext_buf_simple_add_u8(buf, item[1]);
        } else {
            uint8_t packed = (uint8_t)(((first & 0x1fu) << 3) |
                                       (first & 0x07u));
            result = bt_mesh_ext_buf_simple_add_u8(buf, packed);
        }
    }

    return result;
}
