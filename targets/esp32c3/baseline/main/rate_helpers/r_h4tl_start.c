/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t h4tl_env[];

static uintptr_t load_le32(const unsigned char *p)
{
    return (uintptr_t)p[0]
         | ((uintptr_t)p[1] << 8)
         | ((uintptr_t)p[2] << 16)
         | ((uintptr_t)p[3] << 24);
}

uint32_t r_h4tl_start(void)
{
    const unsigned char *eif =
        (const unsigned char *)load_le32(h4tl_env);
    uint32_t (*start)(void) = (uint32_t (*)(void))load_le32(eif + 8);

    return start();
}
