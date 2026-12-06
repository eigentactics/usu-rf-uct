/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

uint16_t get_comp_1_elem_size(const void *elem)
{
    const unsigned char *header = elem;
    uint16_t size = 2;

    for (unsigned list = 0; list < 2; ++list) {
        unsigned count = header[list];
        if (count == 0)
            continue;

        const unsigned char *entries;
        memcpy(&entries, header + 4u + 4u * list, sizeof entries);

        for (unsigned i = 0; i < count; ++i) {
            const unsigned char *entry = entries + 8u * i;
            uint32_t word;
            memcpy(&word, entry, sizeof word);

            unsigned flags = entry[0];
            unsigned n = (word >> 2) & 63u;
            unsigned extra = (flags & 2u) ? 2u * n : n;

            size = (uint16_t)(size + 1u + (flags & 1u) + extra);
        }
    }

    return size;
}
