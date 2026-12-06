/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

#include "pp/lmac.h"

extern void *our_tx_eb[12];

extern void wifi_assert(int, const char *, const char *, uint32_t);
extern int lmacIsLongFrame(void *);

static inline uint8_t *txop_load_ptr(const void *src)
{
    uint8_t *value;
    memcpy(&value, src, sizeof value);
    return value;
}

static inline uint32_t txop_load_u32(const void *src)
{
    uint32_t value;
    memcpy(&value, src, sizeof value);
    return value;
}

void lmacProcessTxopSuccess(uint8_t queue, uint32_t status)
{
    unsigned index = queue;

    if (index == 10u) {
        const uint8_t *eb = our_tx_eb[0];
        const uint8_t *desc = txop_load_ptr(eb + offsetof(struct esf_buf, txdesc));
        /* TX descriptor word 1 bits 7:4: the frame's access category. */
        index = (txop_load_u32(desc + offsetof(struct esf_txdesc, word1)) >> 4) & 15u;
    }

    wifi_assert(index < LMAC_AC_NUM, "lmac.c", "lmacProcessTxopSuccess", 635);
    struct lmac_ac *ac = (struct lmac_ac *)(our_instances_ptr +
                         sizeof(struct lmac_ac) * index);

    wifi_assert(ac->state == LMAC_AC_STATE_TXOP, "lmac.c", "lmacProcessTxopSuccess", 638);
    wifi_assert(1, "lmac.c", "lmacProcessTxopSuccess", 639);
    wifi_assert(our_tx_eb[0] != NULL, "lmac.c", "lmacProcessTxopSuccess", 640);

    uint8_t *eb = our_tx_eb[0];
    uint8_t *desc = txop_load_ptr(eb + offsetof(struct esf_buf, txdesc));
    uint32_t flags = txop_load_u32(desc + offsetof(struct esf_txdesc, word0));

    /* No ACK expected: a no-ACK frame, or an A-MPDU member that is not a
       BlockAckReq. Its ACK SNR is reported as 127. */
    if ((flags & ESF_TXDESC_NO_ACK_MASK) != 0u ||
        (flags & (LMAC_TXDESC_AMPDU | LMAC_TXDESC_BAR)) == LMAC_TXDESC_AMPDU) {
        int is_long = lmacIsLongFrame(eb);
        ac->cw_current = ac->cw_min;
        if (is_long)
            ac->long_retry = 0;
        else
            ac->short_retry = 0;
        status = 127u;
    } else {
        uint8_t cw = ac->cw_min;
        ac->short_retry = 0;
        ac->cw_current = cw;
        if ((flags & LMAC_TXDESC_RTS) != 0u)
            ac->long_retry = 0;
    }

    desc[offsetof(struct esf_txdesc, ack_snr)] = (uint8_t)status;
    ac->state = LMAC_AC_STATE_COMPLETE;
}
