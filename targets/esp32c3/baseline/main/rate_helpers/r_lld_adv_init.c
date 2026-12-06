/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t lld_adv_env[];
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

/* Keep the original external call rather than expanding a memset builtin. */
extern void *adv_init_memset(void *, int, size_t) __asm__("memset");

typedef const uint8_t *(*adv_config_fn)(void *);
typedef void (*adv_cleanup_fn)(void *);
typedef uint32_t adv_env_word __attribute__((__may_alias__));

uint32_t r_lld_adv_init(void *arg)
{
    const uintptr_t mode = (uintptr_t)arg;

    if (mode == 2u) {
        adv_config_fn get_config = (adv_config_fn)r_plf_funcs_p[14];
        const uint8_t *config = get_config(arg);

        /* The original tests the low byte of count - 1 as a signed byte. */
        unsigned int i = ((unsigned int)config[13] - 1u) & 0xffu;
        for (; i < 0x80u; --i) {
            uint32_t entry =
                *(const adv_env_word *)(const void *)(lld_adv_env + 4u * i);
            if (entry != 0u) {
                adv_cleanup_fn cleanup = (adv_cleanup_fn)r_modules_funcs_p[68];
                cleanup((void *)(uintptr_t)entry);
            }
        }
    } else if (mode != 1u) {
        return (uint32_t)mode;
    }

    return (uint32_t)(uintptr_t)adv_init_memset(lld_adv_env, 0, 40u);
}
