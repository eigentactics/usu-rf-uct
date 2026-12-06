/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void (*avs_cb)(void *, uint8_t *, uint16_t);
extern void *get_iav_key(const uint8_t *);
extern int ieee80211_recv_action_vendor_esp_now(void *, uint8_t *,
                                              uint8_t *, uint8_t *);

int ieee80211_recv_action_vendor_spec(void *ctx, uint8_t *frame,
                                    uint8_t *action, uint8_t *arg4)
{
    if (avs_cb == NULL)
        return 0;

    uint8_t sender[6];
    /* Keep the external memcpy call even when building with optimization. */
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    copy(sender, frame + 10, sizeof sender);

    if (frame[1] & 0x40u) {
        uint8_t *key = get_iav_key(sender);

        if (key != NULL && *(const uint32_t *)(key + 160) != 0) {
            if (!(frame[27] & 0x20u))
                return 0x306a;

            uint32_t lo = (uint32_t)frame[24]
                        | ((uint32_t)frame[25] << 8)
                        | ((uint32_t)frame[28] << 16)
                        | ((uint32_t)frame[29] << 24);
            uint32_t hi = (uint32_t)frame[30]
                        | ((uint32_t)frame[31] << 8);

            *(uint32_t *)(key + 8) = lo;
            *(uint32_t *)(key + 12) = hi;
        }
    }

    if (action[13] == 4)
        return ieee80211_recv_action_vendor_esp_now(ctx, frame, action, arg4);

    return 0;
}
