/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/lmac.h"

typedef uint16_t alias_u16 __attribute__((__may_alias__));

int esp_wifi_internal_get_rts(void *out)
{
    if (!out)
        return 258;

    uint8_t *dst = out;

    *(alias_u16 *)dst = lmacConfMib.rts_threshold;
    dst[2] = lmacConfMib.rts_mpdu_retry;
    dst[3] = lmacConfMib.rts_long_ampdu;
    dst[4] = lmacConfMib.rts_short_ampdu;

    return 0;
}
