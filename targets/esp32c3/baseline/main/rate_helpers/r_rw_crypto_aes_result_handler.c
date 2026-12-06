/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t aes_env[];
extern void **r_modules_funcs_p;

typedef uint32_t aes_word_t __attribute__((__may_alias__));

static inline uint32_t aes_load_word(const void *p)
{
    return *(const aes_word_t *)p;
}

uint32_t r_rw_crypto_aes_result_handler(void *result, uint32_t status)
{
    typedef void *(*pop_fn)(void *);
    typedef uint32_t (*start_fn)(uint32_t, uint32_t);
    typedef uint32_t (*check_fn)(void *, uint32_t);
    typedef void (*notify_fn)(void *, uint32_t, uint32_t);
    typedef uint32_t (*release_fn)(void *);

    void *item = ((pop_fn)r_modules_funcs_p[16])(aes_env);
    const uint8_t *next = (const uint8_t *)(uintptr_t)aes_load_word(aes_env);
    uint32_t ret = (uint32_t)(uintptr_t)item;

    if (next != 0) {
        aes_env[8] = 1;
        ret = ((start_fn)r_modules_funcs_p[164])(
            aes_load_word(next + 12), aes_load_word(next + 16));
    } else {
        aes_env[8] = 0;
    }

    if (item == 0)
        return ret;

    const uint8_t *entry = (const uint8_t *)item;

    if (result == 0) {
        uint32_t check = aes_load_word(entry + 4);
        if (check != 0 && ((check_fn)(uintptr_t)check)(item, status) == 0)
            return 0;
    }

    uint32_t notify = aes_load_word(entry + 8);
    if (notify != 0)
        ((notify_fn)(uintptr_t)notify)(result, status, aes_load_word(entry + 20));

    return ((release_fn)r_modules_funcs_p[68])(item);
}
