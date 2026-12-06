/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;

uint32_t r_nvds_browse_tag(uint32_t tag, uint32_t header_addr,
                           uint32_t offset_addr)
{
    typedef uint32_t (*browse_step_fn)(uint32_t, uint32_t, uint32_t *);

    const uint8_t *header = (const uint8_t *)(uintptr_t)header_addr;
    uint32_t next_offset = 4;
    uint32_t current_offset;
    uint32_t status;

    for (;;) {
        browse_step_fn step =
            (browse_step_fn)(uintptr_t)r_modules_funcs_p[608 / 4];

        current_offset = next_offset;
        status = step(current_offset, header_addr, &next_offset);
        if (status != 0)
            break;

        if (header[0] == tag && (header[1] & 5u) == 4u)
            break;
    }

    *(uint32_t *)(uintptr_t)offset_addr = current_offset;
    return status;
}
