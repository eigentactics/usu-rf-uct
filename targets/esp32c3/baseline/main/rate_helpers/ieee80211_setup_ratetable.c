/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"

extern void wifi_log(int, uint32_t, int, const char *, ...);
extern int __ctzsi2(uint32_t);

enum {
    RATE_TABLE_SIZE = 212,
    RATE_RECORD_SIZE = 16,
    RATE_CODE_OFFSET = 14,
    IF_MODE_FLAG = 405              /* set for selector 4; meaning not recovered */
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

/* Retail keeps the 11a template writable, in .data.ieee80211_11a_table (never written);
   the 11b and 11g templates are read-only. */
static uint8_t rate_table_11a[RATE_TABLE_SIZE] = {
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

/* The original reads rate_mask and g_ic.ap_vif a byte at a time. */
static uint32_t read_le32(const void *src)
{
    const uint8_t *p = src;
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

int ieee80211_setup_ratetable(struct net80211_vap *vap, uint8_t mode, uint8_t selector)
{
    uint8_t *table = g_osi_funcs_p->_wifi_zalloc(RATE_TABLE_SIZE);

    if (table == NULL) {
        wifi_log(1, 0x4000, 1, "setup rate: out of memory!");
        return 257;
    }

    uint8_t *iface = (uint8_t *)vap;
    if (vap == NULL) {
        wifi_log(1, 0x0800, 1, "%s %d\n", "ieee80211_phy.c", 415);
        for (;;) {
        }
    }

    vap->lr_rate_count = 2;
    vap->lr_rates[0] = 32;
    vap->lr_rates[1] = 33;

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

    uint32_t configured_mask = read_le32(&vap->rate_mask);
    if (configured_mask != 0)
        mask &= configured_mask;

    vap->rate_count = 0;
    while (mask != 0) {
        unsigned bit = (unsigned)__ctzsi2(mask);
        uint8_t count = vap->rate_count;

        vap->rate_count = (uint8_t)(count + 1);
        vap->rates[count] =
            table[(bit + 1) * RATE_RECORD_SIZE + RATE_CODE_OFFSET];
        mask &= ~(UINT32_C(1) << bit);
    }

    if (read_le32(&g_ic.ap_vif) == (uintptr_t)vap)
        g_ic.beacon_update_pending = 1;

    g_osi_funcs_p->_free(table);
    return 0;
}
