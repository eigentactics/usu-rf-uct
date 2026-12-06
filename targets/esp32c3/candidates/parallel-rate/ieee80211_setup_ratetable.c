/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void wifi_log(int, uint32_t, int, const char *, ...);
extern uint8_t g_ic[];
extern const uint8_t *g_osi_funcs_p;
extern int __ctzsi2(uint32_t);

typedef void *(*osi_alloc_fn)(size_t);
typedef void (*osi_free_fn)(void *);

enum {
    RATE_TABLE_SIZE = 212,
    RATE_RECORD_SIZE = 16,
    RATE_CODE_OFFSET = 14,
    IF_RATE_COUNT = 341,
    IF_RATES = 342,
    IF_MODE_FLAG = 405,
    IF_RATE_MASK = 416,
    IC_INTERFACE = 20,
    IC_RATES_READY = 532,
    OSI_ALLOC = 372,
    OSI_FREE = 176
};

/* Each row below is one 16-byte record in target byte order. */
#define CCK_ROWS(first_control, second_control)                             \
    0x00,0x00,0x00,0x00, 0x7c,0x15,0x00,0x00, 0x04,0x02,0x8b,first_control,  0xdf,0x00,0x7f,0x00, \
    0x00,0x00,0x00,0x00, 0xf8,0x2a,0x00,0x00, 0x04,0x03,0x96,second_control, 0xd5,0x00,0x75,0x00, \
    0x00,0x00,0x00,0x00, 0xe8,0x03,0x00,0x00, 0x00,0x00,0x82,0x00,          0x3a,0x01,0x3a,0x01, \
    0x00,0x00,0x00,0x00, 0xd0,0x07,0x00,0x00, 0x04,0x01,0x84,0x01,          0x02,0x01,0xa2,0x00

#define OFDM_ROWS                                                         \
    0x01,0x00,0x00,0x00, 0x70,0x17,0x00,0x00, 0x00,0x0b,0x0c,0x04, 0x3c,0x00,0x3c,0x00, \
    0x01,0x00,0x00,0x00, 0xe0,0x2e,0x00,0x00, 0x00,0x0a,0x18,0x06, 0x30,0x00,0x30,0x00, \
    0x01,0x00,0x00,0x00, 0xc0,0x5d,0x00,0x00, 0x00,0x09,0x30,0x08, 0x2c,0x00,0x2c,0x00, \
    0x01,0x00,0x00,0x00, 0x80,0xbb,0x00,0x00, 0x00,0x08,0x60,0x08, 0x2c,0x00,0x2c,0x00, \
    0x01,0x00,0x00,0x00, 0xf0,0xd2,0x00,0x00, 0x00,0x0c,0x6c,0x08, 0x2c,0x00,0x2c,0x00, \
    0x01,0x00,0x00,0x00, 0x28,0x23,0x00,0x00, 0x00,0x0f,0x12,0x04, 0x3c,0x00,0x3c,0x00, \
    0x01,0x00,0x00,0x00, 0x50,0x46,0x00,0x00, 0x00,0x0e,0x24,0x06, 0x30,0x00,0x30,0x00, \
    0x01,0x00,0x00,0x00, 0xa0,0x8c,0x00,0x00, 0x00,0x0d,0x48,0x08, 0x2c,0x00,0x2c,0x00

static const uint8_t rate_table_11a[RATE_TABLE_SIZE] = {
    12, [0x54] = OFDM_ROWS
};

static const uint8_t rate_table_11b[RATE_TABLE_SIZE] = {
    4, [0x14] = CCK_ROWS(0x01, 0x01)
};

static const uint8_t rate_table_11g[RATE_TABLE_SIZE] = {
    12, [0x14] = CCK_ROWS(0x02, 0x03), OFDM_ROWS
};

#undef CCK_ROWS
#undef OFDM_ROWS

/* Read a function pointer's representation without an aliasing cast. */
static void read_osi_slot(void *out, size_t offset, size_t size)
{
    unsigned char *dst = out;
    const uint8_t *src = g_osi_funcs_p + offset;

    for (size_t i = 0; i < size; ++i)
        dst[i] = src[i];
}

static uint32_t read_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

int ieee80211_setup_ratetable(uint8_t *iface, uint8_t mode, uint8_t selector)
{
    osi_alloc_fn allocate;
    read_osi_slot(&allocate, OSI_ALLOC, sizeof allocate);
    uint8_t *table = allocate(RATE_TABLE_SIZE);

    if (table == NULL) {
        wifi_log(1, 0x4000, 1, "setup rate: out of memory!");
        return 257;
    }

    if (iface == NULL) {
        wifi_log(1, 0x0800, 1, "%s %d\n", "ieee80211_phy.c", 415);
        for (;;) {
        }
    }

    iface[406] = 2;
    iface[407] = 32;
    iface[408] = 33;

    const uint8_t *template;
    uint32_t mask;

    if (selector == 1) {
        template = rate_table_11b;
        mask = 0x00f;
    } else {
        if (selector == 4)
            iface[IF_MODE_FLAG] = 1;

        if (mode == 2) {
            template = rate_table_11a;
            mask = 0xff0;
        } else {
            template = rate_table_11g;
            mask = 0xfff;
        }
    }
    memcpy(table, template, RATE_TABLE_SIZE);

    uint32_t configured_mask = read_le32(iface + IF_RATE_MASK);
    if (configured_mask != 0)
        mask &= configured_mask;

    iface[IF_RATE_COUNT] = 0;
    while (mask != 0) {
        unsigned bit = (unsigned)__ctzsi2(mask);
        uint8_t count = iface[IF_RATE_COUNT];

        iface[IF_RATE_COUNT] = (uint8_t)(count + 1);
        iface[IF_RATES + count] =
            table[(bit + 1) * RATE_RECORD_SIZE + RATE_CODE_OFFSET];
        mask &= ~(UINT32_C(1) << bit);
    }

    if (read_le32(g_ic + IC_INTERFACE) == (uintptr_t)iface)
        g_ic[IC_RATES_READY] = 1;

    osi_free_fn release;
    read_osi_slot(&release, OSI_FREE, sizeof release);
    release(table);
    return 0;
}
