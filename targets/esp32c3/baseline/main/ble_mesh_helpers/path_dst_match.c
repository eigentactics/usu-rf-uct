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

bool path_dst_match(const uint8_t *entry, const uint8_t *filter)
{
    uint8_t flags = filter[0];

    if ((flags & 8U) != 0U) {
        uint16_t f_dst = load_u16(filter + 6);
        uint16_t e_dst = load_u16(entry + 36);
        if (f_dst == e_dst) {
            return true;
        }
        if ((flags & 16U) != 0U) {
            if (bt_mesh_addr_in_parsed_uar(f_dst, filter[8], e_dst)) {
                return true;
            }
            flags = filter[0];
        }
        if ((flags & 32U) != 0U) {
            return load_u16(filter + 6) == load_u16(entry + 36);
        }
        return false;
    }

    if ((flags & 16U) != 0U) {
        if (bt_mesh_addr_in_parsed_uar(load_u16(filter + 6), filter[8], load_u16(entry + 36))) {
            return true;
        }
        if ((filter[0] & 32U) != 0U) {
            return load_u16(filter + 6) == load_u16(entry + 36);
        }
        return false;
    }

    if ((flags & 32U) != 0U) {
        return load_u16(filter + 6) == load_u16(entry + 36);
    }

    return true;
}
