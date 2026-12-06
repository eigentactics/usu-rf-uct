/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/frame.h"
#include "net80211/input.h"
#include "net80211/node.h"

extern void *cnx_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern void ieee80211_setup_rateset(void *, void *, void *, uint32_t);

typedef uint32_t alias_u32 __attribute__((__may_alias__));

void cnx_update_bss(uint8_t *bss, uint8_t *info, uint8_t *frame)
{
    cnx_memcpy(bss + offsetof(struct net80211_node, macaddr),
               frame + offsetof(struct net80211_frame, addr3), 6);

    uint32_t rates2 = *(const alias_u32 *)(
        info + NET80211_PROFILE_OFFSET(xrates_ie));
    uint32_t rates1 = *(const alias_u32 *)(
        info + NET80211_PROFILE_OFFSET(rates_ie));
    ieee80211_setup_rateset(bss + offsetof(struct net80211_node, rate_count),
                            (void *)(uintptr_t)rates1,
                            (void *)(uintptr_t)rates2, 15);
}
