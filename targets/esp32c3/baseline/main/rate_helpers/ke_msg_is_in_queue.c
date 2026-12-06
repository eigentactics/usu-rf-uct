/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ke_env[];
extern uint32_t ke_msg_find_by_id(uint32_t id, uint8_t *queue);

uint32_t ke_msg_is_in_queue(uint32_t id)
{
    if (ke_msg_find_by_id(id, ke_env) != 0)
        return 1;

    return ke_msg_find_by_id(id, ke_env + 8) != 0;
}
