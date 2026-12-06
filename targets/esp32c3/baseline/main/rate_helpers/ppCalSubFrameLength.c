/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/pp.h"

extern uint32_t roundup2(uint32_t, uint32_t);

typedef uint32_t word_alias_t __attribute__((__may_alias__));

static uint32_t load_word(uint32_t address)
{
    return *(const volatile word_alias_t *)(uintptr_t)address;
}

/* An A-MPDU subframe's length: the MPDU padded to 4 bytes, its delimiter
   and the empty delimiters ahead of it. */
uint32_t ppCalSubFrameLength(uint32_t arg)
{
    uint32_t link = load_word(arg + offsetof(struct esf_buf, desc));
    uint32_t subframe = load_word(link + offsetof(struct pp_lldesc, buf));
    uint32_t length = load_word(subframe + offsetof(struct pp_tx_prefix, delimiter)) &
                      PP_TX_PREFIX_MPDU_LEN_MASK;
    uint32_t rounded = roundup2(length, 4u);
    uint32_t count = *(const volatile unsigned char *)(uintptr_t)
        (subframe + offsetof(struct pp_tx_prefix, empty_delimiters));

    return (rounded + 4u * (count + 1u)) & 0xffffu;
}
