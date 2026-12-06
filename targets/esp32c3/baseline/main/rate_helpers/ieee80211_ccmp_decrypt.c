/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/crypto.h"
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/wifi_defs.h"

extern uint8_t ieee80211_gettid(const uint8_t *);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/*
 * Check the CCMP header and replay counter of a protected management frame
 * and strip the header and MIC once the hardware has decrypted it.
 */
int ieee80211_ccmp_decrypt(struct net80211_ebuf *packet, struct net80211_key *key)
{
    if (key == 0)
        return -1;

    if ((uint32_t)packet->hdr_len + packet->len <= 31u)
        return ESP_ERR_INVALID_SIZE;

    uint8_t *frame = packet->desc->buf;
    uint8_t *ccmp = frame + sizeof(struct net80211_frame);
    unsigned flags =
        ccmp[offsetof(struct net80211_ccmp_header, key_id)];
    const char *error = 0;

    if ((flags & IEEE80211_KEYID_EXT_IV) == 0) {
        error = "Expected CCMP frame from %02x:%02x:%02x:%02x:%02x:%02x"
                " did not have ExtIV bit set to 1";
    } else if ((flags & 0x1fu) != 0 ||
               ccmp[offsetof(struct net80211_ccmp_header, reserved)] != 0) {
        error = "CCMP mgmt frame from %02x:%02x:%02x:%02x:%02x:%02x"
                " used non-zero reserved bit";
    }

    if (error != 0) {
        wifi_log(1u, 32u, 1u, error,
                 (unsigned)frame[offsetof(struct net80211_frame, addr2) + 0],
                 (unsigned)frame[offsetof(struct net80211_frame, addr2) + 1],
                 (unsigned)frame[offsetof(struct net80211_frame, addr2) + 2],
                 (unsigned)frame[offsetof(struct net80211_frame, addr2) + 3],
                 (unsigned)frame[offsetof(struct net80211_frame, addr2) + 4],
                 (unsigned)frame[offsetof(struct net80211_frame, addr2) + 5]);
        return -1;
    }

    unsigned tid = ieee80211_gettid(frame);
    uint32_t pn_lo =
        (uint32_t)ccmp[offsetof(struct net80211_ccmp_header, pn0)] |
        ((uint32_t)ccmp[offsetof(struct net80211_ccmp_header, pn1)] << 8) |
        ((uint32_t)ccmp[offsetof(struct net80211_ccmp_header, pn2)] << 16) |
        ((uint32_t)ccmp[offsetof(struct net80211_ccmp_header, pn3)] << 24);
    uint32_t pn_hi =
        (uint32_t)ccmp[offsetof(struct net80211_ccmp_header, pn4)] |
        ((uint32_t)ccmp[offsetof(struct net80211_ccmp_header, pn5)] << 8);
    struct net80211_pn *rsc_slot = &key->replay[tid];
    uint32_t rsc_lo = rsc_slot->lo;
    uint32_t rsc_hi = rsc_slot->hi;
    uint64_t pn = ((uint64_t)pn_hi << 32) | pn_lo;
    uint64_t rsc = ((uint64_t)rsc_hi << 32) | rsc_lo;

    /* The replay check tests bit 47 of the difference, not bit 63. */
    if (rsc != UINT64_MAX &&
        (pn == rsc || ((pn - rsc) & (UINT64_C(1) << 47)) != 0)) {
        wifi_log(1u, 32u, 1u,
                 "CCMP replay detected: A1=%02x:%02x:%02x:%02x:%02x:%02x"
                 " A2=%02x:%02x:%02x:%02x:%02x:%02x"
                 " PN=%llu, RSC=%llu seq=%u",
                 (unsigned)frame[offsetof(struct net80211_frame, addr1) + 0],
                 (unsigned)frame[offsetof(struct net80211_frame, addr1) + 1],
                 (unsigned)frame[offsetof(struct net80211_frame, addr1) + 2],
                 (unsigned)frame[offsetof(struct net80211_frame, addr1) + 3],
                 (unsigned)frame[offsetof(struct net80211_frame, addr1) + 4],
                 (unsigned)frame[offsetof(struct net80211_frame, addr1) + 5],
                 (unsigned)frame[offsetof(struct net80211_frame, addr2) + 0],
                 (unsigned)frame[offsetof(struct net80211_frame, addr2) + 1],
                 (unsigned)frame[offsetof(struct net80211_frame, addr2) + 2],
                 (unsigned)frame[offsetof(struct net80211_frame, addr2) + 3],
                 (unsigned)frame[offsetof(struct net80211_frame, addr2) + 4],
                 (unsigned)frame[offsetof(struct net80211_frame, addr2) + 5],
                 (unsigned long long)pn, (unsigned long long)rsc,
                 (unsigned)((const struct net80211_frame *)frame)->seq_ctrl);
        return -1;
    }

    const struct net80211_cipher *cipher = key->cipher;
    struct net80211_lldesc *desc = packet->desc;
    uint32_t header_len = cipher->header_len;
    uint32_t trailer_len = cipher->trailer_len;
    uint32_t len = packet->len;

    desc->buf = frame + sizeof(struct net80211_frame) + header_len;
    packet->len = (uint16_t)(len - (header_len + trailer_len));
    rsc_slot->lo = pn_lo;
    rsc_slot->hi = pn_hi;
    return 0;
}
