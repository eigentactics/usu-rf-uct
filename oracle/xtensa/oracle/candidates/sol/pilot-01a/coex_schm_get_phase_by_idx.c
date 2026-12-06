/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

_Alignas(4) extern uint8_t coex_schm_env[64];
extern int coex_schm_lock(void);
extern int coex_schm_unlock(void);

const uint8_t *coex_schm_get_phase_by_idx(int index)
{
    if (coex_schm_lock() != 0)
        return NULL;

    uint32_t scheme_address;
    memcpy(&scheme_address, coex_schm_env, sizeof scheme_address);

    const uint8_t *phase = NULL;
    if (scheme_address != 0) {
        const volatile uint8_t *scheme =
            (const volatile uint8_t *)(uintptr_t)scheme_address;
        int phase_count = *scheme;

        if (index < phase_count) {
            /* Xtensa address arithmetic wraps at 32 bits, even for negative indices. */
            uint32_t phase_address =
                scheme_address + (uint32_t)index * UINT32_C(4) + UINT32_C(2);
            phase = (const uint8_t *)(uintptr_t)phase_address;
        }
    }

    (void)coex_schm_unlock();
    return phase;
}
