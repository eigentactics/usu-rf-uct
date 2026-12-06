/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/pp.h"
#include "pp/trc.h"

typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint32_t load_u32(uintptr_t address)
{
    return *(const volatile alias_u32 *)address;
}

static inline unsigned char load_u8(uintptr_t address)
{
    return *(const volatile unsigned char *)address;
}

/*
 * Whether an esf_buf is connection traffic. The accessors keep this body's
 * original access shapes; the offsets come from the pinned layouts.
 */
uint32_t ppCheckIsConnTraffic(uint32_t arg)
{
    uintptr_t eb = arg;
    uintptr_t desc = load_u32(eb + offsetof(struct esf_buf, txdesc));

    /* Never for interface 1 (descriptor word 4 bit 19). */
    if (load_u32(desc + offsetof(struct esf_txdesc, word4)) & PP_TXDESC_IFX_MASK)
        return 0;

    uint32_t flags = load_u32(desc + offsetof(struct esf_txdesc, word0));
    if (flags & ESF_TXDESC_HDR_ONLY)
        return 1;

    uintptr_t trc = load_u32(eb + offsetof(struct esf_buf, trc));
    if (trc == 0 ||
        (load_u8(trc + offsetof(struct trc, rc_flags)) & TRC_RC_DEFAULT))
        return 0;

    if (flags & ESF_TXDESC_REPORT_DONE)
        return 1;

    uintptr_t data = load_u32(eb + offsetof(struct esf_buf, desc));
    uintptr_t frame = load_u32(data + offsetof(struct pp_lldesc, buf));
    if (flags & ESF_TXDESC_PREFIXED)
        frame += 8u;

    /* Management frames only (802.11 frame control type 0). */
    return (load_u8(frame + offsetof(struct net80211_frame, fc0)) &
            PP_FC0_TYPE_MASK) == PP_FC0_TYPE_MGMT;
}
