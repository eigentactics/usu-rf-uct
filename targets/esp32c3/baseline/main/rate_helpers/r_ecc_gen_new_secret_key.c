/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_osi_funcs_p;
extern void **r_modules_funcs_p;

typedef uint32_t (*random_word_fn)(void);
typedef uint32_t (*validate_key_fn)(void *);

uint32_t r_ecc_gen_new_secret_key(void *key, uint32_t flag)
{
    if (flag != 0)
        return (uint32_t)(uintptr_t)key;

    uint8_t *out = key;
    uint32_t result;

    do {
        uint32_t word = ((random_word_fn)r_osi_funcs_p[34])();
        out[0] = (uint8_t)word;
        out[1] = (uint8_t)(word >> 8);
        out[2] = (uint8_t)(word >> 16);
        out[3] = (uint8_t)(word >> 24);

        void **osi = r_osi_funcs_p;
        for (unsigned offset = 4; offset < 28; offset += 4) {
            word = ((random_word_fn)osi[34])();
            out[offset + 1] = (uint8_t)(word >> 8);
            out[offset + 2] = (uint8_t)(word >> 16);
            osi = r_osi_funcs_p;
            out[offset] = (uint8_t)word;
            out[offset + 3] = (uint8_t)(word >> 24);
        }

        word = ((random_word_fn)osi[34])();
        out[29] = (uint8_t)(word >> 8);
        out[30] = (uint8_t)(word >> 16);
        void **modules = r_modules_funcs_p;
        out[28] = (uint8_t)word;
        out[31] = (uint8_t)(word >> 24);

        result = ((validate_key_fn)modules[229])(key);
    } while (result == 0);

    return result;
}
