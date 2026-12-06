/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

/* Use an alias to retain the external call even with builtins enabled. */
extern void *rwip_external_memcpy(void *, const void *, size_t)
    __asm__("memcpy");

uint32_t r_rwip_crypt_evt_handler(void)
{
    _Alignas(16) uint8_t result[16];

    ((void (*)(uint32_t))r_modules_funcs_p[236 / 4])(2);

    const void *source =
        ((const void *(*)(uint32_t))r_plf_funcs_p[188 / 4])(312);
    rwip_external_memcpy(result, source, sizeof result);

    return ((uint32_t (*)(uint32_t, uint8_t *))
            r_modules_funcs_p[824 / 4])(0, result);
}
