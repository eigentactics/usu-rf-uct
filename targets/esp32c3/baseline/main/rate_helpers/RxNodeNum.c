/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t wDevCtrl[56];

static inline uint32_t load_le32(const unsigned char *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t RxNodeNum(void)
{
    uint32_t addr = load_le32(wDevCtrl);
    uint8_t count = 0;

    while (addr != 0) {
        const unsigned char *node = (const unsigned char *)(uintptr_t)addr;
        uint32_t flags = load_le32(node);

        if (flags & (UINT32_C(1) << 30))
            count = 0;
        else
            count = (uint8_t)(count + 1);

        addr = load_le32(node + 8);
    }

    return count;
}
