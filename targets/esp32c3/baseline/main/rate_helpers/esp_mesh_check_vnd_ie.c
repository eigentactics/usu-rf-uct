/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t is_my_ie_encrypted(void);
extern uint32_t esp_mesh_decrypt_vnd_ie(uint32_t type, uint32_t length,
                                       uint8_t *payload, uint32_t context);
extern uint32_t crc32_le(uint32_t seed, const uint8_t *data, uint32_t length);

uint32_t esp_mesh_check_vnd_ie(uint32_t ie_addr, uint32_t context)
{
    if (ie_addr == 0 || context == 0)
        return 258u;

    uint8_t *ie = (uint8_t *)(uintptr_t)ie_addr;
    uint32_t length = ie[1];
    if (length <= 4u)
        return UINT32_MAX;

    uint32_t expected_encryption = is_my_ie_encrypted();
    uint32_t encrypted = ie[6] & 1u;
    if (encrypted != expected_encryption || length - 5u <= 4u)
        return UINT32_MAX;

    uint8_t *payload = ie + 7;
    if (encrypted != 0 &&
        esp_mesh_decrypt_vnd_ie(ie[5], length - 5u, payload, context) != 0)
        return UINT32_MAX;

    uint32_t data_length = length - 9u;
    uint32_t crc = crc32_le(UINT32_MAX, payload, data_length);
    const uint8_t *trailer = payload + data_length;
    uint32_t stored_crc = (uint32_t)trailer[0]
                        | ((uint32_t)trailer[1] << 8)
                        | ((uint32_t)trailer[2] << 16)
                        | ((uint32_t)trailer[3] << 24);

    return stored_crc == crc ? 0u : UINT32_MAX;
}
