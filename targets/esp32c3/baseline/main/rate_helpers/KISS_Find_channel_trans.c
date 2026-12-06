/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *pAPListHead;
extern void *pAKGuideGlob;
extern uint8_t SnifGlob[32];
extern void *SC_TAG;
extern void **g_osi_funcs_p;

extern uint32_t KISS_Find_channel_end(uint32_t);
extern void sc_channel_timer_cb(void *);

/* Use the external routines even when the length is a compile-time constant. */
extern int kiss_memcmp(const void *, const void *, size_t) __asm__("memcmp");
extern void *kiss_memmove(void *, const void *, size_t) __asm__("memmove");
extern void *kiss_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern void *kiss_memset(void *, int, size_t) __asm__("memset");

static uint16_t read16(const uint8_t *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static uint32_t read32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static void write16(uint8_t *p, uint16_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
}

static void write32(uint8_t *p, uint32_t value)
{
    write16(p, (uint16_t)value);
    write16(p + 2, (uint16_t)(value >> 16));
}

static int signed8(uint8_t value)
{
    return (int)value - ((value & 0x80u) ? 256 : 0);
}

static int signed16(uint16_t value)
{
    return (int)value - ((value & 0x8000u) ? 65536 : 0);
}

static int matches_sum_or_product(int value)
{
    unsigned masked = (uint16_t)value & 0xfffbu;
    return masked == 2u || masked == 0xfffau;
}

typedef void (*kiss_log_fn)(int, const void *, const char *, ...);
typedef uint32_t (*kiss_timestamp_fn)(void);

enum kiss_log_kind {
    KISS_LOG_RIGHT,
    KISS_LOG_STORED,
    KISS_LOG_FRAME,
    KISS_LOG_LOCK
};

static void kiss_log(enum kiss_log_kind kind, const uint8_t *frame_bssid)
{
    void **osi = g_osi_funcs_p;
    if (osi == NULL)
        return;

    kiss_log_fn log = (kiss_log_fn)osi[83];
    if (log == NULL)
        return;

    const void *tag = SC_TAG;
    uint32_t now = ((kiss_timestamp_fn)osi[85])();

    if (kind == KISS_LOG_LOCK) {
        log(3, tag, "I (%d) %s: iCh lock\n", (int)now, SC_TAG);
    } else if (kind == KISS_LOG_RIGHT) {
        const uint8_t *guide = pAKGuideGlob;
        const uint8_t *mac = guide + 17;
        log(3, tag, "I (%d) %s: right:%02x:%02x:%02x:%02x:%02x:%02x, rssi:%d\n",
            (int)now, SC_TAG, (unsigned)mac[0], (unsigned)mac[1],
            (unsigned)mac[2], (unsigned)mac[3], (unsigned)mac[4],
            (unsigned)mac[5], signed8(guide[16]));
    } else {
        const uint8_t *mac;
        const char *format;

        if (kind == KISS_LOG_STORED) {
            mac = (const uint8_t *)pAKGuideGlob + 17;
            format = "I (%d) %s: iBssid %02x:%02x:%02x:%02x:%02x:%02x\n";
        } else {
            mac = frame_bssid;
            format = "I (%d) %s: buf %02x:%02x:%02x:%02x:%02x:%02x\n";
        }

        log(3, tag, format, (int)now, SC_TAG, (unsigned)mac[0],
            (unsigned)mac[1], (unsigned)mac[2], (unsigned)mac[3],
            (unsigned)mac[4], (unsigned)mac[5]);
    }
}

uint32_t KISS_Find_channel_trans(uint32_t input)
{
    const uint8_t *head = pAPListHead;
    uint8_t *node = (uint8_t *)(uintptr_t)read32(head + 88);
    uint8_t channel = SnifGlob[1];
    uint8_t *guide = pAKGuideGlob;
    const uint8_t *frame = (const uint8_t *)(uintptr_t)input;

    if (guide[30] != channel) {
        uint8_t was_locked = guide[29];
        guide[30] = channel;
        if (was_locked == 1)
            return KISS_Find_channel_end(input);
    }

    const uint8_t *bssid = frame + 58;
    uint32_t result = input;

    while (node != NULL) {
        int comparison = kiss_memcmp(bssid, node, 6);
        result = (uint32_t)comparison;
        if (comparison == 0)
            break;
        node = (uint8_t *)(uintptr_t)read32(node + 88);
    }
    if (node == NULL)
        return result;

    unsigned length = read32(frame + 44) & 0xfffu;
    unsigned sequence = read16(frame + 70) >> 4;
    if ((uint16_t)(length - 64u) > 61u || read16(node + 24) == sequence)
        return 0;

    uint8_t *history = node + 16;
    result = (uint32_t)(uintptr_t)kiss_memmove(history, node + 18, 6);
    write16(node + 22, (uint16_t)length);
    write16(node + 24, (uint16_t)sequence);

    int delta[3];
    unsigned close = 0;
    unsigned positive = 0;

    for (unsigned i = 0; i < 3; ++i) {
        uint16_t difference = (uint16_t)(length - read16(history + 2 * i));
        delta[i] = signed16(difference);
        if ((uint16_t)(difference + 3u) <= 6u) {
            ++close;
            if (delta[i] > 0)
                ++positive;
        }
    }

    if (close != 3 ||
        !matches_sum_or_product(delta[0] + delta[1] + delta[2]) ||
        !matches_sum_or_product(delta[0] * delta[1] * delta[2]))
        /* Retail falls out of the delta loop (.L307 -> .L301) with a0 still
         * holding its 16-bit delta cursor: sp+40 advanced three halfwords,
         * sp+46 in its 96-byte frame, which is the caller's sp minus 50. */
        return (uint32_t)(uintptr_t)__builtin_frame_address(0) - 50u;

    int index = signed16((uint16_t)(read16(guide + 8) + 1u));
    write16(guide + 8, (uint16_t)index);
    write16(guide + (8 + 2 * index), (uint16_t)(length - 1u - positive));
    index = signed16(read16(guide + 8));

    if (index > 0) {
        int same_bssid = kiss_memcmp(guide + 17, bssid, 6) == 0;
        int old_rssi = signed8(guide[16]);
        int new_rssi = signed8(frame[0]);

        if (old_rssi < new_rssi || (!same_bssid && old_rssi == 0)) {
            if (!same_bssid)
                kiss_memcpy(guide + 17, bssid, 6);

            guide[16] = frame[0];
            uint8_t base_length = (uint8_t)read16(guide + (8 + 2 * index));
            guide[24] = channel;
            guide[25] = 0;
            guide[23] = base_length;
        }

        if (SnifGlob[24] == 1) {
            if (same_bssid) {
                kiss_log(KISS_LOG_STORED, NULL);
                kiss_log(KISS_LOG_FRAME, bssid);
            } else {
                kiss_log(KISS_LOG_RIGHT, NULL);
            }
        }

        guide = pAKGuideGlob;
        write16(guide + 8, 0);
        write16(node + 6, 0);
        write32(node + 8, 0);

        if (signed8(guide[16]) >= -59 || SnifGlob[26] == 1 ||
            SnifGlob[25] != 0)
            return KISS_Find_channel_end(input);

        sc_channel_timer_cb(NULL);
        guide = pAKGuideGlob;
        if (guide[28] != 1) {
            guide[28] = 1;
            guide[26] = channel;
            if (SnifGlob[24] == 1)
                kiss_log(KISS_LOG_LOCK, NULL);
        }
    }

    return (uint32_t)(uintptr_t)kiss_memset(history, 0, 8);
}
