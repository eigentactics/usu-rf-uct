/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/lmac.h"
#include "pp/mac_regs.h"

/* The RV32 call passes a writable lifetime pointer in a2. */
extern void ppProcessLifeTime(void *, uint32_t, uint32_t *);

void lmacMSDUAged(void *);

/* Keep the requested public prototype while reproducing the RV32 a0 result. */
uint32_t lmac_msdu_aged_impl(void *) __asm__("lmacMSDUAged");

uint32_t lmac_msdu_aged_impl(void *msdu)
{
    const struct esf_buf *frame = msdu;
    const uint32_t now = WIFI_MAC_REG32(WIFI_MAC_CLOCK_REG);
    const uint32_t flags = frame->txdesc->word0;
    const struct lmac_msdu_lifetime *mib = (flags & LMAC_TXDESC_AMPDU)
        ? &lmacConfMib.msdu_lifetime[0] : &lmacConfMib.msdu_lifetime[1];
    uint32_t lifetime = mib->lifetime << 10;

    ppProcessLifeTime(msdu, now, &lifetime);

    const uint32_t age = now - frame->txdesc->timestamp;
    if (age > lifetime)
        return 1;

    return age > (uint32_t)(lifetime - UINT32_C(0x1400));
}
