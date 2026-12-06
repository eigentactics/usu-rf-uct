/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t flash_env[];
extern uint8_t sdk_cfg_priv_opts_bytes[] __asm__("sdk_cfg_priv_opts");

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t r_flash_erase(uint32_t device, uint32_t offset, uint32_t length)
{
    if (sdk_cfg_priv_opts_bytes[9] == 0)
        return 31;

    if (device != flash_env[8])
        return 18;

    const uint32_t end = offset + length;
    if (end >= load_le32(flash_env + 4))
        return 18;

    const uint32_t address = load_le32(flash_env) + offset;
    memset((void *)(uintptr_t)address, 255, (size_t)length);
    return 0;
}
