/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *sdk_cfg_priv_opts;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern uint8_t nvds_env[];
extern uint8_t g_bt_plf_log_level[];
extern int ets_printf(const char *, ...);

typedef uint32_t nvds_word_t __attribute__((__may_alias__));
typedef int32_t nvds_signed_word_t __attribute__((__may_alias__));

uint32_t r_nvds_init(void)
{
    /* The RV32 entry point saves the incoming argument registers even
       though the supplied C prototype has no formal parameters. */
    register uint32_t entry_a0 __asm__("a0");
    register uint32_t entry_a1 __asm__("a1");
    __asm__ volatile ("" : "=r"(entry_a0), "=r"(entry_a1) : : "memory");
    const uint32_t saved_a0 = entry_a0;
    const uint32_t saved_a1 = entry_a1;

    /* This is a byte at symbol + 8, not a byte in the pointed-to object. */
    if (*(const volatile uint8_t *)((uintptr_t)&sdk_cfg_priv_opts + 8u) == 0) {
        ((void (*)(void))r_modules_funcs_p[592 / 4])();
        return 7;
    }

    ((void (*)(uint8_t *, uint32_t))r_plf_funcs_p[108 / 4])(
        nvds_env + 20, 0);

    if ((uint8_t)(nvds_env[20] - 1u) > 3u) {
        ((void (*)(void))r_modules_funcs_p[592 / 4])();
        return 1;
    }

    void *const volatile *modules = r_modules_funcs_p;
    volatile nvds_word_t *env = (volatile nvds_word_t *)(void *)nvds_env;

    env[12 / 4] = saved_a0;
    env[16 / 4] = saved_a1;
    env[0 / 4] = (uint32_t)(uintptr_t)modules[604 / 4];
    env[4 / 4] = (uint32_t)(uintptr_t)modules[612 / 4];

    const uint32_t word8 = (uint32_t)(uintptr_t)modules[568 / 4];
    uint32_t (*const check)(void) = (uint32_t (*)(void))modules[584 / 4];
    env[8 / 4] = word8;

    if (check() == 0) {
        if (*(const volatile nvds_signed_word_t *)(const void *)
                g_bt_plf_log_level > 1) {
            ets_printf("NVDS MAGIC FAILED\n");
        }
        ((void (*)(void))r_modules_funcs_p[580 / 4])();
    }

    return 0;
}
