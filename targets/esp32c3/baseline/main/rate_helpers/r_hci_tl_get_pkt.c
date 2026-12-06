/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t hci_tl_env[];

typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t r_hci_tl_get_pkt(void)
{
    return *(const volatile alias_u32 *)(hci_tl_env + 40);
}
