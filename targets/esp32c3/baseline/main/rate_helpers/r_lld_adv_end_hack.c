/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_adv_env[];
extern void **r_osi_funcs_p;
extern void **r_ip_funcs_p;
extern uint32_t r_lld_adv_end(uint32_t, uint32_t, uint32_t);

typedef uint16_t adv_u16 __attribute__((__may_alias__));
typedef uint32_t adv_u32 __attribute__((__may_alias__));

static inline uint16_t adv_load16(uintptr_t addr)
{
    return *(const volatile adv_u16 *)addr;
}

static inline void adv_release_buffer(uintptr_t env, unsigned offset)
{
    typedef uint32_t (*context_fn)(void);
    typedef void (*release_fn)(uint16_t);

    uint32_t context = ((context_fn)r_osi_funcs_p[27])();
    uint16_t buffer = adv_load16(env + offset);
    ((release_fn)r_ip_funcs_p[context ? 55 : 54])(buffer);
}

uint32_t r_lld_adv_end_hack(uint32_t a0, uint32_t a1, uint32_t a2)
{
    uintptr_t slot = (uintptr_t)lld_adv_env + (a0 << 2);
    uintptr_t env = *(const volatile adv_u32 *)slot;

    if (env != 0) {
        uint16_t current = adv_load16(env + 36);
        if (current != 0) {
            uint16_t pending = adv_load16(env + 126);
            if (pending != 0 && current != pending) {
                uint16_t flags = adv_load16(env + 116);
                if ((flags & 0x10u) == 0 || (flags & 0x14u) == 0x10u)
                    adv_release_buffer(env, 126);
            }
        }

        current = adv_load16(env + 38);
        if (current != 0) {
            uint16_t pending = adv_load16(env + 128);
            if (pending != 0 && current != pending) {
                uint16_t flags = adv_load16(env + 116);
                if ((flags & 0x12u) == 0x02u || (flags & 0x14u) == 0x10u)
                    adv_release_buffer(env, 128);
            }
        }
    }

    return r_lld_adv_end(a0, a1, a2);
}
