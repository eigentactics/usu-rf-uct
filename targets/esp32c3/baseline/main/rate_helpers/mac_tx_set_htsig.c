/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

#include "pp/hal_mac.h"
#include "pp/lmac.h"
#include "pp/pp.h"
#include "pp/trc.h"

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

/* Offsets from `table` (pTxRx, struct pp_txrx) + sizeof(struct pp_txq) * slot. */
#define TXQ_FIELD_OFFSET(field) \
    (offsetof(struct pp_txrx, txq) + offsetof(struct pp_txq, field))

/*
 * Fill the HT-SIG and HT length registers of the access category `tx`
 * (struct lmac_ac) for its frame; `table` is pTxRx (hal_mac_tx_set_ppdu()).
 * All structures are read byte-wise with their pinned offsets.
 */
int mac_tx_set_htsig(void *tx, void *table)
{
    const uint8_t *ctx = tx;
    const uint8_t *frame = (const uint8_t *)(uintptr_t)load_u32(ctx + offsetof(struct lmac_ac, frame));
    const uint8_t *desc = (const uint8_t *)(uintptr_t)load_u32(frame + offsetof(struct esf_buf, txdesc));
    uint32_t len_lo = load_u16(frame + offsetof(struct esf_buf, hdr_len));
    uint32_t len_hi = load_u16(frame + offsetof(struct esf_buf, len));
    uint32_t desc16 = load_u32(desc + offsetof(struct esf_txdesc, word4));
    const uint8_t *peer = (const uint8_t *)(uintptr_t)load_u32(frame + offsetof(struct esf_buf, trc));
    uint32_t length = (uint16_t)(len_lo + len_hi);
    uint32_t desc0 = load_u32(desc + offsetof(struct esf_txdesc, word0));
    uint32_t slot = PP_TXDESC_QUEUE(desc16);
    int use_table = (desc0 & LMAC_TXDESC_AMPDU) != 0;
    uint32_t sig = 0;

    /* 40 MHz for an HT40 peer (trc.phy_mode TRC_PHY_HT40 or the next). */
    if (peer != NULL) {
        uint8_t mode = peer[offsetof(struct trc, phy_mode)];
        if (mode == TRC_PHY_HT40 || mode == TRC_PHY_HT40 + 1u)
            sig = 0x80u;
    }
    if ((desc0 & ESF_TXDESC_RAW) != 0 && (desc16 & 0x00040000u) != 0)
        sig = 0x80u;

    uintptr_t offset = (uintptr_t)ctx[offsetof(struct lmac_ac, ac)] * WIFI_MAC_TXQ_STRIDE;
    volatile uint32_t *reg314 =
        (volatile uint32_t *)((uintptr_t)WIFI_MAC_TXQ_PLCP2_REG(0) - offset);
    volatile uint32_t *ht40len =
        (volatile uint32_t *)(WIFI_MAC_TXQ_HT40LEN_REG(0) - offset);
    uint8_t *entry = NULL;
    uint32_t value;
    uint32_t field;

    if (use_table) {
        volatile uint32_t *plcp1 =
            (volatile uint32_t *)(WIFI_MAC_TXQ_PLCP1_REG(0) - offset);
        value = *plcp1;
        *plcp1 = value & 0xdfffffffu;

        /* The queue's A-MPDU state bytes (ppCalTxAMPDULength()). */
        entry = (uint8_t *)table + (size_t)slot * sizeof(struct pp_txq);
        if (load_u32(entry + TXQ_FIELD_OFFSET(ampdu_boundary_length)) == length)
            entry[TXQ_FIELD_OFFSET(ampdu_state) + 1u] = 1;

        value = *reg314;
        field = ((uint32_t)entry[TXQ_FIELD_OFFSET(ampdu_state)] & 3u) << 22;
        *reg314 = (value & 0xff3fffffu) | field;

        field = ((uint32_t)entry[TXQ_FIELD_OFFSET(ampdu_state) + 1u] & 3u) << 22;
        value = *ht40len;
        *ht40len = (value & 0xff3fffffu) | field;
    } else {
        value = *reg314;
        *reg314 = (value & 0xff3fffffu) | 0x00400000u;

        value = *ht40len;
        *ht40len = (value & 0xff3fffffu) | 0x00400000u;
    }

    value = *ht40len;
    *ht40len = (value & 0xfff80000u) | length;

    value = *ht40len;
    field = ((uint32_t)desc[offsetof(struct esf_txdesc, rate)] & 7u) << 28;
    *ht40len = (value & 0x0fffffffu) | field;

    uint32_t rate = desc[offsetof(struct esf_txdesc, rate)];
    if (rate >= 16u && rate <= 31u) {   /* HT rates (esf_txdesc.rate 16-31) */
        uint32_t sig_length = length;
        uint32_t flags = 0x07000000u;

        if (use_table) {
            sig_length = load_u32(entry + TXQ_FIELD_OFFSET(ampdu_boundary_length));
            flags = 0x0f000000u;
        }
        if (rate > 23u)
            flags |= 0x80000000u;

        volatile uint32_t *htsig =
            (volatile uint32_t *)(WIFI_MAC_TXQ_HTSIG_REG(0) - offset);
        *htsig = sig | (rate & 7u) | (sig_length << 8) | flags;
    }

    return 0;
}
