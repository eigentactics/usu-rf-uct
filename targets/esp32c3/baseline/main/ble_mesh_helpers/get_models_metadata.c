/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

/* RV32 ABI declarations: capture the word left in a0 by each call. */
extern uintptr_t bt_mesh_ext_buf_simple_add_u8(void *buf, uint8_t value);
extern uintptr_t get_metadata_item(void *buf, const void *item, unsigned kind);

static uint32_t load_u32(const unsigned char *p)
{
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

uintptr_t get_models_metadata(void *buf, const void *metadata)
{
    const unsigned char *header = metadata;
    uintptr_t result = (uintptr_t)buf;
    uint32_t model_index = 0;
    uint32_t model_offset = 0;

    if (load_u32(header) == 0)
        return result;

    do {
        const unsigned char *model = (const unsigned char *)
            ((uintptr_t)load_u32(header + 4) + model_offset);

        result = bt_mesh_ext_buf_simple_add_u8(buf, model[0]);
        result = bt_mesh_ext_buf_simple_add_u8(buf, model[1]);

        for (unsigned kind = 0; kind < 2; ++kind) {
            uint32_t item_offset = 0;

            for (uint32_t item_index = 0;
                 item_index < model[kind];
                 ++item_index, item_offset += 12) {
                const void *item = (const void *)
                    ((uintptr_t)load_u32(model + 4 + 4 * kind) + item_offset);

                result = get_metadata_item(buf, item, kind);
            }
        }

        ++model_index;
        model_offset += 12;
    } while (model_index < load_u32(header));

    return result;
}
