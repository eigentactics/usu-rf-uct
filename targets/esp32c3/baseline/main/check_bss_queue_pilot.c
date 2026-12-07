/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * C3_REPLACE_CHECK_BSS_QUEUE pilot only: count calls during a stock scan, so the board shows the
 * replacement was used. That build compiles check_bss_queue.c with -Dcheck_bss_queue=check_bss_queue_body and this
 * wrapper owns the symbol; the body's code is unchanged (the graded .text, see
 * tools/test_scan_queue_abi.py). Default and leaf-campaign builds link the body directly.
 */
#include <stdatomic.h>
#include <stdint.h>

#include "check_bss_queue.h"

int check_bss_queue_body(const uint8_t *bssid);

static _Atomic uint32_t calls;

int check_bss_queue(const uint8_t *bssid)
{
    atomic_fetch_add_explicit(&calls, 1, memory_order_relaxed);
    return check_bss_queue_body(bssid);
}

uint32_t check_bss_queue_call_count(void)
{
    return atomic_load_explicit(&calls, memory_order_relaxed);
}
