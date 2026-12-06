/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t nvds_env[];
extern void **r_plf_funcs_p;

typedef uint32_t (*nvds_erase_callback)(uint32_t, uint32_t, uint32_t,
                                       uint32_t);

uint32_t r_nvds_erase(uint32_t offset, uint32_t length)
{
    const uint32_t base = (uint32_t)nvds_env[12]
                        | ((uint32_t)nvds_env[13] << 8)
                        | ((uint32_t)nvds_env[14] << 16)
                        | ((uint32_t)nvds_env[15] << 24);
    nvds_erase_callback erase =
        (nvds_erase_callback)(uintptr_t)r_plf_funcs_p[24];

    return erase(nvds_env[20], base + offset, length, 0);
}
