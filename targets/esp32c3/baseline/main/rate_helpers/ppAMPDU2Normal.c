/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/lmac.h"
#include "pp/pp.h"

extern void rcGetSched(void *trc, void *tx_ctrl);
extern uint32_t ppCalFrameTimes(uint32_t);

typedef uint32_t word32 __attribute__((__may_alias__));
typedef uint16_t word16 __attribute__((__may_alias__));

static inline uint32_t load32(uint32_t addr)
{
    return *(const volatile word32 *)(uintptr_t)addr;
}

static inline uint16_t load16(uint32_t addr)
{
    return *(const volatile word16 *)(uintptr_t)addr;
}

static inline uint8_t load8(uint32_t addr)
{
    return *(const volatile unsigned char *)(uintptr_t)addr;
}

static inline void store32(uint32_t addr, uint32_t value)
{
    *(volatile word32 *)(uintptr_t)addr = value;
}

static inline void store16(uint32_t addr, uint16_t value)
{
    *(volatile word16 *)(uintptr_t)addr = value;
}

/* Turn an A-MPDU subframe back into a single MPDU: drop its 8-byte
   prefix, clear its aggregation bits and recompute its rate and times. */
uint32_t ppAMPDU2Normal(uint32_t frame)
{
    uint32_t desc = load32(frame + offsetof(struct esf_buf, desc));
    uint16_t len = load16(frame + offsetof(struct esf_buf, hdr_len));
    uint32_t data = load32(desc + offsetof(struct pp_lldesc, buf));
    len = (uint16_t)(len - sizeof(struct pp_tx_prefix));
    uint32_t data_len = load32(data + offsetof(struct pp_tx_prefix, delimiter)) &
                        PP_TX_PREFIX_MPDU_LEN_MASK;

    store16(frame + offsetof(struct esf_buf, hdr_len), len);
    store16(frame + offsetof(struct esf_buf, len), (uint16_t)(data_len - len));

    uint32_t flags = load32(desc);
    store32(desc, flags & ~PP_LLDESC_SOSF_MASK);

    uint32_t desc_len =
        (load32(desc) & PP_LLDESC_LENGTH_MASK) >> PP_LLDESC_LENGTH_SHIFT;
    desc_len = (desc_len - sizeof(struct pp_tx_prefix)) & PP_LLDESC_SIZE_MASK;
    flags = load32(desc);
    store32(desc, (flags & ~PP_LLDESC_LENGTH_MASK) |
                  (desc_len << PP_LLDESC_LENGTH_SHIFT));

    uint32_t tx_ctrl = load32(frame + offsetof(struct esf_buf, txdesc));
    store32(desc + offsetof(struct pp_lldesc, buf), data + sizeof(struct pp_tx_prefix));
    /* Keep only word 1's low byte (its TID and access category). */
    uint32_t ctrl_byte = load8(tx_ctrl + offsetof(struct esf_txdesc, word1));
    store32(tx_ctrl + offsetof(struct esf_txdesc, word1), ctrl_byte);

    uint32_t ctrl_flags = load32(tx_ctrl + offsetof(struct esf_txdesc, word0));
    uint32_t trc = load32(frame + offsetof(struct esf_buf, trc));
    store32(tx_ctrl + offsetof(struct esf_txdesc, word0),
            ctrl_flags & ~(LMAC_TXDESC_AMPDU | LMAC_TXDESC_BAR |
                           ESF_TXDESC_PREFIXED | LMAC_TXDESC_RTS));
    rcGetSched((void *)(uintptr_t)trc, (void *)(uintptr_t)tx_ctrl);

    uint32_t result = ppCalFrameTimes(frame);
    uint32_t status = load32(frame + offsetof(struct esf_buf, desc_last));
    uint32_t status_flags = load32(status);
    store32(status, status_flags | PP_LLDESC_EOF_MASK);

    return result;
}
