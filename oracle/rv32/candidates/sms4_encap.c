/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t sms4[];

typedef uint32_t u32_alias __attribute__((__may_alias__));
typedef uint16_t u16_alias __attribute__((__may_alias__));

/* Use a non-builtin C name so the external memcpy call is retained. */
extern void *sms4_copy(void *, const void *, size_t) __asm__("memcpy");

static inline uint32_t load32(const volatile void *p)
{
    return *(const volatile u32_alias *)p;
}

static inline uint16_t load16(const volatile void *p)
{
    return *(const volatile u16_alias *)p;
}

static inline void store32(volatile void *p, uint32_t v)
{
    *(volatile u32_alias *)p = v;
}

static inline void store16(volatile void *p, uint16_t v)
{
    *(volatile u16_alias *)p = v;
}

int sms4_encap(uint8_t *key, uint8_t *buf, uint8_t keyid)
{
    static const uint8_t suffix[] = "6\\6\\6\\6\\";

    if (buf == NULL)
        return 0;

    uint8_t *desc = (uint8_t *)(uintptr_t)load32(buf + 4);
    uint32_t overhead = load32(sms4 + 1);
    uint32_t data_addr = load32(desc + 4);
    uint16_t len = load16(buf + 22);
    data_addr -= overhead;

    const uint8_t *flags_addr = (const uint8_t *)(uintptr_t)load32(buf + 44);
    store32(desc + 4, data_addr);
    uint32_t flags = load32(flags_addr);
    store16(buf + 22, (uint16_t)(len + overhead));

    uint32_t hi = load32(key + 156);
    uint32_t lo = load32(key + 152);
    uint32_t next = lo + ((flags & 2u) ? 1u : 2u);
    store32(key + 156, hi + (uint32_t)(next < lo));
    store32(key + 152, next);

    volatile uint8_t *out = (volatile uint8_t *)(uintptr_t)data_addr;
    const volatile uint8_t *k = key;

    out[0] = keyid;
    out[1] = 0;
    out[2] = (uint8_t)load32(k + 152);
    out[3] = (uint8_t)(load32(k + 152) >> 8);
    out[4] = (uint8_t)load16(k + 154);
    out[5] = k[155];
    out[6] = (uint8_t)load32(k + 156);
    out[7] = (uint8_t)(load32(k + 156) >> 8);
    out[8] = (uint8_t)load16(k + 158);
    out[9] = k[159];

    sms4_copy((void *)(out + 10), suffix, 8);
    return 1;
}
