/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void *p_llm_env;
extern void r_llm_cmd_cmp_send(uint16_t opcode, uint8_t status);
extern void r_ble_log_internal_x1(uint32_t log_id, uint32_t value);

static unsigned char *per_adv_state_byte(unsigned int index)
{
    const unsigned char *env = p_llm_env;
    unsigned char *activities;

    /* The ILP32 activity-table pointer is stored at environment offset 8. */
    memcpy(&activities, env + 8, sizeof activities);
    return activities + 68u * index + 64u;
}

int lld_per_adv_end_ind_handler(uint16_t msgid, const void *param,
                               uint16_t dest_id, uint16_t src_id)
{
    const unsigned char *ind = param;
    unsigned int index = ind[0];

    (void)msgid;
    (void)dest_id;
    (void)src_id;

    if (*per_adv_state_byte(index) == 13u) {
        r_llm_cmd_cmp_send(0x2040u, 0u);

        /* Reload the index and table after the command-complete call. */
        index = ind[0];
        *per_adv_state_byte(index) = 10u;
        r_ble_log_internal_x1(0x404e01c5u, index | 0x0a00u);
    }

    return 0;
}
