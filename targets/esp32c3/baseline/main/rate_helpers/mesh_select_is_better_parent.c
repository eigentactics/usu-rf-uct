/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_mesh_topology;
extern uint8_t g_mesh_last_parent_ie[58];
extern void *g_mesh_last_parent_chain;
extern uint8_t s_parent_rssi_threshold[12];

extern uint32_t mesh_is_better_parent(uint32_t, uint32_t,
                                      uint32_t, uint32_t);

static uint32_t load_le16(const unsigned char *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t load_le32(const unsigned char *p)
{
    return load_le16(p) | (load_le16(p + 2) << 16);
}

static int32_t load_rssi(const unsigned char *p)
{
    return (int32_t)(*p ^ 0x80u) - 128;
}

uint32_t mesh_select_is_better_parent(uint32_t mode, uint32_t first_addr,
                                     void *second_record)
{
    if (first_addr == 0 || second_record == 0)
        return 0;

    const unsigned char *first = (const unsigned char *)(uintptr_t)first_addr;
    const unsigned char *second = second_record;
    const unsigned char *second_ie;
    const unsigned char *second_chain;

    if (mode == 0) {
        second_ie = g_mesh_last_parent_ie;
        second_chain = (const unsigned char *)&g_mesh_last_parent_chain;
    } else {
        second_ie = (const unsigned char *)(uintptr_t)load_le32(second + 92);
        second_chain = second + 100;
    }

    uint32_t first_metric;
    uint32_t second_metric;
    if (g_mesh_topology == 0) {
        const unsigned char *first_ie =
            (const unsigned char *)(uintptr_t)load_le32(first + 92);
        second_metric = second_ie[15];
        first_metric = first_ie[15];
    } else {
        second_metric = load_le16(second_chain + 2);
        first_metric = load_le16(first + 102);
    }

    const int32_t second_rssi = load_rssi(second + 44);
    const int32_t upper = (int32_t)load_le32(s_parent_rssi_threshold);
    int32_t lower;

    if (second_rssi < upper) {
        lower = (int32_t)load_le32(s_parent_rssi_threshold + 8);
        if (second_rssi >= lower) {
            const int32_t first_rssi = load_rssi(first + 44);
            if (first_rssi < upper && first_rssi >= lower)
                goto compare;
        }
    } else if (load_rssi(first + 44) >= upper) {
        goto compare;
    }

    lower = (int32_t)load_le32(s_parent_rssi_threshold + 8);
    if (second_rssi < lower && load_rssi(first + 44) < lower)
        goto compare;

    if (second_rssi >= upper)
        return 0;

    const int32_t first_rssi = load_rssi(first + 44);
    return first_rssi >= upper ||
           (second_rssi < lower && first_rssi >= lower);

compare:
    if (mode == 0) {
        const unsigned char *first_ie =
            (const unsigned char *)(uintptr_t)load_le32(first + 92);
        return mesh_is_better_parent(first_metric, first_ie[17],
                                     second_metric, second_ie[17]);
    }

    if (mode == 1) {
        const unsigned char *first_ie =
            (const unsigned char *)(uintptr_t)load_le32(first + 92);
        return first_ie[17] < second_ie[17];
    }

    return 0;
}
