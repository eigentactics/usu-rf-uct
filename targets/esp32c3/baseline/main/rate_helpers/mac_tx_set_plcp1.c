/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/hal_mac.h"
#include "pp/lmac.h"

typedef uint16_t plcp1_u16 __attribute__((__may_alias__));
typedef uint32_t plcp1_u32 __attribute__((__may_alias__));

static uint32_t plcp1_load16(const volatile unsigned char *p)
{
    return *(const volatile plcp1_u16 *)p;
}

static uint32_t plcp1_load32(const volatile unsigned char *p)
{
    return *(const volatile plcp1_u32 *)p;
}

int mac_tx_set_plcp1(void *arg)
{
    const volatile unsigned char *ctx = arg;
    /* ctx is a struct lmac_ac, tx its frame and desc the frame's TX
       descriptor, read through volatile byte views with pinned offsets. */
    const volatile unsigned char *tx =
        (const volatile unsigned char *)(uintptr_t)plcp1_load32(ctx + offsetof(struct lmac_ac, frame));
    const volatile unsigned char *desc =
        (const volatile unsigned char *)(uintptr_t)plcp1_load32(tx + offsetof(struct esf_buf, txdesc));
    uint32_t rate = desc[offsetof(struct esf_txdesc, rate)];
    uint32_t rate_code;

    if (rate > 31u) {
        rate = (uint8_t)(rate - 16u);
        rate_code = 0;
    } else if (rate >= 16u) {
        uint32_t subrate = (rate & ~8u) - 16u;
        rate_code = subrate <= 2u ? 11u : 9u;
    } else {
        rate_code = rate <= 7u ? rate : 11u;
    }

    uint32_t offset = WIFI_MAC_TXQ_STRIDE * ctx[offsetof(struct lmac_ac, ac)];
    volatile uint32_t *rate_reg =
        (volatile uint32_t *)(uintptr_t)(WIFI_MAC_TXQ_PLCP2_REG(0) - offset);
    uint32_t old_rate = *rate_reg;
    *rate_reg = (old_rate & 0xffffc03fu) | (rate_code << 6);

    uint32_t length = plcp1_load16(tx + offsetof(struct esf_buf, hdr_len));
    length += plcp1_load16(tx + offsetof(struct esf_buf, len));

    uint32_t plcp = (length & 0xfffu) |
                    ((uint32_t)desc[offsetof(struct esf_txdesc, word4)] << 17);
    uint32_t current_rate = desc[offsetof(struct esf_txdesc, rate)];
    if (current_rate - 16u < 16u)
        plcp |= 0x02000000u;
    plcp |= (rate << 12) & 0x0001f000u;

    if ((plcp1_load32(desc + offsetof(struct esf_txdesc, word0)) & ESF_TXDESC_RAW) != 0 &&
        (plcp1_load32(desc + offsetof(struct esf_txdesc, word4)) & 0x00040000u) != 0)
        plcp |= 0x20000000u;

    *(volatile uint32_t *)(uintptr_t)(WIFI_MAC_TXQ_PLCP1_REG(0) - offset) = plcp;

    /* The frame's interface (word 4 bit 19, PP_TXDESC_IFX()). */
    uint32_t flags = plcp1_load32(desc + offsetof(struct esf_txdesc, word4));
    *(volatile uint32_t *)(uintptr_t)(0x600342fcu - offset) =
        (flags >> 19) & 1u;

    return 0;
}
