/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t br_addr[6];
extern void *SC_TAG;
extern void **g_osi_funcs_p;
extern const uint8_t *sc_get_apinfo(const uint8_t *bssid);

typedef uint16_t __attribute__((__may_alias__)) sc_u16;
typedef uint32_t __attribute__((__may_alias__)) sc_u32;
typedef uint32_t (*sc_timestamp_fn)(void);
typedef void (*sc_log_fn)(int, const char *, const char *, ...);

uint32_t sc_ieee80211_data_extract(uint32_t frame_addr, uint32_t length,
                                  uint32_t unused, uint32_t out_addr)
{
    (void)unused;

    if (length == 0 || length > INT32_MAX || frame_addr == 0)
        return 0;

    const uint8_t *frame = (const uint8_t *)(uintptr_t)frame_addr;
    uint8_t *out = (uint8_t *)(uintptr_t)out_addr;
    unsigned sequence_control = ((unsigned)frame[23] << 8) | frame[22];
    unsigned flags = frame[1];
    unsigned ds = flags & 3u;

    int (*volatile compare)(const void *, const void *, size_t) = memcmp;
    if (compare(frame + (ds == 1 ? 16 : 4), br_addr, 6) != 0)
        return 0;

    const uint8_t *bssid = frame + (ds == 1 ? 4 : ds == 2 ? 10 : 16);
    unsigned fc = frame[0];
    unsigned header_length = 24;

    switch (fc & 0x0cu) {
    case 0x08:
        if (ds == 3)
            header_length = 30;
        if ((fc & 0x8cu) == 0x88u)
            header_length += (flags & 0x80u) ? 6 : 2;
        break;
    case 0x04:
        header_length = (fc & 0xe0u) == 0xc0u ? 10 : 16;
        break;
    }

    if (length < header_length)
        return 0;

    *(sc_u16 *)(out + 4) = (uint16_t)(sequence_control >> 4);
    *(sc_u16 *)(out + 2) = (uint16_t)(length - header_length);

    flags = frame[1];
    const uint8_t *ap = sc_get_apinfo(bssid);
    if (ap == NULL)
        return 0;

    unsigned encryption = ap[48 + ((flags & 3u) == 1)];
    if (encryption == 12) {
        if ((flags & 0x40u) == 0) {
            encryption = 0;
        } else {
            const uint8_t *iv = frame + header_length;
            unsigned control = iv[3];

            if ((control & 0x3fu) == 0) {
                encryption = 1;
            } else if (control & 0x20u) {
                unsigned tkip = iv[1] == ((iv[0] & 0x7fu) | 0x20u);
                if ((iv[2] | (control & 0x0fu)) == 0)
                    encryption = 4;
                else if (tkip)
                    encryption = 3;
            }

            if (encryption == 12) {
                void **osi = g_osi_funcs_p;
                if (osi != NULL) {
                    sc_log_fn log = (sc_log_fn)osi[83];
                    if (log != NULL) {
                        const char *tag = SC_TAG;
                        sc_timestamp_fn timestamp = (sc_timestamp_fn)osi[85];
                        uint32_t now = timestamp();
                        log(1, tag, "E (%d) %s: invalid encry type!\n",
                            (int32_t)now, (const char *)SC_TAG);
                    }
                }
            }
        }
    }

    out[0] = (uint8_t)encryption;

    ds = frame[1] & 3u;
    *(sc_u32 *)(out + 8) = frame_addr + (ds == 3 ? 24 : ds == 2 ? 16 : 10);
    ds = frame[1] & 3u;
    *(sc_u32 *)(out + 12) = frame_addr + (ds == 1 ? 16 : 4);
    ds = frame[1] & 3u;
    *(sc_u32 *)(out + 16) = frame_addr + (ds == 1 ? 4 : ds == 2 ? 10 : 16);
    out[20] = (frame[1] & 3u) == 1;
    out[22] = (frame[1] >> 3) & 1u;

    return 1;
}
