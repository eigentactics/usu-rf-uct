/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t g_hmac_cnt[];
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void ampdu_dispatch(uint8_t *, uint8_t *);
extern void ampdu_dispatch_movement(uint8_t *, uint8_t);

static uint16_t load_u16(const void *p)
{
    uint16_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static uint32_t load_u32(const void *p)
{
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static void store_u16(void *p, uint16_t value)
{
    memcpy(p, &value, sizeof value);
}

static void store_u32(void *p, uint32_t value)
{
    memcpy(p, &value, sizeof value);
}

static uint8_t *load_ptr(const void *p)
{
    uint8_t *value;
    memcpy(&value, p, sizeof value);
    return value;
}

static void clear_ptr(void *p)
{
    uint8_t *value = 0;
    memcpy(p, &value, sizeof value);
}

void ampdu_dispatch_upto(uint8_t *node, uint8_t *rx, uint16_t target)
{
    if (!node || !rx) {
        wifi_log(1u, 2048u, 1u, "%s %d\n",
                 "ieee80211_ht.c", 1394);
        for (;;) {
        }
    }

    uint32_t seq = load_u16(rx + 12);
    const uint32_t limit = (uint32_t)target + 4096u;
    uint32_t index = 0;
    uint32_t next;

    for (;;) {
        next = seq + 1u;
        if (index >= load_u16(rx + 14))
            break;

        uint8_t *slot = load_ptr(rx + 24) + 4u * index;
        uint8_t *frame = load_ptr(slot);
        if (frame) {
            uint16_t length = load_u16(frame + 22);
            clear_ptr(slot);
            store_u32(rx + 4, load_u32(rx + 4) - length);
            store_u16(rx + 8, (uint16_t)(load_u16(rx + 8) - 1u));
            ampdu_dispatch(node, frame);
        } else {
            if (((limit - next) & 4095u) > 2046u)
                break;

            store_u16(g_hmac_cnt + 54,
                      (uint16_t)(load_u16(g_hmac_cnt + 54) + 1u));
        }

        seq = next & 4095u;
        ++index;
    }

    ampdu_dispatch_movement(rx, (uint8_t)index);
    if (((limit - next) & 4095u) > 2046u)
        target = (uint16_t)seq;
    store_u16(rx + 12, target);
}
