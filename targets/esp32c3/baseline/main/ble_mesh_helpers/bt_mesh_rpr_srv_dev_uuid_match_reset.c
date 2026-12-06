/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t rpr_srv_match_info[18];

void bt_mesh_rpr_srv_dev_uuid_match_reset(void)
{
    volatile uint32_t *p32 = (volatile uint32_t *)rpr_srv_match_info;
    p32[0] = 0;
    p32[1] = 0;
    p32[2] = 0;
    p32[3] = 0;
    *(volatile uint16_t *)&p32[4] = 0;
}
