/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>
#include <string.h>

extern bool bt_mesh_addr_in_parsed_uar(uint16_t range_start, uint8_t selem_count, uint16_t addr);

static uint16_t load_u16(const uint8_t *p)
{
    uint16_t v;
    memcpy(&v, p, sizeof(v));
    return v;
}

bool path_origin_match(const uint8_t *entry, const uint8_t *filter)
{
    uint8_t flags = filter[0];

    if ((flags & 2U) != 0U) {
        uint16_t e_orig = load_u16(entry + 24);
        uint16_t f_orig = load_u16(filter + 2);
        if (f_orig == e_orig) {
            return true;
        }
        if ((flags & 4U) == 0U) {
            return false;
        }
        return bt_mesh_addr_in_parsed_uar(f_orig, filter[4], e_orig);
    }

    if ((flags & 4U) == 0U) {
        return true;
    }

    return bt_mesh_addr_in_parsed_uar(load_u16(filter + 2), filter[4], load_u16(entry + 24));
}
