/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t esp_mesh_appie[64];
extern uint8_t esp_mesh_ps_duty[16];

extern uint32_t is_my_ie_encrypted(uint32_t, uint32_t, uint32_t);
extern uint32_t ieee80211_add_ie_esp_mesh_head(uint32_t, uint32_t,
                                              uint32_t, uint32_t, uint32_t);
extern uint32_t crc32_le(uint32_t, const uint8_t *, uint32_t);
extern void esp_mesh_encrypt_vnd_ie(uint32_t, uint32_t, uint32_t, uint32_t);

/* Keep the external memcpy call even when the copy size is constant. */
extern void *mesh_copy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t mesh_word_t __attribute__((__may_alias__));

uint32_t ieee80211_add_mesh_ps_ie(uint32_t arg0, uint32_t dst, uint32_t arg2)
{
    if (*(const mesh_word_t *)(const void *)esp_mesh_appie == 0 ||
        dst == 0 || arg2 == 0) {
        return dst;
    }

    uint32_t encrypted = is_my_ie_encrypted(arg0, dst, arg2);
    uint32_t body = ieee80211_add_ie_esp_mesh_head(dst, 14, 1, 37, encrypted);

    mesh_copy((void *)(uintptr_t)(dst + 7u), esp_mesh_ps_duty, 16);
    uint32_t crc = crc32_le(UINT32_MAX, (const uint8_t *)(uintptr_t)body, 28);
    *(mesh_word_t *)(uintptr_t)(body + 28u) = crc;

    if (encrypted != 0) {
        esp_mesh_encrypt_vnd_ie(32, 32, body, arg2);
    }

    return body + 32u;
}
