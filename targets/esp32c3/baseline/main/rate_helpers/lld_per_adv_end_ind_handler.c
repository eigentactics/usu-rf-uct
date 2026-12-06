/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;

typedef void (*per_adv_end_callback_t)(uint32_t, uint32_t);

static uint8_t *per_adv_state_byte(const void *message)
{
    uint32_t index = *(const uint8_t *)message;
    const uint8_t *p = (const uint8_t *)p_llm_env + 8;
    uint32_t base = (uint32_t)p[0]
                  | ((uint32_t)p[1] << 8)
                  | ((uint32_t)p[2] << 16)
                  | ((uint32_t)p[3] << 24);

    return (uint8_t *)(uintptr_t)base + 68u * index + 64u;
}

uint32_t lld_per_adv_end_ind_handler(uint32_t unused, void *message)
{
    (void)unused;

    if (*per_adv_state_byte(message) == 13u) {
        per_adv_end_callback_t callback =
            (per_adv_end_callback_t)r_ip_funcs_p[302];

        callback(0x2040u, 0u);

        /* Reload the index and environment after the callback. */
        *per_adv_state_byte(message) = 10u;
    }

    return 0u;
}
