/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_adv_env[];
extern void *p_lld_env;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t (*rv32_slot_fn)(uint32_t);
typedef uint32_t u32_alias __attribute__((__may_alias__));
typedef uint16_t u16_alias __attribute__((__may_alias__));

uint32_t r_lld_adv_pkt_rx(uint32_t adv_id)
{
    const uintptr_t env_slot =
        (uintptr_t)lld_adv_env + (adv_id << 2);
    uint32_t result = 0;

    while (((rv32_slot_fn)r_ip_funcs_p[676 / 4])(adv_id) != 0) {
        const uint32_t desc_offset =
            20u * ((const volatile uint8_t *)p_lld_env)[216];

        uint32_t a0 = ((rv32_slot_fn)r_plf_funcs_p[188 / 4])(0x1000u);
        const uint16_t status = *(const volatile u16_alias *)
            ((uintptr_t)a0 + desc_offset + 2u);

        if ((status & 0x603du) == 0) {
            a0 = ((rv32_slot_fn)r_plf_funcs_p[188 / 4])(0x1000u);
            const uint16_t header = *(const volatile u16_alias *)
                ((uintptr_t)a0 + desc_offset + 4u);
            const uint32_t type = header & 0x0fu;

            if (type == 5u) {
                a0 = ((rv32_slot_fn)r_ip_funcs_p[456 / 4])(adv_id);
                result = a0;
            } else {
                const uintptr_t env = *(const volatile u32_alias *)env_slot;
                if (*(const volatile uint8_t *)(env + 138u) != 0 &&
                    type == 3u) {
                    a0 = ((rv32_slot_fn)r_ip_funcs_p[460 / 4])(adv_id);
                }
            }
        }

        /* The original call leaves a0 as returned by the preceding call. */
        (void)((rv32_slot_fn)r_ip_funcs_p[680 / 4])(a0);
    }

    return result;
}
