/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

struct rpr_scan_stop_evt {
    void *model;
    uint8_t uuid[16];
    uint16_t net_idx;
    uint16_t addr;
    uint8_t pad[12];
};

extern void *bt_mesh_ext_funcs_get(void);
extern void *bt_mesh_ext_config_get(void);
extern const char *bt_hex(const void *buf, size_t len);
extern int bt_mesh_lib_log_info(const char *fmt, ...);

void notify_rpr_scan_stop_event(uint8_t *srv)
{
    struct rpr_scan_stop_evt evt = {0};
    evt.model = *(void **)srv;
    memcpy(evt.uuid, srv + 32, 16);
    evt.net_idx = *(uint16_t *)(srv + 30);
    evt.addr = *(uint16_t *)(srv + 28);

    bt_mesh_lib_log_info("RprScnForUidStp:%s", bt_hex(srv + 32, 16));

    typedef void (*evt_cb_t)(uint8_t evt, const void *param, uint32_t len);
    evt_cb_t cb = *(evt_cb_t *)((uint8_t *)bt_mesh_ext_funcs_get() + 724);
    uint8_t evt_id = *((const uint8_t *)bt_mesh_ext_config_get() + 128);
    cb(evt_id, &evt, 36);
}
