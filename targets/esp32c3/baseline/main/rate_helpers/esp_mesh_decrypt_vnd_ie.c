/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_mesh_ie_crypto_funcs[8];
extern uint8_t s_mesh_ie_crypto_key[32];
extern uint8_t iv[16];

extern void mesh_coding_ie_key(const uint8_t *, uint8_t *);

typedef int (*decrypt_fn)(const uint8_t *, const uint8_t *,
                          uint8_t *, uint32_t);
typedef decrypt_fn decrypt_slot_t __attribute__((__may_alias__));
typedef uint32_t iv_word_t __attribute__((__may_alias__));

uint32_t esp_mesh_decrypt_vnd_ie(uint32_t unused, uint32_t len,
                                uint32_t data, uint32_t key)
{
    (void)unused;

    if (data == 0 || key == 0)
        return 258;

    const decrypt_slot_t *slot =
        (const decrypt_slot_t *)(const void *)(s_mesh_ie_crypto_funcs + 4);

    if (*slot == 0)
        return 258;

    if (len == 0 || len > INT32_MAX || (len & 15u) != 0)
        return UINT32_MAX;

    iv_word_t *iv_words = (iv_word_t *)(void *)iv;
    iv_words[0] = 0;
    iv_words[1] = 0;
    iv_words[2] = 0;
    iv_words[3] = 0;

    mesh_coding_ie_key((const uint8_t *)(uintptr_t)key, s_mesh_ie_crypto_key);

    decrypt_fn decrypt = *slot;
    return decrypt(s_mesh_ie_crypto_key, iv, (uint8_t *)(uintptr_t)data, len)
           == 0 ? 0 : UINT32_MAX;
}
