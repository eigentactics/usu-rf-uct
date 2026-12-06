/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_mesh_ie_crypto_funcs[8];
extern uint8_t iv[16];
extern uint8_t s_mesh_ie_crypto_key[32];

extern void mesh_coding_ie_key(uint32_t key_arg, uint8_t *key);

typedef int (*encrypt_fn)(const uint8_t *key, const uint8_t *iv_bytes,
                          uint8_t *data, uint32_t len);
typedef encrypt_fn __attribute__((__may_alias__)) encrypt_slot;
typedef uint32_t __attribute__((__may_alias__)) iv_word;

uint32_t esp_mesh_encrypt_vnd_ie(uint32_t unused, uint32_t len,
                                 uint32_t data_addr, uint32_t key_arg)
{
    (void)unused;

    if (data_addr == 0 || key_arg == 0)
        return 258u;

    const volatile encrypt_slot *slot =
        (const volatile encrypt_slot *)(const void *)s_mesh_ie_crypto_funcs;
    if (*slot == 0)
        return 258u;

    if ((int32_t)len <= 0 || (len & 15u) != 0)
        return UINT32_MAX;

    volatile iv_word *words = (volatile iv_word *)(void *)iv;
    words[0] = 0;
    words[1] = 0;
    words[2] = 0;
    words[3] = 0;

    mesh_coding_ie_key(key_arg, s_mesh_ie_crypto_key);

    encrypt_fn encrypt = *slot;
    return encrypt(s_mesh_ie_crypto_key, iv,
                   (uint8_t *)(uintptr_t)data_addr, len) == 0
           ? 0u : UINT32_MAX;
}
