/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t bt_mesh_path_disc_interval_get(void);
extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_timer_submit(void *timer, uint32_t timeout);
extern void path_origin_fsm_loop(void *fsm, int event);

void path_echo_req_send_start(uint16_t duration, int err, void *cb_data)
{
    (void)duration;
    if (err) {
        bt_mesh_lib_log_error("Send start, failed to send Path Echo Request");
        return;
    }

    uint8_t *fwd = (uint8_t *)cb_data;
    uint32_t interval = (bt_mesh_path_disc_interval_get() & 1) ? 30000 : 5000;
    bt_mesh_lib_log_info("Start Path Echo Reply Timeout timer, %ldms");
    bt_mesh_timer_submit(*(void **)(fwd + 64), interval);
    path_origin_fsm_loop(*(void **)(fwd + 12), 5);
}
