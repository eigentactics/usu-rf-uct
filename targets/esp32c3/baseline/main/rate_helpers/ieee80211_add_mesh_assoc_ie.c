/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t esp_mesh_appie[64];
extern uint32_t is_my_ie_encrypted(void);
extern uint32_t crc32_le(uint32_t crc, const uint8_t *buf, uint32_t len);
extern void esp_mesh_encrypt_vnd_ie(uint32_t type, uint32_t len,
                                    uint8_t *buf, uint32_t context);

/* Keep these copies as calls to the external memcpy symbol. */
extern void *mesh_assoc_copy(void *dst, const void *src, size_t len)
    __asm__("memcpy");

static uint32_t mesh_assoc_load_appie(void)
{
    return (uint32_t)esp_mesh_appie[0]
         | ((uint32_t)esp_mesh_appie[1] << 8)
         | ((uint32_t)esp_mesh_appie[2] << 16)
         | ((uint32_t)esp_mesh_appie[3] << 24);
}

uint32_t ieee80211_add_mesh_assoc_ie(uint32_t dst_addr, uint32_t context)
{
    if (dst_addr == 0 || context == 0)
        return dst_addr;

    uint32_t src_addr = mesh_assoc_load_appie();
    if (src_addr == 0)
        return dst_addr;

    uint8_t *dst = (uint8_t *)(uintptr_t)dst_addr;
    uint32_t encrypted = is_my_ie_encrypted();
    mesh_assoc_copy(dst, (const uint8_t *)(uintptr_t)src_addr + 2, 7);

    src_addr = mesh_assoc_load_appie();
    dst[6] = (uint8_t)((dst[6] & 0xfeu) | (encrypted & 1u));

    uint8_t *payload = dst + 7;
    mesh_assoc_copy(payload, (const uint8_t *)(uintptr_t)src_addr + 9, 64);

    uint32_t crc = crc32_le(UINT32_MAX, payload, 60);
    payload[60] = (uint8_t)crc;
    payload[61] = (uint8_t)(crc >> 8);
    payload[62] = (uint8_t)(crc >> 16);
    payload[63] = (uint8_t)(crc >> 24);

    if (encrypted != 0)
        esp_mesh_encrypt_vnd_ie(1, 64, payload, context);

    return dst_addr + 71u;
}
