/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

extern void *lld_con_init_memset(void *, int, size_t) __asm__("memset");

typedef uint32_t lld_con_env_word __attribute__((__may_alias__));
typedef const uint8_t *(*lld_con_get_config_fn)(uint32_t);
typedef void (*lld_con_cleanup_fn)(uint32_t, uint32_t, uint32_t);

uint32_t r_lld_con_init(uint32_t mode)
{
    if (mode == 2u) {
        const uint8_t *config =
            ((lld_con_get_config_fn)r_plf_funcs_p[14])(mode);
        unsigned int count = config[13];

        if (count <= 128u) {
            for (int index = (int)count - 1; index >= 0; --index) {
                const lld_con_env_word *entry =
                    (const lld_con_env_word *)(lld_con_env + 4u * (unsigned int)index);
                if (*entry != 0u) {
                    ((lld_con_cleanup_fn)r_ip_funcs_p[200])(
                        (uint32_t)index, 0u, 22u);
                }
            }
        }
    } else if (mode != 1u) {
        return mode;
    }

    return (uint32_t)(uintptr_t)lld_con_init_memset(lld_con_env, 0, 40u);
}
