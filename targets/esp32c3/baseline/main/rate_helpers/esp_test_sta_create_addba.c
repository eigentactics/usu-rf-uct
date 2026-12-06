/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t g_ic[];
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int ieee80211_ampdu_request(void *, uint8_t);

static uint32_t load_u32(uintptr_t address)
{
    uint32_t value;
    memcpy(&value, (const void *)address, sizeof value);
    return value;
}

static uint16_t load_u16(uintptr_t address)
{
    uint16_t value;
    memcpy(&value, (const void *)address, sizeof value);
    return value;
}

int esp_test_sta_create_addba(uint32_t tid)
{
    uintptr_t sta = load_u32((uintptr_t)g_ic + 16u);
    if (sta == 0)
        return -1;

    uintptr_t node = load_u32(sta + 228u);
    if (node == 0)
        return -1;

    uintptr_t tx = load_u32(node + (tid + 144u) * 4u + 4u);
    if (tx != 0 && (load_u16(tx + 44u) & 4u) != 0)
        return 0;

    int ret = ieee80211_ampdu_request((void *)node, (uint8_t)tid);
    if (ret != 0)
        wifi_log(1u, 64u, 2u, "(addba)tid:%d, ret:%d", (int)tid, ret);

    return 0;
}
