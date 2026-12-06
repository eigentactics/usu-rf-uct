/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

#include "pp/hal_mac.h"
#include "pp/lmac.h"

static uint32_t load_u32(const void *p)
{
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static uint16_t load_u16(const void *p)
{
    uint16_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

/* Program the access category's MAC queue duration register with the
   Duration/ID field of its current frame. The byte-wise loads are this
   body's original access shape; the offsets come from the pinned layouts. */
int mac_tx_set_duration(void *arg)
{
    const uint8_t *ac = arg;    /* struct lmac_ac */
    const uint8_t *eb = (const uint8_t *)(uintptr_t)
        load_u32(ac + offsetof(struct lmac_ac, frame));
    const uint8_t *data = (const uint8_t *)(uintptr_t)
        load_u32(eb + offsetof(struct esf_buf, desc));
    const uint8_t *txdesc = (const uint8_t *)(uintptr_t)
        load_u32(eb + offsetof(struct esf_buf, txdesc));
    const uint8_t *frame = (const uint8_t *)(uintptr_t)
        load_u32(data + offsetof(struct pp_lldesc, buf));

    if (load_u32(txdesc + offsetof(struct esf_txdesc, word0)) & ESF_TXDESC_PREFIXED)
        frame += 8;

    uint32_t duration = load_u16(frame + offsetof(struct net80211_frame, duration));
    uint32_t reg = WIFI_MAC_TXQ_DUR_REG(ac[offsetof(struct lmac_ac, ac)]);

    *(volatile uint32_t *)(uintptr_t)reg = (duration << 16) | duration;
    return 0;
}
