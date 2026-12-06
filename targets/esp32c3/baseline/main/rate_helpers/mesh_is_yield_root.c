/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_parent_rssi_threshold[12];
extern uint32_t is_self_mac_greater(void *, void *);

uint32_t mesh_is_yield_root(void *first, void *second)
{
    uint8_t *a = first;
    uint8_t *b = second;

    int32_t a_rssi = (int8_t)a[10];
    int32_t threshold = (int32_t)(
        (uint32_t)s_parent_rssi_threshold[0] |
        ((uint32_t)s_parent_rssi_threshold[1] << 8) |
        ((uint32_t)s_parent_rssi_threshold[2] << 16) |
        ((uint32_t)s_parent_rssi_threshold[3] << 24));

    if (a_rssi < threshold)
        return 0;

    int32_t b_rssi = (int8_t)b[10];
    if (b_rssi < threshold)
        return 1;

    uint32_t a_value = (uint32_t)a[2] | ((uint32_t)a[3] << 8);
    uint32_t b_value = (uint32_t)b[2] | ((uint32_t)b[3] << 8);

    if (a_value != b_value)
        return b_value < a_value;

    if (a_rssi != b_rssi)
        return b_rssi < a_rssi;

    return is_self_mac_greater(a + 4, b + 4);
}
