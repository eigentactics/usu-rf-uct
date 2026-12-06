/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_second_netif[];

typedef uint32_t alias_uint32_t __attribute__((__may_alias__));

uint32_t esp_openthread_get_second_netif(void)
{
    return *(const alias_uint32_t *)s_second_netif;
}
