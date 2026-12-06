/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

uint32_t btdm_hci_tl_io_event_post(void)
{
    typedef uint32_t (*post_fn)(uint32_t);

    return ((post_fn)r_plf_funcs_p[11])(1u);
}
