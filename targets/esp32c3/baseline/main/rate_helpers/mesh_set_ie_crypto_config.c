/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t s_mesh_ie_crypto_funcs[8];
extern uint8_t s_mesh_ie_crypto_key[32];

extern size_t strnlen(const char *, size_t);
extern void *mesh_copy_key(void *, const void *, size_t) __asm__("memcpy");
extern void ieee80211_vnd_mesh_update_beacon(int);

typedef uint32_t mesh_word_t __attribute__((__may_alias__));

uint32_t mesh_set_ie_crypto_config(void *config, void *arg1,
                                   void *arg2, void *arg3)
{
    (void)arg1;
    (void)arg2;
    (void)arg3;

    if (config == NULL)
        return 258;

    const uint8_t *bytes = config;
    uint32_t funcs_addr = *(const mesh_word_t *)(bytes + 32);
    mesh_word_t *dst = (mesh_word_t *)(void *)s_mesh_ie_crypto_funcs;

    if (funcs_addr != 0) {
        const mesh_word_t *src = (const mesh_word_t *)(uintptr_t)funcs_addr;
        dst[0] = src[0];
        dst[1] = src[1];
    }

    if (strnlen((const char *)bytes, 32) != 0) {
        mesh_copy_key(s_mesh_ie_crypto_key, bytes, 32);
    } else if (funcs_addr == 0) {
        dst[0] = 0;
        dst[1] = 0;
    }

    ieee80211_vnd_mesh_update_beacon(1);
    return 0;
}
