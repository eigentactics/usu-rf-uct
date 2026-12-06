/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

int wapi_check_uskid(uint8_t *, uint32_t)
    __asm__("wapi_check_uskid.constprop.0.isra.0");

int wapi_check_uskid(uint8_t *first, uint32_t second)
{
    uint32_t uskid = (uint32_t)(uintptr_t)first;

    if ((uskid & UINT32_C(0xfffffffe)) == 0)
        return 0;

    wifi_log(1u, 4u, 1u, "WAPI: %s: Invalid USKID (%d).",
             (const char *)(uintptr_t)second, (int)(int32_t)uskid);
    return -1;
}
