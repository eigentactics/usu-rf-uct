/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_llc_llcp_pdu_handler_end(void)
{
    register uint32_t result __asm__("a0");

    /* The original is a bare ret, so a0 is left unchanged. */
    __asm__ volatile ("" : "=r"(result));
    return result;
}
