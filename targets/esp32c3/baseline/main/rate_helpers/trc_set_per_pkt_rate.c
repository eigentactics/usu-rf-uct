/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/esf_buf.h"

void trc_set_per_pkt_rate(struct esf_buf *eb)
{
    volatile uint32_t *word0 = &eb->txdesc->word0;

    /* Word 0 bit 25: rcGetSched() then gives the frame the basic schedule
       instead of the adaptive one. */
    *word0 |= UINT32_C(0x02000000);
}
