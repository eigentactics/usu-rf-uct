/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern void *bt_mesh_ext_model_get_user_data(void *model);
extern const uint32_t *bt_mesh_ext_config_get(void);
extern const uintptr_t *bt_mesh_ext_funcs_get(void);
extern void *bt_mesh_ext_prov_link_get_link_id(void *link);
extern void abort_rpr_srv_pdu_transfer(void *srv);
extern void rpr_link_close_common_act(void *srv, const void *uuid, uint32_t reason);
extern void send_rpr_srv_link_status(void *model, const void *uuid, uint32_t status);
extern int send_rpr_link_report(void *srv, uint32_t status);
extern void bt_mesh_nppi_provision(void *link, uint32_t addr, const void *dev_key, uint32_t flag);
extern void notify_rpr_srv_link_close_event(void *srv, uint32_t evt);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);

void bt_mesh_rpr_srv_recv_link_close(void *model, const void *uuid, uint32_t reason)
{
    if (model == NULL || uuid == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return;
    }

    uint8_t *srv = (uint8_t *)bt_mesh_ext_model_get_user_data(model);
    if (srv == NULL) {
        bt_mesh_lib_log_error("No Remote Provisioning Server context provided");
        return;
    }

    if (bt_mesh_ext_config_get()[0] & 2U) {
        void (*fn)(int, int, void *) = (void (*)(int, int, void *))bt_mesh_ext_funcs_get()[280 / 4];
        void *link = ((void *(*)(void))bt_mesh_ext_funcs_get()[4 / 4])();
        void *link_id = bt_mesh_ext_prov_link_get_link_id(link);
        fn(1, 1, link_id);
    }

    bt_mesh_lib_log_info("RecvLnkClsFrmRprCli:LnkState:%d:Nppi:%d", *(srv + 64), *(srv + 94));
    uint8_t state = *(srv + 64);

    if (state == 3) {
        abort_rpr_srv_pdu_transfer(srv);
        rpr_link_close_common_act(srv, uuid, reason);
    } else if (state < 3) {
        if (state == 1) {
            rpr_link_close_common_act(srv, uuid, reason);
        } else if (state == 2) {
            abort_rpr_srv_pdu_transfer(srv);
            if (*(srv + 94) == 3) {
                rpr_link_close_common_act(srv, uuid, reason);
            } else if (reason == 0) {
                void (*fn)(void *, uint32_t) = (void (*)(void *, uint32_t))bt_mesh_ext_funcs_get()[588 / 4];
                void *link = ((void *(*)(void))bt_mesh_ext_funcs_get()[4 / 4])();
                fn(link, 0);
                *(srv + 64) = 4;
                send_rpr_srv_link_status(model, uuid, 0);
                *(srv + 64) = 0;
                send_rpr_link_report(srv, 8);
                bt_mesh_nppi_provision(NULL, 0, NULL, 0);
            } else if (reason == state) {
                void (*fn)(void *, uint32_t) = (void (*)(void *, uint32_t))bt_mesh_ext_funcs_get()[588 / 4];
                void *link = ((void *(*)(void))bt_mesh_ext_funcs_get()[4 / 4])();
                fn(link, reason);
                *(srv + 64) = 0;
                send_rpr_srv_link_status(model, uuid, 0);
            }
        }
    } else if (state == 4) {
        send_rpr_srv_link_status(model, uuid, 0);
    }

    notify_rpr_srv_link_close_event(srv, 0);
}
