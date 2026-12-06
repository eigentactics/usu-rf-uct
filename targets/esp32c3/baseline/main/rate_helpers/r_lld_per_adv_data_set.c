/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_per_adv_env[];
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uintptr_t (*map_addr_fn)(uint32_t);
typedef uint32_t (*ip_call_fn)(uint32_t);

uint32_t r_lld_per_adv_data_set(void *handle, uint32_t arg1,
                               uint32_t arg2, uint32_t arg3,
                               uint32_t arg4)
{
    uintptr_t index = (uintptr_t)handle;
    uintptr_t env_slot = (uintptr_t)lld_per_adv_env + (index << 2);
    uintptr_t env = *(volatile alias_u32 *)env_slot;
    uint32_t descriptor = 0;

    if (arg3 != 0) {
        map_addr_fn map_addr = (map_addr_fn)r_plf_funcs_p[47];
        uintptr_t base = map_addr(0x1400u);
        uintptr_t offset = 4u + 14u * (uint8_t)(9u * index);
        descriptor = *(volatile alias_u16 *)(base + offset);
    }

    void **ip = *(void **volatile *)&r_ip_funcs_p;
    uint32_t channel = *(volatile uint8_t *)(env + 82u);
    *(volatile alias_u16 *)(env + 80u) = (uint16_t)arg1;
    ip_call_fn update = (ip_call_fn)((void *volatile *)ip)[177];
    *(volatile alias_u16 *)(env + 78u) = (uint16_t)arg2;
    uint32_t result = update(channel);

    if (arg3 != 0 && descriptor != 0) {
        ip = r_ip_funcs_p;
        ip_call_fn finish = (ip_call_fn)ip[arg4 != 0 ? 55 : 54];
        return finish(descriptor);
    }

    return result;
}
