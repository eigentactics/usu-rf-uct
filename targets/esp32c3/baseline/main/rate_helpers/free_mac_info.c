/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const uint8_t *g_osi_funcs_p;
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

typedef void (*osi_free_fn)(void *);

void free_mac_info(void *info)
{
    if (info == 0) {
        /* The disassembly does not include the bytes of .LANCHOR5.
           Replace this placeholder with the original literal for exact logging. */
        wifi_log(1u, 8u, 4u, "freed mac is NULL");
        return;
    }

    osi_free_fn release = *(const osi_free_fn *)(g_osi_funcs_p + 176u);
    release(info);
}
