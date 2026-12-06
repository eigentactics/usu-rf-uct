/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *pAPListHead;
extern void *pAPListTral;
extern void **g_osi_funcs_p;

uint32_t sc_free_sniffer_glob(void)
{
    void *node = pAPListHead;

    while (node != 0) {
        void *next;
        __builtin_memcpy(&next, (const unsigned char *)node + 88, sizeof next);
        pAPListTral = next;

        ((void (*)(void *))g_osi_funcs_p[44])(node);
        node = pAPListTral;
    }

    pAPListTral = 0;
    pAPListHead = 0;
    return 0;
}
