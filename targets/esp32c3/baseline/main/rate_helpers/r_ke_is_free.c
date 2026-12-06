/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_ke_is_free(void *ptr)
{
    const unsigned char *header =
        (const unsigned char *)((uintptr_t)ptr - 4u);
    uint32_t tag = (uint32_t)header[0] | ((uint32_t)header[1] << 8);

    return tag != UINT32_C(0x8338);
}
