/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void ampdu_rx_stop(uint8_t *, uint8_t);
extern void *ieee80211_get_robustmgtframe(uint8_t **, uint32_t, uint32_t,
                                        uint8_t *);
extern int ht_action_output(uint8_t *, void *);

static uint8_t *load_pointer(const uint8_t *address)
{
    uint8_t *value;
    memcpy(&value, address, sizeof value);
    return value;
}

static void or_word(uint8_t *address, uint32_t mask)
{
    uint32_t value;
    memcpy(&value, address, sizeof value);
    value |= mask;
    memcpy(address, &value, sizeof value);
}

static void append_le16(uint8_t **cursor, const uint16_t *value)
{
    (*cursor)[0] = (uint8_t)*value;
    (*cursor)[1] = (uint8_t)(*value >> 8);
    *cursor += 2;
}

int ht_send_action_ba_addba(uint8_t *node, uint8_t category, uint8_t action,
                           const uint16_t *params)
{
    uint8_t *cursor;

    if (node == NULL) {
        wifi_log(1, 2048, 1, "%s %d\n", "ieee80211_ht.c", 3109);
        for (;;) {
        }
    }

    uint8_t *frame = ieee80211_get_robustmgtframe(&cursor, 24, 9, node);
    if (frame == NULL) {
        if (action == 1)
            ampdu_rx_stop(node, (uint8_t)((params[2] >> 2) & 15u));
        wifi_log(1, 1024, 2, "mem fail");
        return 1;
    }

    if (node[763] != 0)
        or_word(load_pointer(frame + 44), 1u);

    *cursor++ = category;
    *cursor++ = action;
    *cursor++ = (uint8_t)params[0];

    if (action == 1)
        append_le16(&cursor, &params[1]);
    append_le16(&cursor, &params[2]);
    append_le16(&cursor, &params[3]);
    if (action == 0)
        append_le16(&cursor, &params[4]);

    const uint32_t frame_word = 0x00090018u;
    memcpy(frame + 20, &frame_word, sizeof frame_word);

    if (action == 1) {
        uint8_t *rx_ba = load_pointer(node + 616 + (params[2] & 0x3cu));
        if (rx_ba != NULL)
            memcpy(rx_ba + 28, &frame, sizeof frame);

        or_word(load_pointer(frame + 44) + 20, 0x2000u);
    }

    return ht_action_output(node, frame);
}
