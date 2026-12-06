/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t wifi_vnd_ext_mesh_roots[32];
extern uint32_t g_mesh_init_ps_type;

extern uint32_t mesh_get_vnd_roots_len(void);
extern uint32_t is_my_ie_encrypted(void);
extern uint8_t *ieee80211_add_ie_esp_mesh_head(
    uint8_t *dst, uint8_t type, uint8_t version, uint8_t length,
    uint32_t encrypted);
extern uint32_t crc32_le(uint32_t seed, const uint8_t *data, uint32_t length);
extern void esp_mesh_encrypt_vnd_ie(
    uint32_t mode, uint32_t length, uint8_t *data, uint32_t scratch);

/* Keep these as external calls, including when the length is zero. */
extern void *roots_copy(void *, const void *, size_t) __asm__("memcpy");
extern void *roots_fill(void *, int, size_t) __asm__("memset");

static uint32_t roots_load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static void roots_store_le32(uint8_t *p, uint32_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
    p[2] = (uint8_t)(value >> 16);
    p[3] = (uint8_t)(value >> 24);
}

uint32_t ieee80211_add_mesh_roots_ie(uint32_t dst, uint32_t scratch)
{
    if (dst == 0 || scratch == 0 || mesh_get_vnd_roots_len() == 0)
        return dst;

    const uint32_t encrypted = is_my_ie_encrypted();

    for (unsigned i = 0; i < 4; ++i) {
        const uint8_t *entry = wifi_vnd_ext_mesh_roots + 8 * i;
        if ((entry[0] & 1u) == 0)
            continue;

        const int initial_bytes = 12 * entry[1];
        const int total = encrypted
            ? ((initial_bytes + 21) & ~15) + 7
            : initial_bytes + 13;

        uint8_t *out = ieee80211_add_ie_esp_mesh_head(
            (uint8_t *)(uintptr_t)dst, (uint8_t)(8 + i),
            (uint8_t)(1 + (g_mesh_init_ps_type != 0)),
            (uint8_t)(total - 2), encrypted);

        out[0] = entry[0] >> 1;
        const uint8_t count = entry[1];
        out[1] = count;

        const size_t bytes = (size_t)count * 12;
        const void *records = (const void *)(uintptr_t)roots_load_le32(entry + 4);
        uint8_t *copied = roots_copy(out + 2, records, bytes);

        const int padding = total - initial_bytes - 13;
        roots_fill(copied + bytes, 255, padding > 0 ? (size_t)padding : 0);

        uint8_t *payload = (uint8_t *)(uintptr_t)(dst + 7u);
        const uint32_t crc = crc32_le(UINT32_MAX, payload, (uint32_t)(total - 11));
        roots_store_le32((uint8_t *)(uintptr_t)(dst + (uint32_t)(total - 4)), crc);

        if (encrypted)
            esp_mesh_encrypt_vnd_ie(4, (uint32_t)(total - 7), payload, scratch);

        dst += (uint32_t)total;
    }

    return dst;
}
