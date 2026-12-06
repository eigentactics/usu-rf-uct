/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *g_config_data;
extern uint32_t sc_get_data_len(uint32_t, uint32_t, uint32_t);

uint32_t sc_try_to_replace_same_pos(uint32_t row, uint32_t pos,
                                   uint32_t replacement)
{
    uint32_t length = (uint16_t)sc_get_data_len(row, pos, replacement);
    uintptr_t row_base = (uintptr_t)g_config_data + row * 1248u;
    uint16_t *slot = (uint16_t *)(row_base + pos * 4u + 40u);
    int32_t index = (int32_t)pos % 8;
    int current_found_elsewhere = 0;
    int replacement_found = 0;

    for (; index <= (int32_t)length; index += 8) {
        uint16_t value =
            *(const uint16_t *)(row_base + (uint32_t)index * 4u + 40u);

        if ((uint32_t)index != pos && *slot == value)
            current_found_elsewhere = 1;
        if ((uint32_t)value == replacement)
            replacement_found = 1;
    }

    if (row != 0 && (!current_found_elsewhere || replacement_found))
        return 0;

    *slot = (uint16_t)replacement;
    return 1;
}
