/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_modules_funcs_p;

/* The relocation addresses the symbol itself, not a pointer stored there. */
extern const uint16_t sdk_cfg_priv_opts_words[]
    __asm__("sdk_cfg_priv_opts");

typedef uint32_t (*timer_clear_fn)(uint32_t, uint32_t);
typedef uint32_t (*timer_set_fn)(uint32_t, uint32_t, uint32_t);

uint32_t esp_ble_enable_ch_assess(uint32_t enable, uint32_t start_timer)
{
    uint8_t *env = p_llm_env;
    env[217] = (uint8_t)(enable != 0);

    void **modules = r_modules_funcs_p;
    if (start_timer != 0) {
        env[34] = 0;
        uint32_t delay = (uint32_t)sdk_cfg_priv_opts_words[8] * 100u;
        return ((timer_set_fn)modules[49])(4u, 0u, delay);
    }

    uint32_t result = ((timer_clear_fn)modules[46])(4u, 0u);
    env = p_llm_env;
    env[34] = 1;
    return result;
}
