/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t bt_mesh_timer_remaining_get(void *timer);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_debug(const char *fmt, ...);

void path_cfm_send_start(uint16_t duration, int err, void *cb_data)
{
    (void)duration;
    if (err) {
        bt_mesh_lib_log_error("Send start, failed to send Path Confirmation");
        return;
    }

    uint8_t *disc = (uint8_t *)cb_data;
    uint8_t *fsm = *(uint8_t **)(disc + 8);
    if (!fsm) {
        bt_mesh_lib_log_error("Empty corresponding discovery table entry");
        return;
    }

    void *timer = *(void **)(fsm + 44);
    if (bt_mesh_timer_remaining_get(timer) != 0) {
        uint8_t *fsm2 = *(uint8_t **)(disc + 8);
        fsm2[41] = 1;
        bt_mesh_lib_log_debug("FwPathCfmSent");
    }
}
