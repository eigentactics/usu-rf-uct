/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const unsigned char *volatile lld_con_env[];

extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);
extern void r_lld_con_frm_skip_isr(uint32_t link_id);
extern uint32_t ble_con_evt_status_update(uint32_t event_id, uint32_t status);

uint32_t r_lld_con_frm_skip_isr_hack(uint32_t link_id)
{
    const volatile unsigned char *env = lld_con_env[link_id];
    uint32_t log_byte = env[143];
    uint32_t event_id = env[142];

    r_ble_log_internal_x1(UINT32_C(0x40430113),
                         (log_byte << 8) | link_id);
    r_lld_con_frm_skip_isr(link_id);
    return ble_con_evt_status_update(event_id, 0);
}
