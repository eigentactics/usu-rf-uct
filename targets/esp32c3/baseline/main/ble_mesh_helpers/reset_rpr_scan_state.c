/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void bt_mesh_ext_mutex_lock(void *mutex);
extern void bt_mesh_ext_mutex_unlock(void *mutex);
extern void bt_mesh_ext_timer_cancel(void *timer);
extern void *bt_mesh_ext_config_get(void);
extern int bt_mesh_lib_log_info(const char *fmt, ...);

void reset_rpr_scan_state(uint8_t *srv)
{
    bt_mesh_ext_mutex_lock(*(void **)(srv + 4));
    bt_mesh_ext_timer_cancel(*(void **)(srv + 24));
    *(uint32_t *)(srv + 16) = 0;
    *(uint32_t *)(srv + 20) = 0;
    memset(srv + 32, 0, 16);
    *(uint16_t *)(srv + 28) = 0;
    *(uint16_t *)(srv + 30) = 0xffff;
    uint16_t max_items = *(const uint16_t *)((const uint8_t *)bt_mesh_ext_config_get() + 32);
    memset(*(void **)(srv + 48), 0, (size_t)max_items * 24);
    bt_mesh_ext_mutex_unlock(*(void **)(srv + 4));
    bt_mesh_lib_log_info("RstRprScn");
}
