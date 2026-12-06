/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int send_msg_with_u8(void *common, uint8_t val);

int bt_mesh_directed_ctl_relay_retransmit_set(void *common, uint8_t retransmit)
{
    return send_msg_with_u8(common, retransmit);
}
