/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern int ieee80211_construct_action_vendor_spec(
    uint32_t, const uint8_t *, const uint8_t *, uint32_t, int,
    const uint32_t *, void **);
extern int ieee80211_post_hmac_tx(void *);

int ieee80211_send_action_vendor_spec(
    uint32_t arg0, const uint8_t *arg1, const uint8_t *arg2,
    uint32_t arg3, int arg4, const uint32_t *arg5)
{
    void *frame = NULL;
    int status = ieee80211_construct_action_vendor_spec(
        arg0, arg1, arg2, arg3, arg4, arg5, &frame);

    if (status != 0)
        return status;

    return ieee80211_post_hmac_tx(frame);
}
