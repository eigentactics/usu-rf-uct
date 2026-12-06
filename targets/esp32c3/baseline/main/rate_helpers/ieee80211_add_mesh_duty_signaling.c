/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t esp_mesh_appie[64];
extern uint8_t esp_mesh_ps_duty[16];

extern uint32_t is_my_ie_encrypted(uint32_t, uint32_t, uint32_t,
                                  uint32_t, uint32_t);
extern uint32_t ieee80211_add_ie_esp_mesh_head(uint32_t, uint32_t, uint32_t,
                                              uint32_t, uint32_t);
extern void ieee80211_mesh_quick_get(uint32_t, uint32_t, uint32_t);
extern uint32_t crc32_le(uint32_t, const uint8_t *, uint32_t);
extern void esp_mesh_encrypt_vnd_ie(uint32_t, uint32_t, uint32_t, uint8_t *);

/* Use a separate C identifier so the compiler retains the external call. */
extern void *mesh_duty_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t mesh_duty_word __attribute__((__may_alias__));

uint32_t ieee80211_add_mesh_duty_signaling(uint32_t out_addr,
                                          uint32_t arg1,
                                          uint32_t value,
                                          uint32_t signaling,
                                          uint32_t duty_addr)
{
    const mesh_duty_word *const appie_slot =
        (const mesh_duty_word *)(const void *)esp_mesh_appie;

    if (*appie_slot == 0 || out_addr == 0 || arg1 == 0 || signaling == 0)
        return out_addr;

    _Alignas(4) uint8_t broadcast[6] = {
        0xff, 0xff, 0xff, 0xff, 0xff, 0xff
    };
    uint32_t encrypted =
        is_my_ie_encrypted(out_addr, arg1, value, signaling, duty_addr);
    uint32_t body_addr =
        ieee80211_add_ie_esp_mesh_head(out_addr, 15, 1, 53, encrypted);

    uint32_t appie_addr = *appie_slot;
    uint8_t *out = (uint8_t *)(uintptr_t)out_addr;
    out[8] = (uint8_t)value;
    out[9] = (uint8_t)(value >> 8);
    out[7] = (uint8_t)signaling;
    out[10] = (uint8_t)(value >> 16);
    out[11] = (uint8_t)(value >> 24);

    ieee80211_mesh_quick_get(appie_addr + 2, 15, out_addr + 12);

    const uint8_t *duty = duty_addr != 0
        ? (const uint8_t *)(uintptr_t)duty_addr
        : esp_mesh_ps_duty;
    mesh_duty_memcpy(out + 18, duty, 16);

    uint8_t *body = (uint8_t *)(uintptr_t)body_addr;
    uint32_t crc = crc32_le(UINT32_MAX, body, 44);
    *(mesh_duty_word *)(void *)(body + 44) = crc;

    if (encrypted != 0)
        esp_mesh_encrypt_vnd_ie(64, 48, body_addr, broadcast);

    return body_addr + 48;
}
