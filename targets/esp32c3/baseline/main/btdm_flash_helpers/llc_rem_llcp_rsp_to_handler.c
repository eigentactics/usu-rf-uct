/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

extern void r_llc_disconnect(uint8_t link_id, uint8_t reason, bool immediate);

int llc_rem_llcp_rsp_to_handler(uint16_t msgid, const void *param,
                               uint16_t dest_id, uint16_t src_id)
{
    (void)msgid;
    (void)param;
    (void)src_id;

    r_llc_disconnect((uint8_t)(dest_id >> 8), 0x22, true);
    return 0;
}
