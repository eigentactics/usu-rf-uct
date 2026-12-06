/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void fill_txaddr(void *, void *, uint32_t, uint32_t, uint32_t);
extern uint32_t fill_txdataframe(uint32_t, uint32_t, uint32_t, uint32_t,
                                 uint32_t, uint32_t *, uint32_t *);

typedef uint32_t tx_word __attribute__((__may_alias__));

static uint32_t load_le16(const volatile uint8_t *p)
{
    uint32_t hi = p[1];
    uint32_t lo = p[0];
    return lo | (hi << 8);
}

static uint32_t load_le32(const volatile uint8_t *p)
{
    uint32_t lo = load_le16(p);
    uint32_t b2 = p[2];
    uint32_t b3 = p[3];
    return lo | (b2 << 16) | (b3 << 24);
}

uint32_t fill_txbeacon(void *arg0, void *arg1, uint32_t arg2,
                       uint32_t arg3, uint32_t arg4)
{
    static const uint32_t header[] = {
        0x53450700u, 0x36323850u, 0x82080136u, 0x0c968b84u,
        0x03241812u, 0x04050b01u, 0x00000200u, 0x48300432u,
        0x88dd6c60u, 0xff34fe18u
    };
    uint32_t scratch[2];

    fill_txaddr(arg0, arg1, arg2, arg3, arg4);
    uint32_t base = fill_txdataframe(6u, 212u, UINT32_MAX, 0xffffu, 0u,
                                    &scratch[0], &scratch[1]);
    volatile tx_word *out = (volatile tx_word *)(uintptr_t)base;

    for (unsigned i = 0; i < sizeof header / sizeof header[0]; ++i)
        out[i] = header[i];

    uint32_t b1 = *(const volatile uint8_t *)arg1;
    uint32_t b0 = *(const volatile uint8_t *)arg0;
    uint32_t b2 = *(const volatile uint8_t *)(uintptr_t)arg2;
    out[10] = 0xff000000u | (b2 << 16) | (b1 << 8) | b0;

    const volatile uint8_t *bytes = (const volatile uint8_t *)(uintptr_t)arg4;
    out[11] = load_le32(bytes);
    out[12] = load_le32(bytes + 4);
    out[13] = load_le32(bytes + 8);
    out[14] = 0x55550000u | load_le16(bytes + 12);
    out[15] = 0x55555555u;

    const volatile tx_word *src = (const volatile tx_word *)(uintptr_t)arg3;
    for (unsigned i = 0; i < 27u; ++i)
        out[16u + i] = src[i];

    return base + 64u;
}
