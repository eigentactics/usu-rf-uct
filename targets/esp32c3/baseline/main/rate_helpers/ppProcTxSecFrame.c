/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/pp.h"
#include "pp/trc.h"
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

#define U32(addr) (*(volatile alias_u32 *)(uintptr_t)(addr))
#define U16(addr) (*(volatile alias_u16 *)(uintptr_t)(addr))
#define U8(addr)  (*(volatile uint8_t *)(uintptr_t)(addr))

#define EB(p, field) ((p) + offsetof(struct esf_buf, field))
#define TXD(p, field) ((p) + offsetof(struct esf_txdesc, field))
#define PREFIX(p, field) ((p) + offsetof(struct pp_tx_prefix, field))
uint32_t ppProcTxSecFrame(uint32_t frame)
{
    /* The bytes the cipher adds after the payload, with the FCS, indexed
       by enum pp_cipher - 1 (WEP, TKIP, CCMP, SMS4, ..., GCMP); the same
       trailer lengths as ppTxFragmentProc(). */
    static const uint8_t overhead[9] = {8, 16, 12, 20, 4, 4, 4, 4, 20};

    uint32_t control = U32(EB(frame, txdesc));
    uint32_t context = U32(EB(frame, trc));
    uint32_t security = U32(TXD(control, word4));
    uint8_t index = (uint8_t)(((security >> PP_TXDESC_CIPHER_SHIFT) & 15u) - 1u);
    uint32_t extra = index < 9u ? overhead[index] : 4u;

    uint32_t descriptor = U32(EB(frame, desc_last));
    uint32_t length = U16(EB(frame, len));
    uint32_t word = U32(descriptor);
    length = (uint16_t)(length + extra);
    U16(EB(frame, len)) = (uint16_t)length;
    uint32_t field = (((word >> PP_LLDESC_LENGTH_SHIFT) & 0xfffu) + extra) & 0xfffu;
    U32(descriptor) = (U32(descriptor) & ~PP_LLDESC_LENGTH_MASK) |
                      (field << PP_LLDESC_LENGTH_SHIFT);

    /* Only a prefixed (A-MPDU) frame that is not raw gets its prefix
       filled in; the rest end at this descriptor. */
    if ((U32(TXD(control, word0)) & (ESF_TXDESC_RAW | ESF_TXDESC_PREFIXED)) !=
        ESF_TXDESC_PREFIXED) {
        U32(descriptor) = U32(descriptor) | PP_LLDESC_EOF_MASK;
        return 0;
    }

    if (context == 0)
        return 1;

    uint32_t tx = U32(EB(frame, desc));
    U32(tx) = U32(tx) | PP_LLDESC_SOSF_MASK;

    /* An aggregated frame must be unprotected, CCMP or GCMP. */
    security = U32(TXD(control, word4));
    uint32_t cipher = security & PP_TXDESC_CIPHER_MASK;
    if (cipher != PP_TXDESC_CIPHER(PP_CIPHER_CCMP) && (security & 0xb00u) != 0 &&
        cipher != PP_TXDESC_CIPHER(PP_CIPHER_GCMP)) {
        wifi_log(6u, 0x800u, 1u, "%s %u\n", "pp.c", 0x11a3u);
        for (;;) {
        }
    }

    /* The MPDU length (hdr_len + len less the prefix itself), and enough
       empty delimiters to reach the peer's MPDU spacing. */
    uint32_t prefix = U16(EB(frame, hdr_len));
    uint32_t segment = U32(tx + offsetof(struct pp_lldesc, buf));
    uint32_t segment_length = (prefix + length - sizeof(struct pp_tx_prefix)) &
                              PP_TX_PREFIX_MPDU_LEN_MASK;
    U32(PREFIX(segment, delimiter)) =
        (U32(PREFIX(segment, delimiter)) & ~PP_TX_PREFIX_MPDU_LEN_MASK) | segment_length;

    uint32_t limit = U16(context + offsetof(struct trc, ampdu_spacing));
    uint8_t padding = 0;
    if (segment_length + 3u < limit)
        padding = (uint8_t)((limit - segment_length) >> 2);

    word = U32(segment);
    U8(PREFIX(segment, empty_delimiters)) = padding;
    U8(PREFIX(segment, empty_delimiters) + 1) = padding;
    U32(segment) = word & 0x1fffffffu;
    return 0;
}
