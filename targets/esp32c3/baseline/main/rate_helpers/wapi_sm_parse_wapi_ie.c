/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern uint32_t wapi_selector_to_bitfield(const uint8_t *);
extern void *wapi_call_memset(void *, int, size_t) __asm__("memset");

typedef uint32_t wapi_word __attribute__((__may_alias__));

static uint32_t wapi_get_le16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t wapi_get_be32(const uint8_t *p)
{
    return ((uint32_t)p[0] << 24) | ((uint32_t)p[1] << 16) |
           ((uint32_t)p[2] << 8) | (uint32_t)p[3];
}

int wapi_sm_parse_wapi_ie(uint8_t *ie, uint32_t len, uint8_t *data)
{
    wapi_word *out = (wapi_word *)data;
    const uint8_t *p;
    uint32_t left, count, i;
    unsigned id, ie_len;

    wapi_call_memset(data + 16, 0, 12);
    out[0] = 4;
    out[1] = 1024;
    out[2] = 1024;
    out[3] = 4096;

    if (len == 0)
        return -1;
    if (len < 4) {
        wifi_log(1, 4, 1, "%s: ie len too short %lu",
                 __func__, (unsigned long)len);
        return -1;
    }

    id = ie[0];
    ie_len = ie[1];
    if (id != 68 || ie_len != len - 2 || wapi_get_le16(ie + 2) != 1) {
        wifi_log(1, 4, 1,
                 "%s: malformed ie or unknown version, id=%02u, len=%02u",
                 __func__, id, ie_len);
        return -1;
    }

    p = ie + 4;
    left = len - 4;
    if (left == 0)
        return 0;
    if (left == 1) {
        wifi_log(1, 4, 1, "%s: ie too short (for capabilities)", __func__);
        return -1;
    }

    out[3] = 0;
    count = wapi_get_le16(p);
    p += 2;
    left -= 2;
    if (count == 0 || count > left / 4) {
        wifi_log(1, 4, 1, "%s: ie count both (key mgmt), count %u left %u",
                 __func__, (unsigned)count, (unsigned)left);
        return -1;
    }

    for (i = 0; i < count; ++i, p += 4) {
        uint32_t bits;
        switch (wapi_get_be32(p)) {
        case 0x00147202u: bits = 4096; break;
        case 0x00147201u: bits = 8192; break;
        case 0x00147200u: bits = 16;   break;
        default:          bits = 0;    break;
        }
        out[3] |= bits;
    }
    left -= 4 * count;

    if (left == 0)
        return 0;
    if (left == 1) {
        wifi_log(1, 4, 1, "%s: ie too short (for key mgmt)", __func__);
        return -1;
    }

    out[1] = 0;
    count = wapi_get_le16(p);
    p += 2;
    left -= 2;
    if (count == 0 || count > left / 4) {
        wifi_log(1, 4, 1, "%s: ie count botch (pairwise), count %u left %u",
                 __func__, (unsigned)count, (unsigned)left);
        return -1;
    }

    for (i = 0; i < count; ++i, p += 4) {
        uint32_t bits = wapi_selector_to_bitfield(p);
        out[1] |= bits;
    }
    left -= 4 * count;

    if (left == 0)
        return 0;
    if (left < 4) {
        wifi_log(1, 4, 1, "%s: ie length mismatch, %u too much",
                 __func__, (unsigned)left);
        return -1;
    }

    out[2] = wapi_selector_to_bitfield(p);
    p += 4;
    left -= 4;

    if (left >= 2) {
        out[4] = wapi_get_le16(p);
        left -= 2;
    }
    if (left != 0) {
        wifi_log(1, 4, 1, "%s: ie has %u trailing bytes - ignored",
                 __func__, (unsigned)left);
    }

    return 0;
}
