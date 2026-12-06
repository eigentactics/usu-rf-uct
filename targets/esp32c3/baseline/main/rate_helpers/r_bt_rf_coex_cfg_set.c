/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t bt_rf_coex_cfg_cb[];
extern void *bt_rf_coex_cfg_p;

/* Call the external symbol without compiler builtin substitution. */
extern void *coex_memcpy(void *, const void *, size_t) __asm__("memcpy");

uint32_t r_bt_rf_coex_cfg_set(uint32_t cfg)
{
    void *volatile *const published_cfg = &bt_rf_coex_cfg_p;

    *published_cfg = NULL;
    if (cfg == 0)
        return 0;

    void *result = coex_memcpy(bt_rf_coex_cfg_cb,
                               (const void *)(uintptr_t)cfg, 80);
    *published_cfg = bt_rf_coex_cfg_cb;
    return (uint32_t)(uintptr_t)result;
}
