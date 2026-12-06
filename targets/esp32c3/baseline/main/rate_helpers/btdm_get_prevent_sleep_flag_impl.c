/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t rwip_env[];

typedef uint16_t alias_u16 __attribute__((__may_alias__));

uint32_t btdm_get_prevent_sleep_flag_impl(void)
{
    return *(const volatile alias_u16 *)(rwip_env + 0x16);
}
