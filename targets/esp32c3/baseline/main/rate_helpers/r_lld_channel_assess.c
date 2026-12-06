/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_lld_env;
extern void **r_plf_funcs_p;

/* The instructions address this symbol directly, without loading a pointer. */
extern const volatile int8_t sdk_cfg_priv_opts_bytes[]
    __asm__("sdk_cfg_priv_opts");

uint32_t r_lld_channel_assess(uint32_t channel, uint32_t increase,
                              uint32_t value)
{
    if (channel > 36u) {
        typedef uint32_t (*assert_callback_t)(uint32_t, const char *, uint32_t);
        assert_callback_t callback = (assert_callback_t)r_plf_funcs_p[2];
        return callback(0u, "lld.c", 1286u);
    }

    uint8_t *env = (uint8_t *)p_lld_env;
    volatile int8_t *score = (volatile int8_t *)(env + 148u + channel);
    int current = *score;

    if (increase != 0u) {
        if (current < sdk_cfg_priv_opts_bytes[22])
            *score = (int8_t)(current + 1);
    } else {
        if (current > sdk_cfg_priv_opts_bytes[25])
            *score = (int8_t)(current - 1);
    }

    uint32_t offset = channel << 2;
    *(volatile uint32_t *)(env + offset) = value;
    return offset;
}
