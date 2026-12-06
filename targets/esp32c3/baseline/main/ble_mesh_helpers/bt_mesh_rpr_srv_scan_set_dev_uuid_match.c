/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t rpr_srv_match_info[18];
extern int bt_mesh_lib_log_error(const char *fmt, ...);

int bt_mesh_rpr_srv_scan_set_dev_uuid_match(uint8_t offset, uint8_t len, const uint8_t *uuid)
{
    if (len == 0) {
        rpr_srv_match_info[0] = offset;
        volatile uint16_t *p16 = (volatile uint16_t *)(rpr_srv_match_info + 2);
        for (int i = 0; i < 8; i++) {
            p16[i] = 0;
        }
        rpr_srv_match_info[1] = 0;
        return 0;
    }

    if (!uuid || (int)offset + (int)len > 16) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    volatile uint16_t *p16 = (volatile uint16_t *)(rpr_srv_match_info + 2);
    for (int i = 0; i < 8; i++) {
        p16[i] = 0;
    }
    rpr_srv_match_info[0] = offset;
    rpr_srv_match_info[1] = len;
    memcpy(rpr_srv_match_info + 2, uuid, len);
    return 0;
}
