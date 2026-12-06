/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void ampdu_dispatch(uint8_t *, uint8_t *);

static uint16_t load_u16(const uint8_t *p)
{
    uint16_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static uint32_t load_u32(const uint8_t *p)
{
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static void store_u16(uint8_t *p, uint16_t value)
{
    memcpy(p, &value, sizeof value);
}

static void store_u32(uint8_t *p, uint32_t value)
{
    memcpy(p, &value, sizeof value);
}

void ampdu_dispatch_all(uint8_t *node, uint8_t *rx)
{
    uint32_t i = 0;

    if (node == NULL || rx == NULL) {
        wifi_log(1u, 0x800u, 1u, "%s %d\n", "ieee80211_ht.c", 1365);
        for (;;) {
        }
    }

    for (; i < load_u16(rx + 14); ++i) {
        uint8_t *slots;
        uint8_t *frame;
        uint8_t *slot;
        uint16_t length;

        memcpy(&slots, rx + 24, sizeof slots);
        slot = slots + 4u * i;
        memcpy(&frame, slot, sizeof frame);
        if (frame == NULL)
            continue;

        length = load_u16(frame + 22);
        store_u32(slot, 0);
        store_u32(rx + 4, load_u32(rx + 4) - length);
        store_u16(rx + 8, (uint16_t)(load_u16(rx + 8) - 1u));

        ampdu_dispatch(node, frame);
        if (load_u16(rx + 8) == 0)
            break;
    }

    store_u16(rx + 12, (uint16_t)((load_u16(rx + 12) + 1u + i) & 0x0fffu));
}
