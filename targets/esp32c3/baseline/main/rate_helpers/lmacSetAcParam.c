/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/lmac.h"

uint32_t lmacSetAcParam(uint8_t ac, uint8_t aifs, uint8_t cw_min,
                        uint8_t cw_max, uint16_t txop)
{
    uint32_t offset = (uint32_t)ac * sizeof(struct lmac_ac);
    struct lmac_ac *entry = (struct lmac_ac *)(our_instances_ptr + offset);

    entry->aifs = aifs;
    uint8_t current = entry->cw_current;
    entry->cw_min = cw_min;
    entry->cw_max = cw_max;

    if (cw_max < current)
        entry->cw_current = cw_max;
    else if (current < cw_min)
        entry->cw_current = cw_min;

    entry->txop_limit = txop;
    return offset;
}
