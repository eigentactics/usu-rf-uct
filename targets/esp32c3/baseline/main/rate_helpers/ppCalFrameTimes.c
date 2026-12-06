/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/lmac.h"
#include "pp/pp.h"

extern uint32_t RC_GetBlockAckTime(uint8_t rate);
extern uint32_t RC_GetAckTime(uint8_t rate);
extern uint32_t RC_GetCtsTime(uint8_t rate, uint16_t length, uint32_t extra);

typedef uint32_t pp_word_t __attribute__((__may_alias__));
typedef uint16_t pp_half_t __attribute__((__may_alias__));

/* The ACK time is stored as the descriptor's duration. */
enum {
    PP_TXDESC_ACK_TIME_OFFSET = offsetof(struct esf_txdesc, duration),
    PP_TXDESC_RATE_OFFSET = offsetof(struct esf_txdesc, rate),
    PP_TXDESC_CTS_TIME_OFFSET = offsetof(struct esf_txdesc, cts_time),
};

static uint32_t pp_load_word(uintptr_t address)
{
    return *(const volatile pp_word_t *)address;
}

static uint16_t pp_load_half(uintptr_t address)
{
    return *(const volatile pp_half_t *)address;
}

static uint8_t pp_load_byte(uintptr_t address)
{
    return *(const volatile uint8_t *)address;
}

static void pp_store_half(uintptr_t address, uint16_t value)
{
    *(volatile pp_half_t *)address = value;
}

uint32_t ppCalFrameTimes(uint32_t frame)
{
    uintptr_t base = (uintptr_t)frame;
    uintptr_t desc = (uintptr_t)pp_load_word(
        base + offsetof(struct esf_buf, txdesc));
    uint32_t flags = pp_load_word(desc);
    uint8_t rate = pp_load_byte(desc + PP_TXDESC_RATE_OFFSET);
    uint32_t ack_time = 0;

    if ((flags & LMAC_TXDESC_BAR) != 0u)
        ack_time = RC_GetBlockAckTime(rate);
    else if ((flags & ESF_TXDESC_NO_ACK_MASK) == 0u)
        ack_time = RC_GetAckTime(rate);

    desc = (uintptr_t)pp_load_word(base + offsetof(struct esf_buf, txdesc));
    uint16_t length_hi = pp_load_half(base + offsetof(struct esf_buf, len));
    uint16_t length_lo = pp_load_half(
        base + offsetof(struct esf_buf, hdr_len));
    rate = pp_load_byte(desc + PP_TXDESC_RATE_OFFSET);
    pp_store_half(desc + PP_TXDESC_ACK_TIME_OFFSET, (uint16_t)ack_time);

    /* Retail passes the ACK time in a2: the CTS duration covers the ACK too. */
    uint32_t cts_time =
        RC_GetCtsTime(rate, (uint16_t)((uint32_t)length_hi + length_lo), ack_time);
    pp_store_half(desc + PP_TXDESC_CTS_TIME_OFFSET, (uint16_t)cts_time);
    return cts_time;
}
