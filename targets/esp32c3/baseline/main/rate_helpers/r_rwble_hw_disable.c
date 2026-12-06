/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *sdk_cfg_priv_opts;

uint32_t r_rwble_hw_disable(uint32_t mode)
{
    if (mode == UINT32_C(2)) {
        volatile uint32_t *const control =
            (volatile uint32_t *)(uintptr_t)UINT32_C(0x60031000);

        *control = *control & ~UINT32_C(0x100);
        *control = *control | UINT32_C(0x80000000);

        while ((*control & UINT32_C(0x80000000)) != 0) {
        }

        *(volatile uint32_t *)(uintptr_t)UINT32_C(0x6003100c) = 0;
        *(volatile uint32_t *)(uintptr_t)UINT32_C(0x60031018) = UINT32_MAX;

        /* The relocation uses the symbol's address, not its pointer value. */
        if (*(const volatile unsigned char *)
                ((uintptr_t)&sdk_cfg_priv_opts + 0x45u) != 0) {
            volatile uint32_t *const extra_control =
                (volatile uint32_t *)(uintptr_t)UINT32_C(0x600312d8);
            *extra_control = *extra_control | UINT32_C(0x80000000);
        }
    }

    return mode;
}
