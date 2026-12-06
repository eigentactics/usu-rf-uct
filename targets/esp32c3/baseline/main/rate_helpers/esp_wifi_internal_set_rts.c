/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/lmac.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/* Preserve the halfword accesses even when the objects are byte arrays. */
typedef uint16_t alias_u16 __attribute__((__may_alias__));

int esp_wifi_internal_set_rts(const void *config)
{
    if (config == 0)
        return 258;

    const volatile uint8_t *src = config;
    volatile struct lmac_conf_mib *mib = &lmacConfMib;

    uint16_t threshold = *(const volatile alias_u16 *)src;
    mib->rts_threshold = threshold;

    uint8_t b2 = src[2];
    mib->rts_mpdu_retry = b2;

    uint8_t b3 = src[3];
    mib->rts_long_ampdu = b3;

    uint8_t b4 = src[4];
    mib->rts_short_ampdu = b4;

    wifi_log(6u, 1u, 3u, "threshold: %d mpdu_retry: %d long_ampdu:%d short_ampdu:%d", threshold, b2, b3, b4);
    return 0;
}
