/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;

typedef uint8_t *llc_env_slot_t __attribute__((__may_alias__));
typedef uint16_t llc_flags_t __attribute__((__may_alias__));
typedef void (*llc_ip_fn_t)(uint32_t, uint32_t, uint32_t);

uint32_t ll_terminate_ind_handler(uint32_t link_id, void *pdu)
{
    uint8_t *env =
        *(const llc_env_slot_t *)(llc_env + (link_id << 2));

    ((llc_ip_fn_t)r_ip_funcs_p[1676 / 4])(link_id, 0, 0);
    ((llc_ip_fn_t)r_ip_funcs_p[1676 / 4])(link_id, 1, 0);

    void **ip_funcs = r_ip_funcs_p;
    uint32_t flags = *(const llc_flags_t *)(env + 66);
    uint32_t reason = ((const uint8_t *)pdu)[1];

    ((llc_ip_fn_t)ip_funcs[1372 / 4])(link_id, reason, (flags ^ 1u) & 1u);
    return 0;
}
