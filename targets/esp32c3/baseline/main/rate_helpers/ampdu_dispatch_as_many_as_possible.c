/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void ampdu_dispatch(uint8_t *, uint8_t *);
extern void ampdu_dispatch_movement(uint8_t *, uint8_t);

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

void ampdu_dispatch_as_many_as_possible(uint8_t *state, uint8_t *context)
{
    if (state == NULL || context == NULL) {
        wifi_log(1u, 2048u, 1u, "%s %d\n",
                 "ieee80211_ht.c", 1341);
        for (;;) {
        }
    }

    uint32_t index = 1;
    while (index < load_u16(state + 14)) {
        uint8_t *slots;
        memcpy(&slots, state + 24, sizeof slots);

        uint8_t *slot = slots + 4u * index;
        uint8_t *frame;
        memcpy(&frame, slot, sizeof frame);
        if (frame == NULL)
            break;

        uint16_t length = load_u16(frame + 22);
        store_u32(slot, 0);
        store_u32(state + 4, load_u32(state + 4) - length);
        store_u16(state + 8, (uint16_t)(load_u16(state + 8) - 1u));

        ++index;
        ampdu_dispatch(context, frame);
    }

    ampdu_dispatch_movement(state, (uint8_t)index);
    store_u16(state + 12,
              (uint16_t)((load_u16(state + 12) + index) & 0x0fffu));
}
