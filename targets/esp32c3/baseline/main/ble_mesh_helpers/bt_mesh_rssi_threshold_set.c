/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern int send_msg_with_u8(void *common, uint8_t val);

int bt_mesh_rssi_threshold_set(void *common, uint8_t rssi_margin)
{
    if (rssi_margin > 50u) {
        bt_mesh_lib_log_error("Invalid rssi margin 0x%02x", rssi_margin);
        return -22;
    }

    return send_msg_with_u8(common, rssi_margin);
}
