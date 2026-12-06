/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t _ZL10g_resolver[];

typedef uint32_t resolver_word_t __attribute__((__may_alias__));

uint32_t otPlatDnsIsUpstreamQueryAvailable(void)
{
    return *(const resolver_word_t *)(const void *)_ZL10g_resolver != 0;
}
