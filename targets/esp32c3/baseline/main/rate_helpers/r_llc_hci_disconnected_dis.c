/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t r_llc_hci_disconnected_dis(uint32_t link_id, uint32_t status,
                                    uint32_t reason)
{
    /* r_ip_funcs_p[344] = r_llc_disconnect_end(link_id, status, reason): retail
       tail-calls it with entry a0..a2 unchanged. */
    typedef uint32_t (*handler_t)(uint32_t, uint32_t, uint32_t);
    handler_t handler = (handler_t)r_ip_funcs_p[1376u / 4u];
    return handler(link_id, status, reason);
}
