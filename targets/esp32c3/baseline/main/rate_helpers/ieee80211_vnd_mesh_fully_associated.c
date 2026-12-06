/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_ic[];
extern uint8_t *g_wifi_nvs;

typedef uint32_t mesh_word_t __attribute__((__may_alias__));

static inline uint32_t mesh_load_word(const void *address)
{
    return *(const volatile mesh_word_t *)address;
}

int ieee80211_vnd_mesh_fully_associated(int required)
{
    const uintptr_t table = mesh_load_word(g_ic + 20);
    const unsigned int limit = g_wifi_nvs[1014];
    int associated = 0;

    if (table != 0) {
        for (unsigned int i = 0; i < limit; ++i) {
            const uintptr_t offset = 240u + 4u * i + (i >= 10u ? 280u : 0u);
            if (mesh_load_word((const void *)(table + offset)) != 0)
                ++associated;
        }
    }

    return associated >= required;
}
