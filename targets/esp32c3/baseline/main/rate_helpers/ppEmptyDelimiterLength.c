/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/pp.h"

typedef uint32_t __attribute__((__may_alias__)) alias_u32;

/* The bytes of empty A-MPDU delimiters and padding ahead of a subframe: the
   prefix's empty-delimiter count times 4, plus the MPDU length's padding to
   a multiple of 4. */
uint32_t ppEmptyDelimiterLength(uint32_t arg)
{
    uint32_t link = *(const volatile alias_u32 *)(uintptr_t)
        (arg + offsetof(struct esf_buf, desc));
    uint32_t prefix = *(const volatile alias_u32 *)(uintptr_t)
        (link + offsetof(struct pp_lldesc, buf));
    uint32_t word = *(const volatile alias_u32 *)(uintptr_t)
        (prefix + offsetof(struct pp_tx_prefix, delimiter));
    uint32_t padding = (0u - word) & 3u;
    uint32_t count = *(const volatile unsigned char *)(uintptr_t)
        (prefix + offsetof(struct pp_tx_prefix, empty_delimiters));

    return (count << 2) + padding;
}
