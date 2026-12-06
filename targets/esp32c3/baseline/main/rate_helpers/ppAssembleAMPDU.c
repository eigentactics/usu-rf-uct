/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/lmac.h"
#include "pp/pp.h"
extern uint32_t ppCalFrameTimes(uint32_t, uint32_t, uint32_t);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

typedef uint16_t ampdu_u16 __attribute__((__may_alias__));
typedef uint32_t ampdu_u32 __attribute__((__may_alias__));

static inline volatile ampdu_u32 *ampdu_word(uint32_t address)
{
    return (volatile ampdu_u32 *)(uintptr_t)address;
}

static inline volatile ampdu_u16 *ampdu_half(uint32_t address)
{
    return (volatile ampdu_u16 *)(uintptr_t)address;
}

static inline uint8_t ampdu_byte(uint32_t address)
{
    return *(const volatile unsigned char *)(uintptr_t)address;
}

uint32_t ppAssembleAMPDU(uint32_t first, uint32_t second, uint32_t length)
{
    uint32_t desc = *ampdu_word(first + offsetof(struct esf_buf, txdesc));
    uint32_t flags = *ampdu_word(desc + offsetof(struct esf_txdesc, word0));
    *ampdu_word(desc + offsetof(struct esf_txdesc, word0)) =
        flags | (LMAC_TXDESC_AMPDU | LMAC_TXDESC_BAR);

    /* Keep only word 1's low byte (clears the retry counters). */
    uint32_t remaining = length - *ampdu_half(first + offsetof(struct esf_buf, hdr_len));
    uint32_t low_byte = ampdu_byte(desc + offsetof(struct esf_txdesc, word1));
    *ampdu_half(first + offsetof(struct esf_buf, len)) = (uint16_t)remaining;
    *ampdu_word(desc + offsetof(struct esf_txdesc, word1)) = low_byte;

    /* An A-MPDU goes out at an HT MCS (rate 16-31). */
    if ((uint8_t)(ampdu_byte(desc + offsetof(struct esf_txdesc, rate)) - 16u) > 15u) {
        wifi_log(6u, 2048u, 1u, "%s %u\n", "pp.c", 0xb73u);
        for (;;) {
        }
    }

    uint32_t result = ppCalFrameTimes(first, second, remaining);

    /* End the aggregate at `second` and give it the last MPDU's
       timestamp. */
    uint32_t control = *ampdu_word(second + offsetof(struct esf_buf, desc_last));
    flags = *ampdu_word(control + offsetof(struct pp_lldesc, ctrl));
    *ampdu_word(control + offsetof(struct pp_lldesc, ctrl)) = flags | PP_LLDESC_EOF_MASK;
    uint32_t source = *ampdu_word(second + offsetof(struct esf_buf, txdesc));
    uint32_t value = *ampdu_word(source + offsetof(struct esf_txdesc, timestamp));
    uint32_t destination = *ampdu_word(first + offsetof(struct esf_buf, txdesc));
    *ampdu_word(destination + offsetof(struct esf_txdesc, timestamp)) = value;

    return result;
}
