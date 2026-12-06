/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t esp_mesh_appie[64];
extern uint32_t mesh_w51_signaling_token_8;

extern uint32_t esp_mesh_check_vnd_ie(uint32_t, uint8_t *);
extern uint32_t is_esp_mesh_duty_signaling(uint32_t);
extern void ieee80211_mesh_quick_get(uint32_t, uint32_t, uint8_t *);
extern void ieee80211_public_action_send_mesh_awake(uint32_t, uint8_t,
                                                   const uint8_t *);
extern void esp_mesh_parse_ps_ie(uint32_t, uint8_t *, const uint8_t *, uint32_t);
extern int mesh_duty_memcmp(const void *, const void *, __SIZE_TYPE__)
    __asm__("memcmp");

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t ieee80211_recv_mesh_duty_signaling(uint32_t address)
{
    const uint8_t *frame = (const uint8_t *)(uintptr_t)address;
    _Alignas(4) uint8_t local_addr[6] = {0};
    _Alignas(4) uint8_t vnd_addr[6] = {
        UINT8_MAX, UINT8_MAX, UINT8_MAX, UINT8_MAX, UINT8_MAX, UINT8_MAX
    };

    if (esp_mesh_check_vnd_ie(address, vnd_addr) != 0)
        return UINT32_MAX;
    if (is_esp_mesh_duty_signaling(address) == 0)
        return UINT32_MAX;

    ieee80211_mesh_quick_get(load_le32(esp_mesh_appie) + 2u, 15u, local_addr);
    if (mesh_duty_memcmp(frame + 12, local_addr, 6) != 0)
        return 0;

    uint32_t token = load_le32(frame + 8);
    if (token >= mesh_w51_signaling_token_8) {
        uint8_t hops = frame[7];
        if (hops != 0)
            ieee80211_public_action_send_mesh_awake(token, (uint8_t)(hops - 1u),
                                                  frame + 18);
    }

    token = load_le32(frame + 8);
    uint32_t delta = token - mesh_w51_signaling_token_8;
    if (delta != 0 && delta <= (uint32_t)INT32_MAX) {
        mesh_w51_signaling_token_8 = token;
        esp_mesh_parse_ps_ie(208u, vnd_addr, frame + 18, 0u);
    }

    return 0;
}
