/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_osi_funcs_p;
extern void *xphyQueue;

uint32_t ppMessageInQ(void)
{
    typedef uint32_t (*queue_query_fn)(void *);
    void **osi = g_osi_funcs_p;
    void *queue = xphyQueue;

    return ((queue_query_fn)osi[30])(queue);
}
