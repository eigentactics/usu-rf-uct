/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

#include "pp/lmac.h"

void lmacInitAc(uint8_t ac, uint8_t arg1, uint8_t arg2, uint8_t arg3,
                uint16_t arg4)
{
    struct lmac_ac *entry = (struct lmac_ac *)(our_instances_ptr +
                            (size_t)ac * sizeof(struct lmac_ac));
    const uint16_t txop_state = LMAC_TXOP_QUEUE_NONE << 8;

    entry->txop_limit = arg4;
    entry->ac = ac;
    entry->aifs = arg1;
    entry->cw_min = arg2;
    entry->cw_max = arg3;
    entry->cw_current = arg2;
    entry->short_retry = 0;
    entry->long_retry = 0;
    entry->state = 0;
    entry->recycle_count = 0;
    entry->discard_count = 0;
    memcpy(&entry->txop_frame_count, &txop_state, sizeof txop_state);
}
