/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_osi_funcs_p;
extern void **r_modules_funcs_p;

typedef uint32_t (*rand_word_fn)(void);
typedef uint32_t (*aes_module_fn)(uint32_t *, uint32_t *, uint32_t,
                                  uint32_t, uint32_t);

uint32_t r_rw_crypto_aes_rand(uint32_t arg0, uint32_t arg1)
{
    _Alignas(16) uint32_t words[8];

    for (unsigned int i = 0; i < 8; ++i) {
        void **table = *(void **volatile *)&r_osi_funcs_p;
        rand_word_fn next_word = (rand_word_fn)table[34];
        words[i] = next_word();
    }

    void **table = r_modules_funcs_p;
    aes_module_fn run = (aes_module_fn)table[203];
    return run(words, words + 4, 1u, arg0, arg1);
}
