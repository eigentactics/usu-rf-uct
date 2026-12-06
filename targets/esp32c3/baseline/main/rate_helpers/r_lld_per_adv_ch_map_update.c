/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_osi_funcs_p;
extern uint8_t lld_per_adv_env[];

typedef uint32_t env_word_t __attribute__((__may_alias__));
typedef void (*entry_hook_t)(void *, uint32_t);
typedef void (*exit_hook_t)(uint32_t);

uint32_t r_lld_per_adv_ch_map_update(void *activity, uint32_t channel_map)
{
    ((entry_hook_t)r_osi_funcs_p[5])(activity, channel_map);

    uint32_t offset = (uint32_t)(uintptr_t)activity << 2;
    uintptr_t slot = (uintptr_t)lld_per_adv_env + offset;
    uint8_t *env = (uint8_t *)(uintptr_t)*(const env_word_t *)slot;
    uint32_t status = 12;

    if (env != NULL && env[61] == 0) {
        void *(*volatile copy)(void *, const void *, size_t) = memcpy;
        copy(env + 52, (const void *)(uintptr_t)channel_map, 5);
        env[60] = 1;
        status = 0;
    }

    ((exit_hook_t)r_osi_funcs_p[6])(status);
    return status;
}
