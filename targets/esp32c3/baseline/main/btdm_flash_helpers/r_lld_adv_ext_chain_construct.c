/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));

extern unsigned char *volatile lld_adv_env[];
extern const unsigned char sdk_cfg_priv_opts[];

extern uint32_t r_lld_ch_idx_get_hack(uint32_t adv_id);
extern void r_lld_adv_ext_chain_none_construct_hack(uint32_t adv_id);
extern void r_lld_adv_ext_chain_connectable_construct(uint32_t adv_id);
extern void r_lld_adv_ext_chain_scannable_construct_hack(uint32_t adv_id);
extern uint32_t r_ble_log_internal_x2(uint32_t tag, uint32_t value,
                                     uint32_t packed);

uint32_t r_lld_adv_ext_chain_construct(uint32_t adv_id)
{
    uint32_t slot = adv_id & UINT32_C(0x3fffffff);
    volatile unsigned char *env = lld_adv_env[slot];
    unsigned int flags = env[116];

    env[145] = (unsigned char)r_lld_ch_idx_get_hack(adv_id);
    *(volatile u16_alias *)(env + 122) = 0;
    *(volatile u16_alias *)(env + 124) = 0;
    *(volatile u32_alias *)(env + 108) = 0;

    if ((flags & 3u) == 0)
        r_lld_adv_ext_chain_none_construct_hack(adv_id);
    else if ((flags & 1u) != 0)
        r_lld_adv_ext_chain_connectable_construct(adv_id);
    else
        r_lld_adv_ext_chain_scannable_construct_hack(adv_id);

    uint32_t value = *(const volatile u32_alias *)(env + 108);
    uint32_t adjustment =
        *(const volatile u16_alias *)(sdk_cfg_priv_opts + 50);
    volatile unsigned char *current_env = lld_adv_env[slot];
    *(volatile u32_alias *)(current_env + 16) = (value << 1) + adjustment;

    uint32_t byte145 = env[145];
    uint32_t byte146 = env[146];
    uint32_t packed = adv_id | (byte145 << 8) | (byte146 << 16);

    return r_ble_log_internal_x2(UINT32_C(0x40c000db), value, packed);
}
