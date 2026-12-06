/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

__attribute__((naked))
uint32_t _ZN3idf10TcpSession16OnSessionTimeoutEPv(void)
{
    /* Forward the incoming session pointer in a0 without changing ra. */
    __asm__("tail _ZN3idf10TcpSession5CloseEv");
}
