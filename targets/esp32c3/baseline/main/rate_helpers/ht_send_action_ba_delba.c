/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void *ieee80211_get_robustmgtframe(uint8_t **, uint32_t, uint32_t,
                                         uint8_t *);
extern int ht_action_output(uint8_t *, void *);

int ht_send_action_ba_delba(uint8_t *node, uint8_t category, uint8_t action,
                            const uint16_t *args)
{
    uint8_t *cursor;

    if (node == NULL) {
        wifi_log(1, 2048, 1, "%s %d\n", "ieee80211_ht.c", 3162u);
        for (;;) {
        }
    }

    uint8_t *frame = ieee80211_get_robustmgtframe(&cursor, 24, 6, node);
    if (frame == NULL) {
        wifi_log(1, 1024, 2, "mem fail");
        return 1;
    }

    if (node[763] != 0) {
        void *descriptor;
        uint32_t flags;

        memcpy(&descriptor, frame + 44, sizeof descriptor);
        memcpy(&flags, descriptor, sizeof flags);
        flags |= UINT32_C(1);
        memcpy(descriptor, &flags, sizeof flags);
    }

    uint8_t *p = cursor;
    cursor = p + 1;
    p[0] = category;

    p = cursor;
    cursor = p + 1;
    p[0] = action;

    uint32_t shifted = (uint32_t)args[0] << 12;
    uint16_t parameters = (uint16_t)(shifted | args[1]);
    cursor[0] = (uint8_t)parameters;
    cursor[1] = (uint8_t)(parameters >> 8);

    p = cursor;
    cursor = p + 2;
    p[2] = (uint8_t)args[2];
    uint16_t reason = args[2];
    cursor[1] = (uint8_t)(reason >> 8);
    cursor += 2;

    const uint32_t lengths = UINT32_C(0x00060018);
    memcpy(frame + 20, &lengths, sizeof lengths);
    return ht_action_output(node, frame);
}
