/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t r_llc_proc_collision_check(uint32_t link_id, uint32_t proc_id)
{
    typedef uint32_t (*proc_id_get_fn)(uint32_t, uint32_t);
    proc_id_get_fn proc_id_get =
        (proc_id_get_fn)r_ip_funcs_p[1656u / sizeof(void *)];
    uint32_t local_proc_id = proc_id_get(link_id, 0u);

    if (local_proc_id == proc_id)
        return 35u;

    if (local_proc_id == 5u || local_proc_id == 6u || local_proc_id == 9u)
        return 42u;

    return 0u;
}
