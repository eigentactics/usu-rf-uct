/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t flash_env[];
extern void *sdk_cfg_priv_opts;

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t r_flash_read(uint32_t selector, uint32_t offset,
                      uint32_t length, uint32_t destination)
{
    /* The relocation addresses the symbol itself, not its pointer value. */
    uintptr_t flag_address = (uintptr_t)&sdk_cfg_priv_opts + 9u;

    if (*(const uint8_t *)flag_address == 0)
        return 31u;

    if (selector != flash_env[8])
        return 18u;

    if ((uint32_t)(offset + length) >= load_le32(flash_env + 4))
        return 18u;

    uint32_t source = load_le32(flash_env) + offset;
    memcpy((void *)(uintptr_t)destination,
           (const void *)(uintptr_t)source, length);
    return 0u;
}
