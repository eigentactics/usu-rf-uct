/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/lmac.h"
#include "pp/mac_regs.h"

extern uint8_t g_mesh_is_started;

/* TX descriptor word 0 bit 5: the frame is exempt from timestamp clamping. */
#define LMAC_TXDESC_NO_ADJUST 0x00000020u

void lmacAdjustTimestamp(void *arg)
{
    const struct esf_buf *frame = arg;
    struct esf_txdesc *desc;
    uint32_t flags, now, limit, timestamp;
    const struct lmac_msdu_lifetime *mib;

    if (g_mesh_is_started != 0)
        return;

    desc = frame->txdesc;
    flags = desc->word0;
    if ((flags & LMAC_TXDESC_NO_ADJUST) != 0)
        return;

    now = WIFI_MAC_REG32(WIFI_MAC_CLOCK_REG);
    mib = (flags & LMAC_TXDESC_AMPDU) != 0 ? &lmacConfMib.msdu_lifetime[0]
                                           : &lmacConfMib.msdu_lifetime[1];
    limit = (mib->lifetime - mib->adjust_margin) << 10;
    timestamp = desc->timestamp;

    if (limit < now - timestamp)
        desc->timestamp = now - limit;
}
