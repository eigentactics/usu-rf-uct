/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void bt_mesh_timer_submit(void *timer, uint32_t timeout);
extern void bt_mesh_timer_free(void *timer);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

void chunk_transfer_send_start(uint16_t duration, int err, void *cb_data)
{
    uint8_t *cli = (uint8_t *)cb_data;
    (void)duration;

    if (err == 0) {
        bt_mesh_timer_submit(*(void **)(cli + 104), 500u);
        return;
    }

    bt_mesh_lib_log_error("Failed to send BLOB Chunk Transfer");
    bt_mesh_timer_free(cli + 104);
    cli[79] &= (uint8_t)~0x08u;
}
