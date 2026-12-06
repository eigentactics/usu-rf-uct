/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void dbg_hmac_rxtx_statis_dump(void);

void dbg_hmac_statis_dump(uint32_t flags)
{
    if ((flags & 2u) != 0u)
        dbg_hmac_rxtx_statis_dump();
}
