/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

static uint32_t mac_low_word(const unsigned char *mac)
{
    return (uint32_t)mac[0]
         | ((uint32_t)mac[1] << 8)
         | ((uint32_t)mac[2] << 16)
         | ((uint32_t)mac[3] << 24);
}

uint32_t is_self_mac_greater(void *self, void *other,
                             uint32_t unused2, uint32_t unused3)
{
    const unsigned char *a = self;
    const unsigned char *b = other;

    (void)unused2;
    (void)unused3;

    if (!a || !b)
        return 0;

    uint32_t a_high = (uint32_t)a[4] | ((uint32_t)a[5] << 8);
    uint32_t b_high = (uint32_t)b[4] | ((uint32_t)b[5] << 8);

    if (a_high > b_high)
        return 1;

    /* Compare the low words as signed values even if a_high < b_high. */
    uint32_t a_low = mac_low_word(a);
    uint32_t b_low = mac_low_word(b);
    return (a_low ^ UINT32_C(0x80000000)) >
           (b_low ^ UINT32_C(0x80000000));
}
