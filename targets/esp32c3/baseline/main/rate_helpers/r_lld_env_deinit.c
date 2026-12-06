/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *p_lld_env;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_osi_funcs_p;

/* The relocation addresses the symbol itself, not the pointer it stores. */
extern const uint8_t sdk_cfg_priv_opts_bytes[] __asm__("sdk_cfg_priv_opts");

static inline uintptr_t call_with_a0(void *target, uintptr_t value)
{
    register uintptr_t a0 __asm__("a0") = value;

    __asm__ volatile (
        "jalr ra, 0(%1)"
        : "+r"(a0)
        : "r"(target)
        : "ra", "a1", "a2", "a3", "a4", "a5", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );
    return a0;
}

static uint32_t lld_env_deinit_impl(uintptr_t a0)
    __asm__("lld_env_deinit_impl") __attribute__((used, noinline));

static uint32_t lld_env_deinit_impl(uintptr_t a0)
{
    void *volatile *const env = &p_lld_env;

    if (*env != NULL) {
        a0 = call_with_a0(r_plf_funcs_p[60], a0);
        if (((const uint8_t *)a0)[25] == 2) {
            (void)call_with_a0(r_ip_funcs_p[597], a0);
        } else {
            a0 = call_with_a0(r_plf_funcs_p[60], a0);
            if (((const uint8_t *)a0)[25] == 1 ||
                sdk_cfg_priv_opts_bytes[12] != 0) {
                (void)call_with_a0(r_ip_funcs_p[296], a0);
            }
        }

        a0 = call_with_a0(r_osi_funcs_p[31], (uintptr_t)*env);
    }

    *env = NULL;
    return (uint32_t)a0;
}

/* When the environment is null, the original returns the incoming a0. */
__attribute__((naked))
uint32_t r_lld_env_deinit(void)
{
    __asm__("tail lld_env_deinit_impl");
}
