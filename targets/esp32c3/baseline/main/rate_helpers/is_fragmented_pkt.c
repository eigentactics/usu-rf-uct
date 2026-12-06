/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/pp.h"

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

/* A non-control frame that is a fragment: more fragments follow, or it has
   a non-zero fragment number. */
uint32_t is_fragmented_pkt(uint32_t pkt)
{
    uint32_t descriptor = *(const volatile alias_u32 *)(uintptr_t)
        (pkt + offsetof(struct esf_buf, desc));
    uint32_t frame = *(const volatile alias_u32 *)(uintptr_t)
        (descriptor + offsetof(struct pp_lldesc, buf));
    const volatile unsigned char *header =
        (const volatile unsigned char *)(uintptr_t)frame;

    if ((header[offsetof(struct net80211_frame, fc0)] & IEEE80211_FC0_TYPE_CTL) != 0u)
        return 0u;

    if ((header[offsetof(struct net80211_frame, fc1)] & PP_FC1_MORE_FRAG) != 0u)
        return 1u;

    return (*(const volatile alias_u16 *)(uintptr_t)
                (frame + offsetof(struct net80211_frame, seq_ctrl)) &
            PP_SEQ_FRAG_MASK) != 0u;
}
