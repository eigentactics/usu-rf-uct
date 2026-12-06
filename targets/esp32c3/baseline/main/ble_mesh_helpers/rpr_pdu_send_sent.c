/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern void *bt_mesh_ext_prov_link_get_pb_remote_data(void *link);
extern void *bt_mesh_ext_prov_link_get_prot_timer(void *link);
extern const uint32_t *bt_mesh_ext_config_get(void);
extern int bt_mesh_ext_timer_submit(void *timer, uint32_t ms);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);

void rpr_pdu_send_sent(int err, void *cb_data)
{
    void *link = cb_data;
    if (link == NULL) {
        bt_mesh_lib_log_error("No PB-Remote client data provided");
        return;
    }

    if (bt_mesh_ext_prov_link_get_pb_remote_data(link) == NULL) {
        bt_mesh_lib_log_error("No PB-Remote client data provided");
        return;
    }

    const uint8_t *data = (const uint8_t *)bt_mesh_ext_prov_link_get_pb_remote_data(link);
    if (err != 0) {
        bt_mesh_lib_log_error("Failed to send RP PDU Send (err %d)", err);
        return;
    }

    bt_mesh_lib_log_info("RP PDU Send sent, outbound %d timer submit", *(data + 12));
    void *timer = bt_mesh_ext_prov_link_get_prot_timer(link);
    uint32_t timeout = bt_mesh_ext_config_get()[8 / 4];
    bt_mesh_ext_timer_submit(timer, timeout + 10000U);
}
