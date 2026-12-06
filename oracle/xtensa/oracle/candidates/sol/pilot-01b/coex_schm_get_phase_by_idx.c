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

    const uint8_t *scheme;
    memcpy(&scheme, coex_schm_env, sizeof scheme);

    const uint8_t *phase = NULL;
    if (scheme != NULL && index < scheme[0]) {
        // Address arithmetic wraps at the target pointer width, even for negative indices.
        phase = (const uint8_t *)((uintptr_t)scheme + 2u + (uintptr_t)index * 4u);
    }

    coex_schm_unlock();
    return phase;
}
