/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **r_osi_funcs_p;
extern uint8_t lld_sync_env[];

extern void *sync_copy(void *, const void *, size_t) __asm__("memcpy");

typedef void (*osi_hook_t)(void);
typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

uint32_t r_lld_sync_ch_map_update(void *sync_id, uint32_t channel_map,
                                  uint32_t instant)
{
    ((osi_hook_t)r_osi_funcs_p[5])();

    uintptr_t slot = (uintptr_t)lld_sync_env + ((uintptr_t)sync_id << 2);
    uintptr_t env_addr = *(const alias_u32 *)slot;
    uint32_t status = 12;

    if (env_addr != 0) {
        uint8_t *env = (uint8_t *)env_addr;
        *(alias_u16 *)(env + 80) = (uint16_t)instant;
        sync_copy(env + 92, (const void *)(uintptr_t)channel_map, 5);
        env[97] = 1;
        status = 0;
    }

    ((osi_hook_t)r_osi_funcs_p[6])();
    return status;
}
