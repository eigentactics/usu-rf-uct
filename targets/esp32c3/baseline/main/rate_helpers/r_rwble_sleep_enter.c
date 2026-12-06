/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern volatile uint32_t rwble_env_words[] __asm__("rwble_env");
extern const volatile uint8_t sdk_cfg_priv_opts_bytes[]
    __asm__("sdk_cfg_priv_opts");
extern void **volatile r_plf_funcs_p;

uint32_t r_rwble_sleep_enter(void)
{
    volatile uint32_t *const regs =
        (volatile uint32_t *)(uintptr_t)0x60031000u;
    volatile uint32_t *const status = &regs[0x2d8u / 4u];

    typedef uint32_t (*read_fn)(void);
    typedef uint32_t (*step_fn)(uint32_t);

    rwble_env_words[0] = regs[0x0cu / 4u];
    regs[0x0cu / 4u] = 0;
    regs[0x18u / 4u] = UINT32_MAX;

    if (sdk_cfg_priv_opts_bytes[0x45u] != 0) {
        while ((*status & 0x3e0u) != 0) {
            uint32_t value = *status;
            *status = value | 1u;
        }
    }

    void *volatile *table = r_plf_funcs_p;
    uint32_t saved = ((read_fn)table[30])();

    table = r_plf_funcs_p;
    rwble_env_words[1] = saved;
    uint32_t result = ((step_fn)table[32])(0);

    table = r_plf_funcs_p;
    return ((step_fn)table[31])(result);
}
