/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t esp_mesh_appie[64];
extern uint32_t g_mesh_init_ps_type;

extern uint32_t is_my_ie_encrypted(void);
extern uint8_t *ieee80211_add_ie_esp_mesh_head(uint8_t *, uint32_t,
                                               uint32_t, uint32_t, uint32_t);
extern void esp_mesh_get_router_bssid(uint8_t *);
extern uint32_t crc32_le(uint32_t, const uint8_t *, uint32_t);
extern void esp_mesh_encrypt_vnd_ie(uint32_t, uint32_t, uint8_t *, uint32_t);

typedef uint32_t mesh_word_t __attribute__((__may_alias__));

uint32_t ieee80211_add_mesh_ext_assoc_ie(uint32_t frame_addr,
                                         uint32_t encrypt_arg)
{
    if (*(const mesh_word_t *)(const void *)esp_mesh_appie == 0 ||
        frame_addr == 0 || encrypt_arg == 0)
        return frame_addr;

    uint8_t *frame = (uint8_t *)(uintptr_t)frame_addr;
    uint32_t encrypted = is_my_ie_encrypted();
    uint32_t ps_type = g_mesh_init_ps_type != 0 ? 2u : 1u;
    uint8_t *payload =
        ieee80211_add_ie_esp_mesh_head(frame, 12, ps_type, 21, encrypted);

    esp_mesh_get_router_bssid(frame + 7);
    uint32_t crc = crc32_le(UINT32_MAX, payload, 12);
    *(mesh_word_t *)(void *)(payload + 12) = crc;

    if (encrypted != 0)
        esp_mesh_encrypt_vnd_ie(8, 16, payload, encrypt_arg);

    return (uint32_t)(uintptr_t)(payload + 16);
}
