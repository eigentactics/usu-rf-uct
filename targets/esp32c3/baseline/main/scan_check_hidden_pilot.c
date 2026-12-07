/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * C3_REPLACE_SCAN_CHECK_HIDDEN pilot only: count calls during a stock scan, so the board shows the
 * replacement was used. That build compiles scan_check_hidden.c with -Dscan_check_hidden=scan_check_hidden_body and this
 * wrapper owns the symbol; the body's code is unchanged (the graded .text, see
 * tools/test_scan_queue_abi.py). Default and leaf-campaign builds link the body directly.
 */
#include <stdatomic.h>
#include <stdint.h>

#include "scan_check_hidden.h"

int scan_check_hidden_body(const uint8_t *element);

static _Atomic uint32_t calls;

int scan_check_hidden(const uint8_t *element)
{
    atomic_fetch_add_explicit(&calls, 1, memory_order_relaxed);
    return scan_check_hidden_body(element);
}

uint32_t scan_check_hidden_call_count(void)
{
    return atomic_load_explicit(&calls, memory_order_relaxed);
}
