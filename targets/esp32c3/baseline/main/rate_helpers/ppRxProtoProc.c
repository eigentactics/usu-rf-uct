/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/esf_buf.h"
#include "pp/pp.h"
#include "pp/wdev.h"

extern void pm_on_data_rx(const uint8_t *, uint32_t, const uint8_t *, uint32_t);
extern uint32_t rc_get_trc(uint32_t, const uint8_t *);
extern void rcUpdateRxDone(uint32_t, uint32_t);
extern uint32_t pp_hdrsize(const uint8_t *);
extern uint32_t pm_sleep_for(const uint8_t *);
extern void pm_set_beacon_duration(uint32_t);
extern void pm_on_beacon_rx(uint32_t, const uint8_t *, const uint8_t *, uint32_t);

typedef uint32_t pp_rx_word __attribute__((__may_alias__));
typedef uint16_t pp_rx_half __attribute__((__may_alias__));

static inline uint32_t pp_rx_load32(uint32_t addr)
{
    return *(const volatile pp_rx_word *)(uintptr_t)addr;
}

static inline uint16_t pp_rx_load16(uint32_t addr)
{
    return *(const volatile pp_rx_half *)(uintptr_t)addr;
}

static inline uint8_t pp_rx_load8(uint32_t addr)
{
    return *(const volatile uint8_t *)(uintptr_t)addr;
}

static inline const uint8_t *pp_rx_ptr(uint32_t addr)
{
    return (const uint8_t *)(uintptr_t)addr;
}

#define EB(p, field) ((p) + offsetof(struct esf_buf, field))
#define WH(p, field) ((p) + offsetof(struct net80211_frame, field))
#define RX_CTRL(p, field) ((p) + offsetof(struct wdev_rx_ctrl, field))

#define RX_INFO(p, field) ((p) + offsetof(struct wdev_rx_info, field))

/* The interface the frame was received on, from its address-match bits:
   0 (station), 1 (SoftAP) or 2 (neither, or both). */
#define RX_IFX_NONE   2u

uint32_t ppRxProtoProc(uint32_t packet, uint32_t rx)
{
    uint32_t buf = pp_rx_load32(EB(packet, desc));
    uint32_t frame = pp_rx_load32(buf + offsetof(struct pp_lldesc, buf));
    uint32_t flags = pp_rx_load32(RX_CTRL(rx, word0));
    uint32_t fc = pp_rx_load8(WH(frame, fc0));
    uint32_t ifidx;

    if (flags & WDEV_RX_CTRL_MATCH_STA)
        ifidx = (flags & WDEV_RX_CTRL_MATCH_AP) ? RX_IFX_NONE : 0u;
    else
        ifidx = (flags & WDEV_RX_CTRL_MATCH_AP) ? 1u : RX_IFX_NONE;

    if ((fc & PP_FC0_TYPE_MASK) == PP_FC0_TYPE_DATA) {
        pm_on_data_rx(pp_rx_ptr(WH(frame, addr2)), ifidx,
                      pp_rx_ptr(WH(frame, addr1)), pp_rx_load8(WH(frame, fc1)));
    } else if ((fc & (PP_FC0_SUBTYPE_MASK | PP_FC0_TYPE_MASK)) ==
               (PP_FC0_SUBTYPE_BEACON | PP_FC0_TYPE_MGMT)) {
        /* A beacon, unless it came in an A-MPDU. */
        uint32_t desc = pp_rx_load32(EB(packet, txdesc));
        if (pp_rx_load32(RX_INFO(desc, flags)) & WDEV_RX_INFO_AMPDU)
            return 0;

        uint32_t hdrsize = pp_hdrsize(pp_rx_ptr(frame));
        uint32_t len = pp_rx_load32(RX_CTRL(rx, sig_len_state)) & WDEV_RX_CTRL_SIG_LEN_MASK;
        uint32_t body_len = 0;
        if (len > (uint32_t)(uint16_t)hdrsize + 3u)
            body_len = (uint16_t)(len - 4u - hdrsize);

        if (pm_sleep_for(pp_rx_ptr(WH(frame, addr2))) != 0 &&
            pp_rx_load16(EB(packet, desc_count)) == 1u) {
            /* 6 Mbit/s OFDM, else 1 Mbit/s DSSS: bytes * 8 / rate is the
               air time in microseconds. */
            uint32_t rate = (pp_rx_load32(RX_CTRL(rx, word0)) & WDEV_RX_CTRL_RATE_MASK) ==
                            WDEV_RX_CTRL_RATE_6M
                          ? 6u : 1u;
            uint32_t duration_len = (pp_rx_load32(RX_CTRL(rx, sig_len_state)) >> 12) & 0xfffu;
            uint32_t body = frame + sizeof(struct net80211_frame);
            pm_set_beacon_duration((duration_len << 3) / rate);

            desc = pp_rx_load32(EB(packet, txdesc));
            pm_on_beacon_rx(pp_rx_load32(RX_INFO(desc, timestamp)), pp_rx_ptr(body),
                            pp_rx_ptr(body + body_len), 0);
        }
    }

    if (ifidx != RX_IFX_NONE) {
        uint32_t trc = rc_get_trc(ifidx, pp_rx_ptr(WH(frame, addr2)));
        *(volatile pp_rx_word *)(uintptr_t)EB(packet, trc) = trc;
        if (trc != 0)
            rcUpdateRxDone(trc, rx);
    }

    return 0;
}
