/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_mesh_ext_crypto_config[36];

uint32_t esp_mesh_is_my_ie_encrypted(void)
{
    const uint8_t *p = s_mesh_ext_crypto_config + 32;
    const uint32_t word = (uint32_t)p[0]
                        | ((uint32_t)p[1] << 8)
                        | ((uint32_t)p[2] << 16)
                        | ((uint32_t)p[3] << 24);

    return word != 0;
}
