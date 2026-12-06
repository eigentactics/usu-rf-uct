/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/pp.h"

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

/*
 * Classify an outgoing frame and set its TX descriptor word-0 bits. The
 * volatile may_alias accesses are this body's original access shapes; the
 * offsets come from the pinned layouts.
 */
uint32_t ppTxProtoProc(uint32_t arg)
{
    uint32_t flags_addr = *(const volatile alias_u32 *)(uintptr_t)
        (arg + offsetof(struct esf_buf, txdesc));
    uint32_t desc_addr = *(const volatile alias_u32 *)(uintptr_t)
        (arg + offsetof(struct esf_buf, desc));
    volatile alias_u32 *flags = (volatile alias_u32 *)(uintptr_t)
        (flags_addr + offsetof(struct esf_txdesc, word0));
    uint32_t bits = *flags;
    uint32_t base = *(const volatile alias_u32 *)(uintptr_t)
        (desc_addr + offsetof(struct pp_lldesc, buf));
    uint32_t hdr = base + ((bits & ESF_TXDESC_PREFIXED) ? sizeof(struct pp_tx_prefix) : 0u);

    /* A group-addressed frame (addr1 bit 0) is not acknowledged. */
    if (*(const volatile uint8_t *)(uintptr_t)
            (hdr + offsetof(struct net80211_frame, addr1)) & 1u)
        *flags = bits | ESF_TXDESC_GROUP_ADDR;

    uint32_t fc = *(const volatile uint8_t *)(uintptr_t)
        (hdr + offsetof(struct net80211_frame, fc0));
    bits = *flags;
    uint32_t result = fc & IEEE80211_FC0_TYPE_MASK;

    if (result == IEEE80211_FC0_TYPE_DATA) {
        result = 0x40u;
        if ((fc & PP_FC0_DATA_NULL_MASK) == PP_FC0_DATA_NULL)
            *flags = bits & ~ESF_TXDESC_DATA;
        else
            *flags = bits | ESF_TXDESC_DATA;
    } else if (result == IEEE80211_FC0_TYPE_MGT) {
        uint32_t subtype = fc & IEEE80211_FC0_SUBTYPE_MASK;
        if (subtype == IEEE80211_FC0_SUBTYPE_PROBE_RESP) {
            result = 0x50u;
            if (!(bits & ESF_TXDESC_GROUP_ADDR))
                *flags = bits | ESF_TXDESC_PROBE_RESP;
        } else {
            result = 0x40u;
            if (subtype == IEEE80211_FC0_SUBTYPE_PROBE_REQ &&
                !(bits & ESF_TXDESC_GROUP_ADDR))
                *flags = bits | ESF_TXDESC_PROBE_REQ;
        }
    }

    /* A prefixed frame carries its sequence number's low byte in the
       prefix. */
    if (*flags & ESF_TXDESC_PREFIXED) {
        uint16_t seq = *(const volatile alias_u16 *)(uintptr_t)
            (hdr + offsetof(struct net80211_frame, seq_ctrl));
        *(volatile uint8_t *)(uintptr_t)
            (base + offsetof(struct pp_tx_prefix, seq_lo)) = (uint8_t)(seq >> 4);
    }

    return result;
}
