/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * Bind these references to the original data in rf_coexist_hook.o.
 * If the anchors are local ELF symbols, expose link-visible aliases
 * at the same addresses and use those alias names in the declarations.
 */
extern const volatile uint16_t coex_state[5] __asm__("w59_rf_coexist_hook_LANCHOR0");
extern const volatile uint8_t coex_key[5] __asm__("w59_rf_coexist_hook_LANCHOR1");

uint32_t coex_hook_check_coex_schm_st(uint32_t key)
{
    for (unsigned int i = 0; i < 5; ++i) {
        if ((uint32_t)coex_key[i] == key && coex_state[i] != 0)
            return 1;
    }

    return 0;
}
