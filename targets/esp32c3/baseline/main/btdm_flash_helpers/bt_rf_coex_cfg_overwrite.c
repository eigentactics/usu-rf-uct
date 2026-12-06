/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * These references must resolve to the original data objects. If the
 * archive's anchor labels are local, expose them when linking this unit.
 */
extern const uint8_t coex_cfg_template[80] __asm__("w59_rf_coexist_LANCHOR1");
extern const volatile uint8_t coex_cfg_flag __asm__("w59_rf_coexist_LANCHOR0");

/* Use a distinct C identifier so the compiler preserves the memcpy call. */
extern void *coex_copy(void *, const void *, size_t) __asm__("memcpy");
extern uintptr_t r_bt_rf_coex_cfg_set(void *);

uintptr_t bt_rf_coex_cfg_overwrite(void)
{
    _Alignas(16) uint32_t cfg[20];

    coex_copy(cfg, coex_cfg_template, sizeof cfg);

    if (coex_cfg_flag == 0) {
        volatile uint32_t *words = cfg;
        words[11] = 0;
        words[12] = 0;
        words[13] = 0;
        words[14] = 0;
        words[15] = 0;
        words[16] = 0;
    }

    return r_bt_rf_coex_cfg_set(cfg);
}
