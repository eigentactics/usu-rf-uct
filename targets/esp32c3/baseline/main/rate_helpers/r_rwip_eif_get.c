/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *r_h4tl_eif_p;
extern uint8_t g_eif_api[];
extern void **r_plf_funcs_p;

typedef uint32_t eif_word __attribute__((__may_alias__));
typedef void (*plf_callback)(uint32_t, uint32_t, const char *, uint32_t);

uint32_t r_rwip_eif_get(uint32_t selector)
{
    if (selector != 0) {
        plf_callback callback = (plf_callback)r_plf_funcs_p[3];
        callback(selector, 0, "arch_main.c", UINT32_C(0x8d0));
        return 0;
    }

    const uint8_t *src = r_h4tl_eif_p;
    volatile eif_word *dst = (volatile eif_word *)(void *)g_eif_api;

    dst[0] = *(const volatile eif_word *)(src + 24);
    dst[1] = *(const volatile eif_word *)(src + 28);

    uint32_t word32 = *(const volatile eif_word *)(src + 32);
    uint32_t word36 = *(const volatile eif_word *)(src + 36);
    dst[3] = word32;
    dst[2] = word36;

    return (uint32_t)(uintptr_t)g_eif_api;
}
