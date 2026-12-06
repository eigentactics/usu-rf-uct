/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_mesh_rcandidate[10];
extern uint32_t esp_mesh_match_self(const uint8_t *);

typedef uint16_t mesh_halfword_t __attribute__((__may_alias__));

uint32_t mesh_process_same_root_candidate(uint32_t addr, uint32_t rssi,
                                          uint32_t metric, uint32_t count)
{
    volatile uint8_t *candidate = s_mesh_rcandidate;
    volatile mesh_halfword_t *saved_count =
        (volatile mesh_halfword_t *)(candidate + 8);
    uint32_t old_count = *saved_count;

    if (old_count != count)
        *saved_count = (uint16_t)(old_count < count ? count : old_count);

    if ((uint32_t)candidate[7] != metric) {
        uint32_t next_metric;

        if (esp_mesh_match_self((const uint8_t *)(uintptr_t)addr) != 0) {
            next_metric = 0x80;
        } else {
            uint32_t old_metric = candidate[7];
            next_metric = old_metric < metric ? metric : old_metric;
        }
        candidate[7] = (uint8_t)next_metric;
    }

    if ((int32_t)(int8_t)candidate[6] < (int32_t)rssi)
        candidate[6] = (uint8_t)rssi;

    return 0;
}
