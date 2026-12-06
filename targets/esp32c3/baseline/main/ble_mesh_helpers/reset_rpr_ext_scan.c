/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void bt_mesh_ext_free_buf(void *buf);
extern void bt_mesh_ext_timer_free(void *timer);
extern int bt_mesh_lib_log_info(const char *fmt, ...);

void reset_rpr_ext_scan(uint8_t *ext_scan)
{
    for (uint32_t i = 0; i < ext_scan[5]; i++) {
        bt_mesh_ext_free_buf(*(void **)(ext_scan + 12 + i * 8));
    }
    memset(ext_scan, 0, 164);
    bt_mesh_ext_timer_free(ext_scan + 164);
    bt_mesh_lib_log_info("RstRprExtScn:Src:%04x", *(uint16_t *)(ext_scan + 168));
    *(uint16_t *)(ext_scan + 168) = 0;
    *(uint16_t *)(ext_scan + 170) = 0xffff;
}
