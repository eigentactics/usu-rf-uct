/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

_Alignas(4) extern uint8_t coex_schm_env[64];
extern int coex_schm_lock(void);
extern int coex_schm_unlock(void);

int coex_schm_curr_phase_idx_set(int index)
{
    if (coex_schm_lock() != 0)
        return -1;

    const uint8_t *scheme;
    memcpy(&scheme, coex_schm_env, sizeof scheme);

    int result = -1;
    if (scheme != NULL) {
        uint16_t mode;
        memcpy(&mode, coex_schm_env + 6, sizeof mode);
        int phase_count = scheme[0];

        if (mode == 64 && index == phase_count)
            index = 0;
        if (index < phase_count) {
            coex_schm_env[4] = (uint8_t)index;
            result = 0;
        }
    }

    void (*callback)(int);
    memcpy(&callback, coex_schm_env + 20, sizeof callback);
    coex_schm_unlock();

    if (result == 0 && callback != NULL)
        callback(0);
    return result;
}
