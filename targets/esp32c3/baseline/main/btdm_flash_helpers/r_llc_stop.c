/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct llc_env_tag;
extern struct llc_env_tag *llc_env[];

extern void r_llc_llcp_state_set(uint8_t link_id, uint8_t proc_id,
                                 uint8_t state);
extern void r_ke_state_set(uint16_t task_id, uint8_t state);
extern void r_ke_msg_send_basic(uint16_t msg_id, uint16_t dest_id,
                                uint16_t src_id);
extern uintptr_t r_ble_log_internal_x1(uint32_t log_id, uint32_t arg);

uintptr_t r_llc_stop(uint8_t link_id)
{
    const uint16_t task_id = (uint16_t)(((uint32_t)link_id << 8) | 1u);

    if (llc_env[link_id] != 0)
        r_llc_llcp_state_set(link_id, 2u, 3u);

    r_ke_state_set(task_id, 255u);
    r_ke_msg_send_basic(260u, task_id, task_id);

    /* Forward the final call's RV32 a0 result. */
    return r_ble_log_internal_x1(UINT32_C(0x400f0076), link_id);
}
