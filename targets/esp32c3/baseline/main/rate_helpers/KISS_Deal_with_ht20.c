/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

extern uint8_t KissRes_ht20_timer[20];
extern uint8_t SnifGlob[32];
extern void *pAPListHead;
extern void *SC_EVENT;
extern void *SC_TAG;
extern void **g_osi_funcs_p;

extern uint32_t KISS_Find_channel(uint32_t, uint32_t);
extern uint32_t KISS_Get_sequ_data(uint32_t, uint32_t);
extern uint8_t esp_crc8(const void *, uint32_t);
extern int32_t esp_wifi_set_promiscuous(bool);

/* Use distinct C identifiers so GCC does not fold away the library calls. */
extern int ak_memcmp(const void *, const void *, size_t) __asm__("memcmp");
extern void *ak_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern void *ak_memset(void *, int, size_t) __asm__("memset");
extern size_t ak_strlen(const char *) __asm__("strlen");

typedef uint16_t ak_u16 __attribute__((__may_alias__));
typedef uint32_t ak_u32 __attribute__((__may_alias__));

#define U16(p, off) (*(ak_u16 *)((p) + (off)))
#define U32(p, off) (*(ak_u32 *)((p) + (off)))
#define SLOT(table, off) ((table)[(off) / 4])

#define PTR_RESULT(p) ((uint32_t)(uintptr_t)(p))

typedef uint32_t (*ak_timestamp_fn)(void);
typedef uint32_t (*ak_log_fn)(int, void *, const char *, ...);
typedef uint32_t (*ak_timer_fn)(void *);
typedef uint32_t (*ak_event_fn)(void *, int, const void *, size_t, uint32_t);

/* r tracks the value left in a0 on paths with no explicit return assignment. */
#define LOG(level, format, ...)                                            \
    do {                                                                  \
        void **table_ = g_osi_funcs_p;                                     \
        if (table_ != NULL) {                                             \
            ak_log_fn log_ = (ak_log_fn)SLOT(table_, 332);                 \
            if (log_ != NULL) {                                           \
                void *tag_ = SC_TAG;                                      \
                uint32_t ts_ = ((ak_timestamp_fn)SLOT(table_, 340))();      \
                r = log_((level), tag_, (format), ts_, __VA_ARGS__);        \
            }                                                             \
        }                                                                 \
    } while (0)

uint32_t KISS_Deal_with_ht20(uint32_t frame_addr, uint32_t state_addr)
{
    if (state_addr == 0)
        return KISS_Find_channel(frame_addr, state_addr);

    uint8_t *f = (uint8_t *)(uintptr_t)frame_addr;
    uint8_t *s = (uint8_t *)(uintptr_t)state_addr;
    uint8_t *addr1 = s + 5;
    uint8_t *addr2 = s + 11;
    uint32_t r = (uint32_t)ak_memcmp(f + 58, addr1, 6);
    if (r != 0)
        return r;
    r = (uint32_t)ak_memcmp(f + 52, addr2, 6);
    if (r != 0)
        return r;

    uint32_t state = U32(s, 0);
    if (state == 3 || state == 4)
        return KISS_Get_sequ_data(frame_addr, state_addr);

    if (state == 5) {
        uint16_t total = U16(s, 26);
        uint8_t *data = s + 90;
        char *scan_ssid = (char *)(s + 35);
        _Alignas(4) uint8_t event[116];

        if (s[68] == 1) {
            size_t n = ak_strlen(scan_ssid);
            ak_memcpy(data + U16(s, 78) + 1, scan_ssid, n);
        }

        ak_memset(event, 0, sizeof event);
        ak_memcpy(event + 32, data, U16(s, 78));
        LOG(3, "I (%d) %s: T|pswd: %s\n", SC_TAG, (char *)event + 32);

        uint16_t pass_len = U16(s, 78);
        uint16_t start = (uint16_t)(pass_len + 1);
        uint16_t n = total < start ? 0 : (uint16_t)(total - 1 - pass_len);
        ak_memcpy(event + ((int)start - (int)pass_len - 1), data + start, n);
        LOG(3, "I (%d) %s: T|ssid: %s\n", SC_TAG, (char *)event);

        if (s[24] != 1 && s[68] == 1) {
            event[96] = 1;
            ak_memcpy(event + 97, addr2, 6);
        }
        event[108] = data[U16(s, 78)];
        U32(event, 104) = 1;
        U32(s, 0) = 6;

        r = (uint32_t)esp_wifi_set_promiscuous(false);
        if (r != 0)
            LOG(1, "E (%d) %s: promiscuous close fail\n", SC_TAG);

        ((ak_timer_fn)SLOT(g_osi_funcs_p, 228))(KissRes_ht20_timer);
        r = ((ak_timer_fn)SLOT(g_osi_funcs_p, 232))(KissRes_ht20_timer);
        if (event[0] != 0) {
            r = ((ak_event_fn)SLOT(g_osi_funcs_p, 180))(
                SC_EVENT, 2, event, sizeof event, UINT32_MAX);
        }
        return r;
    }

    if (state != 1 && state != 2)
        return r;

    uint8_t *ap = NULL;
    if (state == 2)
        ap = (uint8_t *)(uintptr_t)U32((uint8_t *)pAPListHead, 88);

    uint16_t code = (uint16_t)((U32(f, 44) & 0xfffu) - s[4]);
    unsigned seq = U16(f, 70) >> 4;
    if (f[48] == 136 && s[20] == 1) {
        uint16_t qos = U16(f, 72);
        if (U16(s, 22) != (uint16_t)((qos << 8) | (qos >> 8)))
            return r;
    }

    if (state == 1) {
        if (code > 63)
            return r;

        unsigned prev = U16(s, 32);
        if (seq <= prev) {
            U16(s, 32) = seq;
            return r;
        }
        if (seq != prev + 1) {
            U16(s, 70) = 0;
            U32(s, 72) = 0;
            U16(s, 76) = code;
            U16(s, 32) = seq;
            return r;
        }

        uint16_t x = U16(s, 72);
        uint16_t y = U16(s, 74);
        uint16_t z = U16(s, 76);
        U16(s, 32) = seq;
        U16(s, 70) = x;
        U16(s, 72) = y;
        U16(s, 74) = z;
        U16(s, 76) = code;

        r = y & 0xf0u;
        if (r != 0x10 || (x & 0xf0u) != 0)
            return r;
        r = 0x20;
        if ((z & 0xf0u) != r)
            return r;
        r = 0x30;
        if ((code & 0xf0u) != r || x == 0)
            return r;

        r = (uint8_t)(x << 4) | (y & 0xfu);
        U16(s, 26) = r > 127 ? r - 128 : r;
        unsigned total = U16(s, 26);
        if (total > 97) {
            U16(s, 70) = 0;
            U32(s, 72) = 0;
            U16(s, 76) = 0;
            return r;
        }

        (void)U16(s, 18); /* Offset 18 is the count of full four-byte groups. */
        s[34] = (uint8_t)((z << 4) | (code & 0xfu));
        unsigned groups = total >> 2;
        unsigned tail = total & 3u;
        if (tail == 0) {
            U16(s, 88) = 0;
            U16(s, 18) = groups;
        } else {
            U16(s, 18) = groups;
            U16(s, 28) = tail;
            U16(s, 88) = 1;
            ++groups;
        }

        if (SnifGlob[24] == 1)
            LOG(3, "I (%d) %s: T|retain: %d\n", SC_TAG, (int)U16(s, 28));

        for (unsigned i = 0; i < groups; ++i)
            U16(s, 30) = (uint16_t)(U16(s, 30) | (1u << (i & 31)));

        if (SnifGlob[24] == 1)
            LOG(3, "I (%d) %s: T|all: %d\n", SC_TAG, (int)U16(s, 26));

        U32(s, 0) = 2;
        U16(s, 32) = 0;
        return PTR_RESULT(ak_memset(s + 70, 0, 8));
    }

    if ((uint16_t)(code - 64) > 63)
        return r;

    unsigned prev = U16(s, 32);
    r = prev;
    if (seq <= prev) {
        U16(s, 32) = seq;
        return r;
    }

    uint16_t x = U16(s, 82);
    uint16_t y = U16(s, 84);
    uint16_t z = U16(s, 86);
    U16(s, 80) = x;
    U16(s, 82) = y;
    U16(s, 84) = z;
    U16(s, 86) = code;
    U16(s, 32) = seq;
    r = prev + 1;
    if (seq != r)
        return r;

    r = 0x50;
    if ((y & 0xf0u) != r || (x & 0xf0u) != 0x40 ||
        (z & 0xf0u) != 0x60 || (code & 0xf0u) != 0x70)
        return r;

    U16(s, 78) = ((x & 0xfu) << 4) | (y & 0xfu);
    r = esp_crc8(s + 78, 1);
    if (r != (uint32_t)((uint8_t)(U16(s, 84) << 4) + (U16(s, 86) & 0xfu)))
        return r;

    unsigned pass_len = U16(s, 78);
    if (pass_len > 64)
        goto clear_window;

    int remaining = (int)U16(s, 26) - (int)pass_len;
    if (remaining > 33) {
        U32(s, 80) = 0;
        U32(s, 84) = 0;
        U32(s, 0) = 1;
        return r;
    }
    if (remaining <= 1)
        return r;

    unsigned ssid_len = (uint8_t)(remaining - 1);
    if (SnifGlob[24] == 1)
        LOG(3, "I (%d) %s: T|ssid len %d\n", SC_TAG, (int)ssid_len);

    char *scan_ssid = (char *)(s + 35);
    for (; ap != NULL; ap = (uint8_t *)(uintptr_t)U32(ap, 88)) {
        const char *candidate = (const char *)(ap + 51);
        r = ak_strlen(candidate);
        if (r != ssid_len)
            continue;

        uint8_t expected = s[34];
        r = esp_crc8(candidate, ssid_len);
        if (r != expected)
            continue;

        size_t n = ak_strlen(candidate);
        r = (uint32_t)ak_memcmp(scan_ssid, candidate, n);
        if (r != 0) {
            n = ak_strlen(scan_ssid);
            ak_memset(scan_ssid, 0, n);
            n = ak_strlen(candidate);
            r = PTR_RESULT(ak_memcpy(scan_ssid, candidate, n));
        }

        uint8_t kind = s[24];
        if (kind == 0 || kind == 1) {
            r = (uint32_t)ak_memcmp(kind == 0 ? addr2 : addr1, ap, 6);
            if (r == 0) {
                if (SnifGlob[24] == 1)
                    LOG(3, "I (%d) %s: T|bssid same\n", SC_TAG);
                s[68] = 1;
                break;
            }
        }

        if (SnifGlob[24] == 1)
            LOG(3, "I (%d) %s: T|SSID: %s\n", SC_TAG, scan_ssid);
        s[68] = 0;
    }

    if (SnifGlob[24] == 1)
        LOG(3, "I (%d) %s: T|scan: %d\n", SC_TAG, (int)s[68]);

    if (s[68] == 1) {
        unsigned bytes = (unsigned)U16(s, 78) + 1;
        unsigned groups = bytes >> 2;
        unsigned tail = bytes & 3u;
        if (tail == 0) {
            U16(s, 88) = 0;
            U16(s, 28) = 0;
            U16(s, 18) = groups;
        } else {
            U16(s, 18) = groups;
            U16(s, 28) = tail;
            U16(s, 88) = 1;
            ++groups;
        }

        uint16_t mask = 0;
        for (uint8_t i = 0; i < groups; ++i)
            mask = (uint16_t)(mask | (1u << (i & 31)));
        U16(s, 30) = mask;
    }

    if (SnifGlob[24] == 1) {
        LOG(3, "I (%d) %s: T|index:%d, remain:%d\n",
            SC_TAG, (int)U16(s, 18), (int)U16(s, 28));
        LOG(3, "I (%d) %s: T|pass len: %d\n", SC_TAG, (int)U16(s, 78));
    }

    unsigned full_groups = U16(s, 18);
    U16(s, 32) = 0;
    U32(s, 0) = full_groups == 0 ? 4 : 3;

clear_window:
    U32(s, 80) = 0;
    U32(s, 84) = 0;
    return r;
}
