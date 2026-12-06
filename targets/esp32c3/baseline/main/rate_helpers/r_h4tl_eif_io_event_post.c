/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

uint32_t r_h4tl_eif_io_event_post(void)
{
    typedef uint32_t (*event_post_fn)(uint32_t);
    return ((event_post_fn)r_plf_funcs_p[11])(1u);
}
