/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t lld_scan_sync_env[];
extern void **r_plf_funcs_p;
extern void **r_osi_funcs_p;
extern void **r_modules_funcs_p;

/* Keep this as a call to the external memcpy symbol. */
extern void *scan_sync_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint8_t *scan_env_ptr __attribute__((__may_alias__));

uint32_t r_lld_scan_create_sync(uint32_t a0, uint32_t a1, uint32_t a2,
                                uint32_t a3, uint32_t a4, uint32_t a5)
{
    scan_env_ptr volatile *const env =
        (scan_env_ptr volatile *)(void *)lld_scan_sync_env;
    const uint32_t payload[2] = {a4, a5};
    uint8_t *sync;

    if (*env != NULL)
        ((void (*)(uint32_t, const char *, uint32_t))r_plf_funcs_p[2])
            (0, "lld_scan.c", 3398);

    ((void (*)(void))r_osi_funcs_p[5])();
    sync = ((uint8_t *(*)(uint32_t, uint32_t))r_modules_funcs_p[72])(10, 0);
    *env = sync;

    sync[0] = (uint8_t)a0;
    sync[1] = (uint8_t)a1;
    sync[2] = (uint8_t)a2;
    sync[3] = (uint8_t)a3;
    scan_sync_memcpy(sync + 4, payload, 6);

    ((void (*)(void))r_osi_funcs_p[6])();
    return 0;
}
