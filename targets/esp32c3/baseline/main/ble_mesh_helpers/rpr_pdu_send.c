/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *bt_mesh_ext_model_get_user_data(void *model);
extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern const char *bt_mesh_rpr_state_2_str(uint8_t state);
extern void bt_mesh_rpr_srv_send_outbound_report(void *srv, uint8_t status);
extern int bt_mesh_ext_prov_pdu_check(uint8_t type, uint16_t len, uint32_t flag);
extern int bt_mesh_rpr_srv_send_prov_pdu(uint8_t type, void *data, uint16_t len);
extern void notify_rpr_srv_link_open_event(void *srv, uint8_t status);
extern void *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_ext_prov_clear_tx(void *link, int flag);
extern void bt_mesh_ext_prov_link_set_pb_remote_cbd(void *link, int val);
extern void bt_mesh_ext_prov_link_set_pb_remote_reset(void *link, int val);
extern void bt_mesh_ext_prov_link_set_pb_remote_csp(void *link, int val);
extern void bt_mesh_ext_prov_link_pb_remote_close(void *link, int reason);
extern int bt_mesh_lib_log_error(const char *fmt, ...);
extern int bt_mesh_lib_log_warn(const char *fmt, ...);

void rpr_pdu_send(void *model, void *ctx, void *buf)
{
    (void)ctx;
    uint8_t *srv = (uint8_t *)bt_mesh_ext_model_get_user_data(model);
    if (!srv) {
        bt_mesh_lib_log_error("No Remote Provisioning Server context provided");
        return;
    }

    uint8_t state = srv[64];
    if (state != 2) {
        bt_mesh_lib_log_warn("Link not active, state: %s", bt_mesh_rpr_state_2_str(state));
        return;
    }

    uint8_t pdu_num = bt_mesh_ext_buf_simple_pull_u8(buf);
    if ((uint32_t)pdu_num != (uint32_t)srv[81] + 1U) {
        bt_mesh_lib_log_warn("Mismatch OutboundPDUNumber %d, expected %d", pdu_num, (uint32_t)srv[81] + 1U);
        bt_mesh_rpr_srv_send_outbound_report(srv, 0);
        return;
    }

    uint8_t type = bt_mesh_ext_buf_simple_pull_u8(buf);
    uint16_t len = *(uint16_t *)((uint8_t *)buf + 4);
    if (!bt_mesh_ext_prov_pdu_check(type, len, 0)) {
        bt_mesh_lib_log_error("Invalid RP PDU Send, type 0x%02x, len %d", type, len);
        return;
    }

    uint8_t nppi = srv[94];
    srv[64] = 3;
    if (nppi == 3) {
        if (bt_mesh_rpr_srv_send_prov_pdu(type, *(void **)buf, *(uint16_t *)((uint8_t *)buf + 4)) != 0) {
            typedef void *(*fn4_t)(void);
            void *link = (*(fn4_t *)((uint8_t *)bt_mesh_ext_funcs_get() + 4))();
            bt_mesh_ext_prov_clear_tx(link, 1);
            bt_mesh_ext_prov_link_set_pb_remote_cbd(link, 0);
            bt_mesh_ext_prov_link_set_pb_remote_reset(link, 0);
            bt_mesh_ext_prov_link_set_pb_remote_csp(link, 1);
            bt_mesh_ext_prov_link_pb_remote_close(link, state);
            bt_mesh_lib_log_error("Failed to send rp pdu %u", type);
        }
        return;
    }

    if (pdu_num == 1) {
        notify_rpr_srv_link_open_event(srv, 0);
    }
    bt_mesh_rpr_srv_send_outbound_report(srv, 0);
    typedef void (*fn592_t)(uint8_t, void *);
    (*(fn592_t *)((uint8_t *)bt_mesh_ext_funcs_get() + 592))(type, *(void **)buf);
}
