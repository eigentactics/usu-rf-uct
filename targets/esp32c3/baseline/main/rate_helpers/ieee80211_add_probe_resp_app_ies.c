/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/output.h"

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

extern void *probe_resp_memcpy(void *, const void *, size_t)
    __asm__("memcpy");

uint8_t *ieee80211_add_probe_resp_app_ies(uint8_t *dst, uint8_t *ctx)
{
    const volatile alias_u32 *slot =
        (const volatile alias_u32 *)(ctx + (offsetof(struct ieee80211com, appie_ext) + 1 * sizeof(void *)));   /* set_appie type 12, WIFI_APPIE_RAM_PROBE_RSP */
    uintptr_t addr = *slot;

    if (addr != 0) {
        const uint8_t *ies = (const uint8_t *)addr;
        uint16_t len = *(const volatile alias_u16 *)ies;

        probe_resp_memcpy(dst, ies + 2, len);

        addr = *slot;
        dst += *(const volatile alias_u16 *)addr;
    }

    return dst;
}
