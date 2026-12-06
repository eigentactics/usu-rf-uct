/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

static unsigned load_le16(const uint8_t *p)
{
    return (unsigned)p[0] | ((unsigned)p[1] << 8);
}

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static uint8_t *load_ic(const uint8_t *node)
{
    return (uint8_t *)(uintptr_t)load_le32(node);
}

static void set_mcs_bit(uint8_t *mcs, unsigned bit)
{
    mcs[bit >> 3] |= (uint8_t)(1u << (bit & 7u));
}

uint8_t *ieee80211_add_htcap_body(uint8_t *out, uint8_t *node)
{
    const uint8_t *ic = node ? load_ic(node) : 0;

    if (!ic) {
        wifi_log(1u, 0x800u, 1u, "%s %d\n", "ieee80211_ht.c", 0xa99);
        for (;;) {
        }
    }

    uint32_t flags = load_le32(ic + 324);
    unsigned caps = load_le16(ic + 332);
    unsigned factor = 0;
    unsigned density = 0;

    caps &= ~2u;
    if (flags & 0x01000000u)
        caps |= 2u;

    if (load_le32(ic + 312) == 0) {
        unsigned peer = node[350];
        unsigned local = load_le16(ic + 328);

        factor = peer & 3u;
        if ((local & 3u) < factor)
            factor = local & 3u;

        /* The comparison and the encoded density use different bit masks. */
        if (((local >> 2) & 28u) < ((peer >> 2) & 28u))
            density = (peer >> 2) & 7u;
        else
            density = (local >> 2) & 7u;
    }

    caps &= ~(0x20u | 0x40u);
    if (flags & 0x04000000u)
        caps |= 0x20u;
    if ((flags & 0x08000000u) && (caps & 2u))
        caps |= 0x40u;

    out[0] = (uint8_t)caps;
    out[1] = (uint8_t)(caps >> 8);
    out[2] = (uint8_t)((density << 2) | factor);
    uint8_t *mcs = memset(out + 3, 0, 23);

    const uint8_t *mcs_ic = load_ic(node);
    for (unsigned bit = 0; bit < (unsigned)mcs_ic[338] * 8u; ++bit)
        set_mcs_bit(mcs, bit);

    if ((load_le32(mcs_ic + 324) & 0x01000000u) &&
        (load_le32(mcs_ic + 332) & 0x00400000u))
        out[7] |= 1u;

    if (load_le32(mcs_ic + 332) & 0x00200000u) {
        if (mcs_ic[338] > 1u)
            out[7] |= 126u;
        if (mcs_ic[338] > 2u) {
            for (unsigned bit = 39; bit < 53; ++bit)
                set_mcs_bit(mcs, bit);
        }
        if (mcs_ic[339] > 3u) {
            for (unsigned bit = 53; bit < 77; ++bit)
                set_mcs_bit(mcs, bit);
        }
    }

    unsigned tx_streams = mcs_ic[339];
    uint8_t tx_mcs = 1;
    if (mcs_ic[338] != tx_streams) {
        uint32_t mcs_flags = load_le32(mcs_ic + 332);
        tx_mcs = (uint8_t)(((tx_streams - 1u) << 2) | 3u);
        if (mcs_flags & 0x00800000u)
            tx_mcs |= 16u;
    }
    out[15] = tx_mcs;

    unsigned ext_caps = load_le16(ic + 336);
    out[19] = (uint8_t)ext_caps;
    out[20] = (uint8_t)(ext_caps >> 8);
    return out + 26;
}
