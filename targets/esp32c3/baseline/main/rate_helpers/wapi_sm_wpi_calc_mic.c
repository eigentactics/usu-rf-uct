/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void sms4_key_expansion(uint8_t *key, uint32_t *round_keys,
                               uint32_t decrypt);
extern void sms4_crypt(uint8_t *input, uint8_t *output, uint32_t *round_keys);

int wapi_sm_wpi_calc_mic(uint8_t *iv, uint8_t *data, uint8_t *length_arg,
                         uint32_t key_arg, uint8_t *mic, uint8_t *unused)
{
    /* The pinned ABI passes the byte count in a2 and the key address in a3. */
    const uint32_t length = (uint32_t)(uintptr_t)length_arg;
    (void)unused;

    if (length == 0)
        return 1;

    _Alignas(uint32_t) uint8_t block[16];
    uint32_t round_keys[32];

    sms4_key_expansion((uint8_t *)(uintptr_t)key_arg, round_keys, 0);
    sms4_crypt(iv, mic, round_keys);

    for (uint32_t full = length & ~(uint32_t)15; full != 0; full -= 16) {
        for (unsigned i = 0; i < 16; ++i)
            block[i] = (uint8_t)(data[i] ^ mic[i]);

        data += 16;
        sms4_crypt(block, mic, round_keys);
    }

    const unsigned tail = length & 15u;
    if (tail != 0) {
        for (unsigned i = 0; i < tail; ++i)
            block[i] = (uint8_t)(data[i] ^ mic[i]);

        memcpy(block + tail, mic + tail, 16u - tail);
        sms4_crypt(block, mic, round_keys);
    }

    return 0;
}
