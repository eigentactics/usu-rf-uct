/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stddef.h>
#include <stdint.h>
#include "phy/phy_param.h"

/* Alternate C names keep the library calls from being folded into builtins. */
extern void *txcal_copy(void *, const void *, size_t) __asm__("memcpy");
extern void *txcal_fill(void *, int, size_t) __asm__("memset");

typedef uint16_t txcal_halfword __attribute__((__may_alias__));

static const uint8_t txcal_tables[104] __attribute__((__aligned__(4))) = {
    0x52, 0x52, 0x52, 0x52,
    0x7f, 0x7f, 0x7f, 0x6f, 0x5f, 0x4f, 0x77, 0x57,
    0x73, 0x53, 0x35, 0x23, 0x13, 0x12, 0x30, 0x20,
    0x10, 0x00, 0x00, 0x00,
    0x20, 0x00, 0x18, 0x00, 0x10, 0x00, 0x0c, 0x00,
    0x06, 0x00, 0x00, 0x00, 0xf9, 0xff, 0xf0, 0xff,
    0xe2, 0xff, 0xd7, 0xff, 0xcb, 0xff, 0xc1, 0xff,
    0xb2, 0xff, 0xa9, 0xff, 0x9d, 0xff, 0x92, 0xff,
    0x84, 0xff, 0x6c, 0xff,
    0x7f, 0x6f, 0x5f, 0x4f, 0x3f, 0x2f, 0x1f, 0x0f,
    0x0b, 0x07, 0x03, 0x02, 0x01, 0x00, 0x00, 0x00,
    0x20, 0x00, 0x1d, 0x00, 0x17, 0x00, 0x11, 0x00,
    0x09, 0x00, 0x00, 0x00, 0xf2, 0xff, 0xdb, 0xff,
    0xd1, 0xff, 0xc2, 0xff, 0xaa, 0xff, 0xa1, 0xff,
    0x94, 0xff, 0x7c, 0xff
};

static uint32_t txcal_read_le16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t txcal_sign_extend16(uint32_t value)
{
    return (value ^ UINT32_C(0x8000)) - UINT32_C(0x8000);
}

static volatile txcal_halfword *txcal_param16(size_t offset)
{
    return (volatile txcal_halfword *)(PHY_PARAM_BYTES + offset);
}

uint32_t txcal_gain_check(void)
{
    _Alignas(4) uint8_t work[144];
    volatile uint8_t *const param = PHY_PARAM_BYTES;
    uint32_t result = 0;

    txcal_copy(work + 24, txcal_tables + 4, 18);
    txcal_fill(work + 76, 0, 32);
    work[72] = 0x00;
    work[73] = 0x01;
    work[74] = 0x80;
    work[75] = 0x00;
    txcal_copy(work + 108, txcal_tables + 24, 36);
    txcal_copy(work + 8, txcal_tables + 60, 14);
    txcal_copy(work + 44, txcal_tables + 76, 28);

    for (size_t i = 0; i < 18; ++i) {
        volatile txcal_halfword *const dst = txcal_param16(68 + 2 * i);
        param[14 + i] = work[24 + i];
        *txcal_param16(32 + 2 * i) =
            (uint16_t)txcal_read_le16(work + 72 + 2 * i);

        uint32_t gain = txcal_sign_extend16(
            txcal_read_le16(work + 108 + 2 * i));
        *dst = (uint16_t)gain;
        gain -= *txcal_param16(78);
        *dst = (uint16_t)gain;
    }
    param[163] = 5;

    for (size_t i = 0; i < 14; ++i) {
        volatile txcal_halfword *const dst = txcal_param16(118 + 2 * i);
        param[104 + i] = work[8 + i];
        result = txcal_sign_extend16(txcal_read_le16(work + 44 + 2 * i));
        *dst = (uint16_t)result;
        result -= *txcal_param16(128);
        *dst = (uint16_t)result;
    }
    param[164] = 5;

    return result;
}
