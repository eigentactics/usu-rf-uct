/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t _ZL10g_resolver[];

__attribute__((naked))
uint32_t otPlatDnsStartUpstreamQuery(void)
{
    /* Keep the incoming query and message arguments in a1 and a2. */
    __asm__(
        "lui a5, %hi(_ZL10g_resolver)\n\t"
        "lw a0, %lo(_ZL10g_resolver)(a5)\n\t"
        "beqz a0, 1f\n\t"
        "tail _ZN8Resolver5QueryEP22otPlatDnsUpstreamQueryPK9otMessage\n"
        "1:\n\t"
        "ret\n\t"
    );
}
