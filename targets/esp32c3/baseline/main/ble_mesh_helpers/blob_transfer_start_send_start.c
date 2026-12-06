/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void bt_mesh_timer_submit(void *timer, uint32_t timeout);
extern void bt_mesh_timer_free(void *timer);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

void blob_transfer_start_send_start(uint16_t duration, int err, void *cb_data)
{
    uint8_t *cli = (uint8_t *)cb_data;
    (void)duration;

    if (err == 0) {
        uint32_t timeout = ((uint32_t)*(const uint16_t *)(cli + 72) + 2u) * 10000u +
                           (uint32_t)cli[78] * 100u;
        bt_mesh_timer_submit(*(void **)(cli + 84), timeout);
        return;
    }

    bt_mesh_lib_log_error("Failed to send BLOB Transfer Start");
    bt_mesh_timer_free(cli + 84);
    cli[79] &= (uint8_t)~0x02u;
}
