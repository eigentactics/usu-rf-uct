/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const unsigned char *volatile llc_env[];
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);
extern void r_llc_proc_timer_set(uint32_t link_id, uint32_t timer_id,
                                 uint32_t enable);
extern void r_llc_disconnect(uint32_t link_id, uint32_t reason,
                             uint32_t immediate);

/* The controller environment layout is opaque to this translation unit. */
typedef uint16_t env_halfword_t __attribute__((__may_alias__));

uint32_t ll_terminate_ind_handler(uint32_t link_id,
                                  const void *indication,
                                  uint32_t event_counter)
{
    const unsigned char *env = llc_env[link_id];
    const volatile unsigned char *pdu = indication;
    uint32_t logged_reason = pdu[1];

    r_ble_log_internal_x1(UINT32_C(0x404f0093),
                         (logged_reason << 24) |
                         (link_id << 16) |
                         event_counter);

    r_llc_proc_timer_set(link_id, 0, 0);
    r_llc_proc_timer_set(link_id, 1, 0);

    uint32_t flags = *(const volatile env_halfword_t *)(env + 66);
    uint32_t reason = pdu[1];
    r_llc_disconnect(link_id, reason, (flags ^ UINT32_C(1)) & UINT32_C(1));

    return 0;
}
