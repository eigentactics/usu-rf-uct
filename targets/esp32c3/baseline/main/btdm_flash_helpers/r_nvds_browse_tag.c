/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t r_nvds_walk_tag(uint32_t offset, uint8_t *header,
                                uint32_t *next_offset);

uint32_t r_nvds_browse_tag(uint32_t tag, uint8_t *header, uint32_t *offset)
{
    uint32_t next_offset = 4;
    uint32_t current_offset;
    uint32_t status;

    do {
        current_offset = next_offset;
        status = r_nvds_walk_tag(current_offset, header, &next_offset);
    } while (status == 0 &&
             (header[0] != tag || (header[1] & 5u) != 4u));

    *offset = current_offset;
    return status;
}
