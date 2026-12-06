/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void sms4_key_expansion(const uint8_t *key, uint32_t *round_keys,
                              int32_t mode);
extern void sms4_crypt(const uint8_t *input, uint8_t *output,
                      const uint32_t *round_keys);

typedef uint32_t alias_u32 __attribute__((__may_alias__));

int wapi_sm_wpi_crypt_part_0(uint8_t *, uint8_t *, uint8_t *, uint32_t,
                            uint8_t *, uint8_t *)
    __asm__("wapi_sm_wpi_crypt.part.0");

int wapi_sm_wpi_crypt_part_0(uint8_t *iv, uint8_t *input,
                            uint8_t *length_arg, uint32_t key_arg,
                            uint8_t *output, uint8_t *mode_arg)
{
    _Alignas(uint32_t) uint8_t stream[16];
    uint32_t round_keys[32];

    /* The clone uses these argument slots as a length, an address, and a mode. */
    const uint32_t length = (uint32_t)(uintptr_t)length_arg;
    const uint32_t full = length & ~UINT32_C(15);

    sms4_key_expansion((const uint8_t *)(uintptr_t)key_arg, round_keys,
                       (int32_t)(uintptr_t)mode_arg);
    sms4_crypt(iv, stream, round_keys);

    for (uint32_t off = 0; off != full; off += 16) {
        /* Keep each word's load before its store, including for overlapping buffers. */
        for (uint32_t word = 0; word != 16; word += 4) {
            uint32_t value = *(const alias_u32 *)(input + off + word);
            value ^= *(const alias_u32 *)(stream + word);
            *(alias_u32 *)(output + off + word) = value;
        }
        sms4_crypt(stream, stream, round_keys);
    }

    for (uint32_t i = 0; i != (length & UINT32_C(15)); ++i)
        output[full + i] = input[full + i] ^ stream[i];

    return 0;
}
