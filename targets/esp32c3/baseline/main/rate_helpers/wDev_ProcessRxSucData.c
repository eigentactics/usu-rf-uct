/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/lmac.h"
#include "pp/pp.h"
#include "pp/wdev.h"
#include "core/wifi_menuconfig.h"

/* g_lmac_cnt (struct lmac_cnt) under a local name, as a byte view. */
extern uint8_t rx_lmac_cnt[] __asm__("g_lmac_cnt");
extern void (*wifi_sta_rx_probe_req)(void *, uint32_t, int32_t);

extern uint32_t wdev_csi_len_align(void *);
extern int ic_interface_enabled(uint32_t);
extern void wifi_assert(int, const char *, const char *, uint32_t);
extern void wDev_DiscardFrame(void *, uint32_t);
extern void wDev_SnifferRxData(void *, uint32_t, uint32_t, uint32_t);

/* These signatures follow the registers used at the RV32 call sites. */
extern uint32_t wDev_IndicateCtrlFrame(uint32_t, void *, uint32_t, uint32_t);
extern void wDev_IndicateFrame(uint32_t, uint32_t, void *, uint32_t, uint32_t);
extern void wDev_record_ftm_data(void *, void *);

typedef uint16_t rx_u16 __attribute__((__may_alias__));
typedef uint32_t rx_u32 __attribute__((__may_alias__));

static inline __attribute__((__always_inline__))
uint32_t rx_load32(const volatile void *p)
{
    return *(const volatile rx_u32 *)p;
}

static inline __attribute__((__always_inline__))
void rx_store32(volatile void *p, uint32_t value)
{
    *(volatile rx_u32 *)p = value;
}

static inline __attribute__((__always_inline__))
void rx_count(unsigned offset)
{
    rx_store32(rx_lmac_cnt + offset, rx_load32(rx_lmac_cnt + offset) + 1u);
}

#define RX_CTRL(field) offsetof(struct wdev_rx_ctrl, field)
/* rx_state, the top byte of the last rx_ctrl word. */
#define RX_STATE_BYTE (RX_CTRL(sig_len_state) + 3u)
/* Word 0's top byte holds the WDEV_RX_CTRL_MATCH_* bits. */
#define RX_MATCH_BYTE 3u
#define RX_MATCH_BYTE_MASK ((uint8_t)(WDEV_RX_CTRL_MATCH_MASK >> 24))
#define RX_MATCH_BYTE_STA  ((uint8_t)(WDEV_RX_CTRL_MATCH_STA >> 24))
#define RX_MATCH_BYTE_AP   ((uint8_t)(WDEV_RX_CTRL_MATCH_AP >> 24))

/* The original leaves a3 live across these calls and forwards it unchanged
 * at some later call sites. Capture it without treating it as a C result. */
#ifndef __riscv
static inline uint32_t rx_csi_align(void *rx, uint32_t count, uint32_t *live_a3) { *live_a3 = 0; return ((uint32_t (*)(void *, uint32_t))(void *)wdev_csi_len_align)(rx, count); }
#else /* __riscv */
static inline __attribute__((__always_inline__))
uint32_t rx_csi_align(void *rx, uint32_t count, uint32_t *live_a3)
{
    register uintptr_t a0 __asm__("a0") = (uintptr_t)rx;
    register uint32_t a1 __asm__("a1") = count;
    register uint32_t a3 __asm__("a3");
#endif /* __riscv */

#ifndef __riscv
static inline uint32_t rx_sniff(void *desc, uint32_t count, uint32_t status, uint32_t arg3) { extern void wDev_SnifferRxData(void *, uint32_t, uint32_t, uint32_t); wDev_SnifferRxData(desc, (uint8_t)count, status, arg3); return arg3; }
#else /* __riscv */
    __asm__ volatile (
        "call wdev_csi_len_align"
        : "+r"(a0), "+r"(a1), "=r"(a3)
        :
        : "ra", "a2", "a4", "a5", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );
    *live_a3 = a3;
    return (uint32_t)a0;
}

static inline __attribute__((__always_inline__))
uint32_t rx_sniff(void *desc, uint32_t count, uint32_t status, uint32_t arg3)
{
    register uintptr_t a0 __asm__("a0") = (uintptr_t)desc;
    register uint32_t a1 __asm__("a1") = (uint8_t)count;
    register uint32_t a2 __asm__("a2") = status;
    register uint32_t a3 __asm__("a3") = arg3;

    __asm__ volatile (
        "call wDev_SnifferRxData"
        : "+r"(a0), "+r"(a1), "+r"(a2), "+r"(a3)
        :
        : "ra", "a4", "a5", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );
    return a3;
}
#endif /* __riscv */

__attribute__((__section__(".wifislprxiram.23")))
void wDev_ProcessRxSucData(void *desc, uint32_t count)
{
    volatile struct wdev_ctrl *ctrl = &wDevCtrl;
    uintptr_t current = rx_load32(&ctrl->rx_head);
    volatile uint8_t *rx =
        (volatile uint8_t *)(uintptr_t)rx_load32(
            (const volatile void *)(current + offsetof(struct pp_lldesc, buf)));
    uint32_t high = ctrl->second_channel;
    uint32_t low = ctrl->channel;
    rx[WDEV_RX_CTRL_CHANNEL_BYTE] = (uint8_t)((high << 4) | (low & 15u));

    /* With CSI, the CSI data sits ahead of the last rx_ctrl word. */
    uint32_t live_a3;
    uint32_t csi_len = (uint16_t)rx_csi_align((void *)rx, count, &live_a3);
    uint32_t status = rx[csi_len + RX_STATE_BYTE];
    volatile uint8_t *header = rx + csi_len + sizeof(struct wdev_rx_ctrl);

    if (status != 0u && status != 245u && status != 198u) {
        uint32_t type = rx[8];
        if ((type == 65u || (type & 248u) == 120u) &&
            ctrl->promis != 0u &&
            (rx_load32(&ctrl->promis_filter) & WDEV_PROMIS_FILTER_MISC) != 0u) {
            /* HT: take sig_len from the length in word 1 bits 19:8. */
            if ((rx_load32(rx + RX_CTRL(word0)) & WDEV_RX_CTRL_SIG_MODE_MASK) ==
                WDEV_RX_CTRL_SIG_MODE_HT) {
                uint32_t length = (rx_load32(rx + RX_CTRL(word1)) >> 8) & 0xfffu;
                uint32_t old = rx_load32(rx + RX_CTRL(sig_len_state));
                live_a3 = ~WDEV_RX_CTRL_SIG_LEN_MASK;
                rx_store32(rx + RX_CTRL(sig_len_state), (old & live_a3) | length);
            }
            wDev_SnifferRxData(desc, (uint8_t)count, status, live_a3);
        }
        goto discard;
    }

    uint32_t aggregate = (rx_load32(rx + RX_CTRL(word1)) & WDEV_RX_CTRL_AGGREGATION) != 0u;
    uint32_t mode = ctrl->promis;
    uint32_t fc = *(const volatile rx_u16 *)header;
    uint32_t timestamp = rx_load32(rx + RX_CTRL(timestamp));

    if (mode == 1u && (rx_load32(rx + RX_CTRL(word0)) & 0x80000000u) != 0u)
        live_a3 = rx_sniff(desc, count, status, live_a3);

    uint32_t more_frag = header[offsetof(struct net80211_frame, fc1)] & PP_FC1_MORE_FRAG;
    uint32_t flags = rx_load32(rx + RX_CTRL(word0));
    uint32_t matched = flags & WDEV_RX_CTRL_MATCH_MASK;
    uint32_t indicate = 0;
    uint32_t reject = 0;

    if (aggregate) {
        mode = ctrl->promis;
        int bypass_interfaces = mode == 1u && (flags & 0x80000000u) != 0u;
        reject = !bypass_interfaces && matched == 0u;
        rx_count(offsetof(struct lmac_cnt, rx_ampdu));
        if (bypass_interfaces)
            goto deliver;
    } else if (matched == 0u) {
        reject = 1;
    } else {
        /* Frame control byte 0: type and version, then subtype. */
        uint32_t subtype = fc & IEEE80211_FC0_SUBTYPE_MASK;
        switch (fc & (IEEE80211_FC0_TYPE_MASK | IEEE80211_FC0_VERSION_MASK)) {
        case IEEE80211_FC0_TYPE_MGT:
            /* Probe requests go to the SoftAP, beacons to the station. */
            if (subtype == IEEE80211_FC0_SUBTYPE_PROBE_REQ) {
                rx[RX_MATCH_BYTE] = (uint8_t)((rx[RX_MATCH_BYTE] & ~RX_MATCH_BYTE_MASK) |
                                              RX_MATCH_BYTE_AP);
                if (ic_interface_enabled(0)) {
                    void (*probe)(void *, uint32_t, int32_t) =
                        wifi_sta_rx_probe_req;
                    if (probe != 0) {
                        uint32_t length = rx_load32(rx + RX_CTRL(sig_len_state)) &
                                          WDEV_RX_CTRL_SIG_LEN_MASK;
                        int32_t rssi = (int8_t)rx[RX_CTRL(word0)];
                        probe((void *)header, length, rssi);
                    }
                }
            } else if (subtype == IEEE80211_FC0_SUBTYPE_BEACON) {
                rx[RX_MATCH_BYTE] = (uint8_t)((rx[RX_MATCH_BYTE] & ~RX_MATCH_BYTE_MASK) |
                                              RX_MATCH_BYTE_STA);
            } else if (subtype == IEEE80211_FC0_SUBTYPE_ACTION &&
                       (g_wifi_menuconfig.feature_caps & WIFI_MENUCONFIG_FTM_INITIATOR) != 0u) {
                wDev_record_ftm_data((void *)rx, (void *)header);
            }
            rx_count(offsetof(struct lmac_cnt, rx_mgmt));
            indicate = 1;
            break;

        case IEEE80211_FC0_TYPE_CTL:
            /* PS-Poll, BAR/BA (0x80/0x90) are indicated; RTS, CTS and ACK
               (0xb0, 0xc0/0xd0) are dropped; the rest go to
               wDev_IndicateCtrlFrame(). */
            rx_count(offsetof(struct lmac_cnt, rx_ctrl));
            if (subtype == IEEE80211_FC0_SUBTYPE_PS_POLL || (subtype & 0xe0u) == 0x80u) {
                indicate = 1;
            } else if (subtype != 0xb0u && (subtype & 0xe0u) != 0xc0u) {
                reject = wDev_IndicateCtrlFrame(fc, desc, count, live_a3);
            }
            break;

        case IEEE80211_FC0_TYPE_DATA:
            /* A (QoS) Null; off-chip, a group-addressed frame. */
            if ((fc & PP_FC0_DATA_NULL_MASK) == PP_FC0_DATA_NULL) {
                indicate = 1;
            } else if (!g_osi_funcs_p->_env_is_chip()) {
                indicate = header[offsetof(struct net80211_frame, addr1)] & 1u;
            }
            rx_count(offsetof(struct lmac_cnt, rx_mpdu));
            break;

        default:
            reject = 1;
            break;
        }
        if (more_frag != 0u)
            indicate = 0;
    }

    if (!(ic_interface_enabled(1) &&
          (rx_load32(rx + RX_CTRL(word0)) & WDEV_RX_CTRL_MATCH_AP) != 0u)) {
        if (!ic_interface_enabled(0) ||
            (rx_load32(rx + RX_CTRL(word0)) & WDEV_RX_CTRL_MATCH_STA) == 0u)
            goto discard;
    }

deliver:
    if (reject != 0u)
        goto discard;
    wifi_assert((rx_load32(desc) & PP_LLDESC_LENGTH_MASK) != 0u, "wdev.c", "wDev_ProcessRxSucData", 2366u);
    wDev_IndicateFrame(indicate, aggregate, desc, count, timestamp);
    return;

discard:
    wDev_DiscardFrame(desc, count);
}
