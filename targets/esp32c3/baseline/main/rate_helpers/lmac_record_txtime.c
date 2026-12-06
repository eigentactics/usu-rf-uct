/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/lmac.h"

extern void *ftm_get_resp_session_for_peer(const uint8_t *);

/* The tail call supplies a0 through a6, including two split timestamps. */
extern void record_t1t4_rv32(const uint8_t *peer, uint32_t token,
                             uint32_t t1_lo, uint32_t t1_hi,
                             uint32_t t4_lo, uint32_t t4_hi,
                             int32_t rssi)
    __asm__("wDev_ftm_record_t1t4");

static inline uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static inline const uint8_t *load_ptr32(const uint8_t *p)
{
    return (const uint8_t *)(uintptr_t)load_le32(p);
}

/* An 802.11 Public Action (category 4) Fine Timing Measurement frame
   (action 33, IEEE 802.11-2020 9.6.7.1): byte 24 is the category,
   25 the action and 26 the dialog token. */
#define FTM_FC0_SUBTYPE_MASK 0xf0u
#define FTM_FC0_ACTION       0xd0u
#define FTM_CATEGORY_PUBLIC  4u
#define FTM_ACTION_FTM       33u

static inline uint32_t read_mac_reg(uintptr_t addr)
{
    return *(volatile uint32_t *)addr;
}

void lmac_record_txtime(void *arg)
{
    const uint8_t *eb = arg;
    const uint8_t *tx = load_ptr32(eb + offsetof(struct esf_buf, txdesc));
    const uint8_t *frame = load_ptr32(load_ptr32(eb + offsetof(struct esf_buf, desc)) +
                                      offsetof(struct pp_lldesc, buf));
    uint32_t flags = load_le32(tx + offsetof(struct esf_txdesc, word0));

    if (flags & ESF_TXDESC_PREFIXED)
        frame += 8;

    if ((frame[0] & FTM_FC0_SUBTYPE_MASK) != FTM_FC0_ACTION ||
        frame[24] != FTM_CATEGORY_PUBLIC || frame[25] != FTM_ACTION_FTM ||
        !(flags & ESF_TXDESC_FTM_TIMESTAMP))
        return;

    const uint8_t *peer = frame + offsetof(struct net80211_frame, addr1);
    if (!ftm_get_resp_session_for_peer(peer))
        return;

    tx = load_ptr32(eb + offsetof(struct esf_buf, txdesc));
    uint32_t token = frame[26];
    /* tx_status 1: transmitted and acknowledged. */
    if (tx[offsetof(struct esf_txdesc, tx_status)] != 1u) {
        record_t1t4_rv32(peer, token, 0, 0, 0, 0, 0);
        return;
    }

    /* TX descriptor word 1 bits 7:4: the access category's MAC queue. */
    uint32_t queue = (load_le32(tx + offsetof(struct esf_txdesc, word1)) >> 4) & 0xfu;
    uintptr_t base = (uintptr_t)0x60034338u - 76u * queue;

    uint32_t t1_coarse = read_mac_reg(base);
    uint32_t t1_fine = read_mac_reg(base + 4u) & 0x7fu;
    uint32_t t4_coarse_lo = read_mac_reg(base + 8u) >> 18;
    uint32_t t4_coarse_hi = read_mac_reg(base + 4u) & UINT32_C(0xffffc000);
    uint32_t t4_fine = read_mac_reg(base + 8u) & 0x7fu;
    uint32_t correction = (read_mac_reg(base + 8u) >> 7) & 0x7ffu;

    if (correction & 0x400u)
        correction = 0x800u - correction;

    uint64_t t1 = ((uint64_t)t1_coarse * 80u + t1_fine - 640u) << 3;
    uint64_t t4 = (uint64_t)(t4_coarse_hi | t4_coarse_lo) * 640u
                + t4_fine * 8u - 13312u + correction;

    int32_t rssi = tx[offsetof(struct esf_txdesc, ack_snr)];
    if (rssi >= 128)
        rssi -= 256;

    record_t1t4_rv32(peer, token, (uint32_t)t1, (uint32_t)(t1 >> 32),
                    (uint32_t)t4, (uint32_t)(t4 >> 32), rssi);
}
