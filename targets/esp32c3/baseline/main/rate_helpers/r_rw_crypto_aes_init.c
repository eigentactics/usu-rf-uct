/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t aes_env[];
extern void **r_modules_funcs_p;

typedef uint32_t (*aes_list_fn)(uint8_t *);
typedef void (*aes_release_fn)(uint32_t);

static uint32_t aes_env_head(void)
{
    return (uint32_t)aes_env[0]
         | ((uint32_t)aes_env[1] << 8)
         | ((uint32_t)aes_env[2] << 16)
         | ((uint32_t)aes_env[3] << 24);
}

uint32_t r_rw_crypto_aes_init(uint32_t mode)
{
    if (mode == 2u) {
        while (aes_env_head() != 0u) {
            void **funcs = r_modules_funcs_p;
            aes_release_fn release = (aes_release_fn)(uintptr_t)funcs[68];
            aes_list_fn pop = (aes_list_fn)(uintptr_t)funcs[16];

            uint32_t entry = pop(aes_env);
            release(entry);
        }
    } else if (mode != 1u) {
        return mode;
    }

    aes_list_fn init = (aes_list_fn)(uintptr_t)r_modules_funcs_p[11];
    uint32_t result = init(aes_env);
    aes_env[8] = 0;
    return result;
}
