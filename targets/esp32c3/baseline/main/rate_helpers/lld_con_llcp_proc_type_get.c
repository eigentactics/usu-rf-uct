/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t lld_con_llcp_proc_type_get(uint32_t link_id)
{
    typedef uintptr_t (*get_base_fn)(uint32_t);
    get_base_fn get_base = (get_base_fn)r_ip_funcs_p[583];
    uintptr_t base = get_base(link_id);
    uint32_t offset = ((link_id + 24u) << 1) + 13u;

    return *(const uint8_t *)(base + offset);
}
