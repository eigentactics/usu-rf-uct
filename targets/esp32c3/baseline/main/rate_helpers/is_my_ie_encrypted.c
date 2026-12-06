/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_mesh_ie_crypto_funcs[8];

typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t is_my_ie_encrypted(void)
{
    const volatile alias_u32 *first =
        (const volatile alias_u32 *)(const volatile void *)&s_mesh_ie_crypto_funcs[0];

    if (*first == 0)
        return 0;

    const volatile alias_u32 *second =
        (const volatile alias_u32 *)(const volatile void *)&s_mesh_ie_crypto_funcs[4];

    return *second != 0;
}
