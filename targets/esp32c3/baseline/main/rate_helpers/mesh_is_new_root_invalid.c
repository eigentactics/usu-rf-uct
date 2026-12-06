/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_mesh_roots_ie_life[32];
extern uint32_t ieee80211_is_mesh_roots_valid(uint32_t, const void *, uint32_t);

static uint32_t root_field_le16(const uint8_t *entry)
{
    return (uint32_t)entry[0] | ((uint32_t)entry[1] << 8);
}

uint32_t mesh_is_new_root_invalid(void *mode_arg, void *count_arg,
                                  uint32_t entries_addr)
{
    uint32_t mode = (uint32_t)(uintptr_t)mode_arg;

    switch (mode) {
    case 0:
        break;
    case 1: {
        const uint8_t *entry = (const uint8_t *)(uintptr_t)entries_addr;
        uint32_t valid = ieee80211_is_mesh_roots_valid(
            1, entry + 4, root_field_le16(entry));
        return (valid ^ 1u) & 0xffu;
    }
    case 2:
        if (s_mesh_roots_ie_life[0] != 0)
            return 1;
        /* fall through */
    case 3:
        if (s_mesh_roots_ie_life[16] != 0)
            return 1;
        break;
    default:
        return 0;
    }

    uint32_t count = (uint32_t)(uintptr_t)count_arg;
    /* The original loop compares the count as a signed RV32 value. */
    if (count > INT32_MAX)
        return 1;

    for (uint32_t i = 0; i < count; ++i, entries_addr += 12u) {
        const uint8_t *entry = (const uint8_t *)(uintptr_t)entries_addr;
        if (ieee80211_is_mesh_roots_valid(mode, entry + 4,
                                        root_field_le16(entry)) != 0)
            return 0;
    }
    return 1;
}
