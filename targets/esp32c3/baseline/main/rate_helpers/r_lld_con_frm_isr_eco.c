/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

extern void r_lld_con_frm_isr(uint32_t, uint32_t, uint32_t);
extern uint32_t ble_con_evt_status_update(uint32_t, uint32_t);

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

uint32_t r_lld_con_frm_isr_eco(uint32_t link_id, uint32_t arg1, uint32_t arg2)
{
    typedef uint32_t (*check_fn)(uint32_t, uint32_t, uint32_t);
    typedef const uint8_t *(*get_config_fn)(uint32_t);
    typedef void (*hook_fn)(const uint8_t *);

    uintptr_t slot = (uintptr_t)lld_con_env + (link_id << 2);
    uintptr_t env = *(const alias_u32 *)slot;
    uint32_t flags = *(const alias_u16 *)(env + 132u);

    uint32_t result = ((check_fn)r_ip_funcs_p[2012u / 4u])(
        link_id, (flags >> 8) & 1u, arg2);
    if (result != 0u)
        return result;

    const uint8_t *config =
        ((get_config_fn)r_plf_funcs_p[240u / 4u])(0u);
    if (config[25] == 2u)
        ((hook_fn)r_ip_funcs_p[2520u / 4u])(config);

    r_lld_con_frm_isr(link_id, arg1, arg2);
    return ble_con_evt_status_update(link_id, 0u);
}
