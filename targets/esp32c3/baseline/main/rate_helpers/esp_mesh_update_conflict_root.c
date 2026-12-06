/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t s_mesh_conflict_roots;
extern void **g_osi_funcs_p;

uint32_t esp_mesh_update_conflict_root(void *input, void *index_arg,
                                      uint32_t unused2, uint32_t unused3)
{
    (void)unused2;
    (void)unused3;

    int32_t index = (int32_t)(uintptr_t)index_arg;
    if (input == 0 || index == -1 || index > 9)
        return UINT32_MAX;

    const uint8_t *src = (const uint8_t *)input;
    uint32_t incoming = (uint32_t)src[1] << 8;
    incoming |= src[0];

    uint32_t offset = (uint32_t)index * 24u;
    uint8_t *entry = (uint8_t *)(uintptr_t)(s_mesh_conflict_roots + offset);
    uint32_t current = (uint32_t)entry[14] << 8;
    current |= entry[13];

    if (incoming < current)
        return UINT32_MAX;

    int old_rssi = (int8_t)entry[23];
    entry[13] = (uint8_t)incoming;
    entry[14] = (uint8_t)(incoming >> 8);

    int rssi = (int8_t)src[10];
    if (old_rssi != 0)
        rssi = (3 * rssi + 13 * old_rssi) / 16;
    entry[23] = (uint8_t)rssi;

    uint8_t high = src[3];
    uint8_t low = src[2];
    entry[16] = high;
    entry[15] = low;

    typedef uint64_t (*time_fn_t)(void);
    time_fn_t get_time = (time_fn_t)g_osi_funcs_p[66];
    uint64_t stamp = get_time();
    uint32_t lo = (uint32_t)stamp;
    uint32_t hi = (uint32_t)(stamp >> 32);

    entry[2] = (uint8_t)(lo >> 8);
    entry[3] = (uint8_t)(lo >> 16);
    entry[1] = (uint8_t)lo;
    entry[5] = (uint8_t)hi;
    entry[6] = (uint8_t)(hi >> 8);
    entry[4] = (uint8_t)(lo >> 24);
    entry[7] = (uint8_t)(hi >> 16);
    entry[8] = (uint8_t)(hi >> 24);

    return 0;
}
