/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "pp/trc.h"

/* Retail calls libgcc for the bit scan. */
extern int __ctzsi2(unsigned int);

struct trc *rc_get_trc(uint8_t ifx, const uint8_t *addr)
{
    uint32_t mask = trc_ctl.ifx_mask[ifx];

    while (mask != 0) {
        unsigned int index = (unsigned int)__ctzsi2(mask);
        struct trc *trc = g_per_conn_trc[index];

        if (memcmp(trc->addr, addr, sizeof trc->addr) == 0)
            return trc;
        mask &= ~(UINT32_C(1) << index);
    }
    return NULL;
}
