/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

struct llc_env_tag;

extern struct llc_env_tag *llc_env[];
extern void *r_llc_proc_get(uint32_t link_id, uint32_t proc_id);
extern uint32_t r_llc_proc_state_get(void *proc);
extern void r_ble_log_internal_x2(uint32_t event, uint32_t arg1, uint32_t arg2);
extern void r_llm_get_preferred_phys(uint8_t *tx_phy, uint8_t *rx_phy);
extern uint32_t r_llc_rem_phy_upd_proc_continue(uint32_t link_id,
                                               uint32_t state,
                                               uint32_t status);

uint32_t r_llc_rem_phy_upd_proc_continue_eco(uint32_t link_id,
                                           uint32_t state,
                                           uint32_t status)
{
    uint8_t *env = (uint8_t *)llc_env[link_id];
    void *proc = r_llc_proc_get(link_id, 1u);
    uint16_t field;

    memcpy(&field, env + 66, sizeof field);
    r_ble_log_internal_x2(UINT32_C(0x404f00bb),
                          (uint32_t)field | (link_id << 16) | (state << 24),
                          status);

    if (r_llc_proc_state_get(proc) == 5u)
        r_llm_get_preferred_phys(env + 38, env + 39);

    return r_llc_rem_phy_upd_proc_continue(link_id, state, status);
}
