/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t aes_env[];
extern uint32_t rwip_aes_encrypt_sync(uint32_t, uint32_t, uint32_t, uint32_t);

uint32_t rw_crypto_aes_encrypt_sync(uint32_t a0, uint32_t a1,
                                    uint32_t a2, uint32_t a3)
{
    volatile uint8_t *const busy = &aes_env[8];

    if (*busy != 0 || (uint8_t)(a2 - 1u) > 15u ||
        a0 == 0 || a1 == 0 || a3 == 0) {
        return a0;
    }

    *busy = 1;
    uint32_t result = rwip_aes_encrypt_sync(a0, a1, a2, a3);
    *busy = 0;
    return result;
}
