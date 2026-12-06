/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

struct rpr_ext_scan_stop_evt {
    void *model;
    uint8_t uuid[16];
    uint8_t timeout;
    uint8_t index;
    uint16_t net_idx;
    uint16_t addr;
    uint8_t pad[10];
};

extern void *bt_mesh_ext_funcs_get(void);
extern void *bt_mesh_ext_config_get(void);
extern const char *bt_hex(const void *buf, size_t len);
extern int bt_mesh_lib_log_info(const char *fmt, ...);

void notify_rpr_ext_scan_stop_event(uint8_t *srv, uint8_t *ext_scan)
{
    uint8_t *base = *(uint8_t **)(srv + 52);
    uint8_t idx = (uint8_t)((ext_scan - base) / 172);

    struct rpr_ext_scan_stop_evt evt = {0};
    evt.model = *(void **)srv;
    memcpy(evt.uuid, srv + 32, 16);
    evt.timeout = ext_scan[160];
    evt.index = idx;
    evt.net_idx = *(uint16_t *)(ext_scan + 170);
    evt.addr = *(uint16_t *)(ext_scan + 168);

    bt_mesh_lib_log_info("RprExtScnForUidStp:%s", bt_hex(srv + 32, 16));

    typedef void (*evt_cb_t)(uint8_t evt, const void *param, uint32_t len);
    evt_cb_t cb = *(evt_cb_t *)((uint8_t *)bt_mesh_ext_funcs_get() + 724);
    uint8_t evt_id = *((const uint8_t *)bt_mesh_ext_config_get() + 130);
    cb(evt_id, &evt, 36);
}
