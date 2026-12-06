/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern const void *bt_rf_coex_get_dft_cfg(void);
extern uint8_t s_coex_dynamic_pti_en[];
extern void **r_modules_funcs_p;

/* Keep the external memcpy call instead of allowing builtin expansion. */
extern void *coex_cfg_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t (*coex_cfg_overwrite_fn)(void *);

uint32_t bt_rf_coex_cfg_overwrite(void)
{
    _Alignas(16) uint32_t cfg[20];
    const void *defaults = bt_rf_coex_get_dft_cfg();

    coex_cfg_memcpy(cfg, defaults, sizeof cfg);

    if (s_coex_dynamic_pti_en[0] == 0) {
        for (size_t i = 11; i < 17; ++i)
            cfg[i] = 0;
    }

    return ((coex_cfg_overwrite_fn)r_modules_funcs_p[96])(cfg);
}
