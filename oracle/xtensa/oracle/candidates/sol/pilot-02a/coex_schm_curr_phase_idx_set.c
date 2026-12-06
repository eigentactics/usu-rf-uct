/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t coex_schm_env[64];
extern int coex_schm_lock(void);
extern int coex_schm_unlock(void);

typedef void (*phase_callback_t)(int);

int coex_schm_curr_phase_idx_set(int index)
{
    if (coex_schm_lock() != 0) {
        return -1;
    }

    int result = -1;
    const volatile uint8_t *scheme =
        *(const volatile uint8_t *const volatile *)(const void *)coex_schm_env;

    if (scheme != NULL) {
        uint16_t mode =
            *(const volatile uint16_t *)(const void *)(coex_schm_env + 6);
        int phase_count = scheme[0];

        if (mode == 64 && index == phase_count) {
            index = 0;
        }

        if (index < phase_count) {
            *(volatile uint8_t *)(coex_schm_env + 4) = (uint8_t)index;
            result = 0;
        }
    }

    phase_callback_t callback =
        *(phase_callback_t const volatile *)(const void *)(coex_schm_env + 20);
    (void)coex_schm_unlock();

    if (result == 0 && callback != NULL) {
        callback(0);
    }

    return result;
}
