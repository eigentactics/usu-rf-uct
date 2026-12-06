/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int lmacIsIdle(uint8_t);

int is_lmac_idle(void)
{
    int result;

    for (uint8_t ac = 0; ac < 5; ++ac) {
        result = lmacIsIdle(ac);
        if (result == 0)
            return 0;
    }

    return result;
}
