/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t esp_mesh_appie[64];
extern uint32_t g_mesh_init_ps_type;

extern uint32_t esp_mesh_get_vnd_ssid_len(void);
extern uint32_t is_my_ie_encrypted(void);
extern void ieee80211_add_ie_esp_mesh_head(uint32_t dst, uint32_t type,
                                         uint32_t subtype, uint32_t length,
                                         uint32_t encrypted);
extern uint32_t crc32_le(uint32_t seed, const uint8_t *data, uint32_t length);
extern void esp_mesh_encrypt_vnd_ie(uint32_t type, uint32_t length,
                                   uint8_t *data, uint32_t context);

/* Keep the original external call rather than using the memcpy builtin. */
extern void *mesh_memcpy(void *, const void *, size_t) __asm__("memcpy");

uint32_t ieee80211_add_mesh_ssid_ie(uint32_t dst, uint32_t context,
                                  uint32_t ssid, uint32_t ssid_len)
{
    const uint32_t appie_word = (uint32_t)esp_mesh_appie[0]
                             | ((uint32_t)esp_mesh_appie[1] << 8)
                             | ((uint32_t)esp_mesh_appie[2] << 16)
                             | ((uint32_t)esp_mesh_appie[3] << 24);

    if (appie_word == 0 || dst == 0 || context == 0 ||
        ssid == 0 || ssid_len == 0)
        return dst;

    const uint32_t length = esp_mesh_get_vnd_ssid_len();
    if (length == 0 || length == 9)
        return dst;

    const uint32_t encrypted = is_my_ie_encrypted();
    ieee80211_add_ie_esp_mesh_head(dst, 6, 1u + (g_mesh_init_ps_type != 0),
                                  (uint8_t)(length - 2u), encrypted);

    uint8_t *out = (uint8_t *)(uintptr_t)dst;
    out[8] = (uint8_t)ssid_len;
    out[7] = 0;
    uint8_t *copied = mesh_memcpy(out + 9, (const void *)(uintptr_t)ssid,
                                  ssid_len);
    copied[ssid_len] = 0;

    uint8_t *payload = out + 7;
    const uint32_t crc = crc32_le(UINT32_MAX, payload, length - 11u);
    uint8_t *trailer = (uint8_t *)(uintptr_t)(dst + length - 4u);
    trailer[0] = (uint8_t)crc;
    trailer[1] = (uint8_t)(crc >> 8);
    trailer[2] = (uint8_t)(crc >> 16);
    trailer[3] = (uint8_t)(crc >> 24);

    if (encrypted != 0)
        esp_mesh_encrypt_vnd_ie(2, length - 7u, payload, context);

    return dst + length;
}
