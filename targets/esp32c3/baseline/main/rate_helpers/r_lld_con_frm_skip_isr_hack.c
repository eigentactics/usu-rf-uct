/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void r_lld_con_frm_skip_isr(uint32_t);
extern uint32_t ble_con_evt_status_update(uint32_t, uint32_t);

typedef uint32_t env_word_t __attribute__((__may_alias__));

uint32_t r_lld_con_frm_skip_isr_hack(uint32_t link_id)
{
    uintptr_t slot = (uintptr_t)lld_con_env + (link_id << 2);
    uintptr_t env = *(const volatile env_word_t *)slot;
    uint32_t status = *(const volatile uint8_t *)(env + 142u);

    r_lld_con_frm_skip_isr(link_id);
    return ble_con_evt_status_update(status, 0u);
}
