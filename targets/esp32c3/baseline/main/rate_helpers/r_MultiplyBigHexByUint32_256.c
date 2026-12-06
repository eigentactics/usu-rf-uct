/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint32_t (*module_fn)(void *);

uint32_t r_MultiplyBigHexByUint32_256(void *input, uint32_t multiplier,
                                     void *output)
{
    const unsigned char *src = input;
    unsigned char *dst = output;
    uint32_t carry = 0;

    for (int offset = 32; offset >= 0; offset -= 2) {
        uint32_t limb = *(const alias_u16 *)(src + offset);
        uint32_t sum = limb * multiplier + carry;
        *(alias_u16 *)(dst + offset) = (uint16_t)sum;
        carry = sum >> 16;
    }

    uint32_t leading = 0;
    while (leading < 17 && *(const alias_u16 *)(dst + 2 * leading) == 0)
        ++leading;

    *(alias_u32 *)(dst + 36) = 17 - leading;
    *(alias_u32 *)(dst + 40) = *(const alias_u32 *)(src + 40);

    return ((module_fn)r_modules_funcs_p[234])(output);
}
