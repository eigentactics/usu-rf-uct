/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *pAkDiret;
extern void **g_osi_funcs_p;

uint32_t KISS_Free_Glob_Diret(void)
{
    void *ptr = pAkDiret;
    if (ptr == 0)
        return 0;

    /* The original returns the value left in a0 by the callback. */
    uint32_t (*release)(void *) =
        (uint32_t (*)(void *))g_osi_funcs_p[44];
    uint32_t result = release(ptr);
    pAkDiret = 0;
    return result;
}
