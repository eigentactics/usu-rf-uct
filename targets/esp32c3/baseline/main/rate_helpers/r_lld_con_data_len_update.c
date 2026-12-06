/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void **r_osi_funcs_p;
extern void **r_ip_funcs_p;

typedef uint16_t halfword_t __attribute__((__may_alias__));
typedef uint32_t word_t __attribute__((__may_alias__));

uint32_t r_lld_con_data_len_update(uint32_t link_id, uint32_t arg1,
                                  uint32_t arg2, uint32_t arg3)
{
    typedef void (*critical_fn)(void);
    typedef void (*link_fn)(uint32_t);
    typedef void (*link_params_fn)(uint32_t, uint32_t, uint32_t);

    ((critical_fn)r_osi_funcs_p[5])();

    uintptr_t slot = (uintptr_t)lld_con_env + link_id * UINT32_C(4);
    uintptr_t env = *(const volatile word_t *)slot;
    uint32_t status = 12;

    if (env != 0) {
        *(volatile halfword_t *)(env + 138) = (uint16_t)arg3;
        void **ip = r_ip_funcs_p;
        *(volatile halfword_t *)(env + 134) = (uint16_t)arg2;
        link_fn update = (link_fn)ip[844 / 4];
        *(volatile halfword_t *)(env + 136) = (uint16_t)arg1;
        update(link_id);

        ip = r_ip_funcs_p;
        uint32_t param2 = *(const volatile word_t *)(env + 100);
        uint32_t param1 = *(const volatile uint8_t *)(env + 148);
        ((link_params_fn)ip[964 / 4])(link_id, param1, param2);
        status = 0;
    }

    ((critical_fn)r_osi_funcs_p[6])();
    return status;
}
