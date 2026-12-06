/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

extern void **g_osi_funcs_p;
extern int net80211_printf(const char *, ...);

int wifi_osi_funcs_register(void *funcs)
{
    uint32_t version;
    uint32_t magic;

    if (g_osi_funcs_p != NULL)
        return 0;

    if (funcs == NULL) {
        puts("OS adapter function is NULL");
        return 258;
    }

    memcpy(&version, funcs, sizeof version);
    if (version != UINT32_C(9)) {
        net80211_printf("OS adapter function version error! Version %d is expected, but it is %x\n",
                        9u, (unsigned int)version);
        return 258;
    }

    memcpy(&magic, (const unsigned char *)funcs + 476, sizeof magic);
    if (magic != UINT32_C(0xdeadbeaf)) {
        net80211_printf("OS adapter function magic error! Magic %d is expected, but it is %x\n",
                        0xdeadbeafu, (unsigned int)magic);
        return 258;
    }

    g_osi_funcs_p = funcs;
    return 0;
}
