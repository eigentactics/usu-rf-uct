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

uint32_t r_flash_write(uint32_t id, uint32_t offset,
                       uint32_t length, uint32_t source)
{
    /* The relocation addresses byte 9 of the symbol, not of its pointee. */
    const unsigned char *opts =
        (const unsigned char *)(uintptr_t)&sdk_cfg_priv_opts;

    if (opts[9] == 0)
        return 31;

    if ((uint32_t)flash_env[8] != id)
        return 18;

    if ((uint32_t)(offset + length) >= load_le32(flash_env + 4))
        return 18;

    uint32_t destination = load_le32(flash_env) + offset;
    memcpy((void *)(uintptr_t)destination,
           (const void *)(uintptr_t)source, length);
    return 0;
}
