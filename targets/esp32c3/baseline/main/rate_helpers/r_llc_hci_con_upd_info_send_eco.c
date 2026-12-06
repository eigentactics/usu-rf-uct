/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

extern uint32_t r_llc_hci_con_upd_info_send(void *, uint32_t, void *);

typedef void (*ip_hook_t)(void *, uint32_t, void *);
typedef const uint8_t *(*plf_hook_t)(void);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef const uint8_t *alias_env_ptr __attribute__((__may_alias__));

uint32_t r_llc_hci_con_upd_info_send_eco(void *link, uint32_t status,
                                       void *params)
{
    ((ip_hook_t)r_ip_funcs_p[500])(link, status, params);

    if (params != 0 && status == 0) {
        uintptr_t offset = (uintptr_t)link << 2;
        const uint8_t *env =
            *(const alias_env_ptr *)((uintptr_t)llc_env + offset);

        if ((*(const alias_u16 *)(env + 66) & 1u) == 0) {
            uint8_t *out = params;
            const uint8_t *cfg = ((plf_hook_t)r_plf_funcs_p[60])();
            *(volatile alias_u16 *)(out + 18) = cfg[16];

            cfg = ((plf_hook_t)r_plf_funcs_p[60])();
            *(volatile alias_u16 *)(out + 16) = cfg[16];
        }
    }

    return r_llc_hci_con_upd_info_send(link, status, params);
}
