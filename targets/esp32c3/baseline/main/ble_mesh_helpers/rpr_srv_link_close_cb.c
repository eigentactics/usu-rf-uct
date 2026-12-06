/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern void *bt_mesh_ext_prov_link_get_pb_remote_uuid(void *link);
extern void *find_rpr_srv_with_condition(const void *cond, void *pred);
extern int find_rpr_srv_with_condition_uuid(const void *srv, const void *uuid);
extern uint32_t bt_mesh_ext_prov_link_get_pb_remote_cbd(void *link);
extern uint32_t bt_mesh_ext_prov_link_get_pb_remote_reset(void *link);
extern uint32_t bt_mesh_ext_prov_link_get_pb_remote_csp(void *link);
extern const uint32_t *bt_mesh_ext_config_get(void);
extern const uintptr_t *bt_mesh_ext_funcs_get(void);
extern void *bt_mesh_ext_prov_link_get_link_id(void *link);
extern int send_rpr_link_report(void *srv, uint32_t status);
extern void notify_rpr_srv_link_open_event(void *srv, uint32_t evt);
extern void notify_rpr_srv_link_close_event(void *srv, uint32_t cbd);
extern void abort_rpr_srv_pdu_transfer(void *srv);
extern int bt_mesh_ext_prov_bearer_ctl_send(void *link, uint32_t op, const void *data, size_t len);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern const char *bt_hex(const void *buf, size_t len);

/* rpr.c.o inlines bt_mesh_rpr_state_2_str (.LC29-.LC33, .LC38). */
static const char *rpr_state_str(uint8_t state)
{
    switch (state) {
    case 0: return "Idle";
    case 1: return "Opening";
    case 2: return "Active";
    case 3: return "Outbound Packet Transfer";
    case 4: return "Closing";
    default: return "Unknown state";
    }
}

void rpr_srv_link_close_cb(void *link, uint32_t reason)
{
    uint8_t r = (uint8_t)reason;
    if (link == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return;
    }

    const void *uuid = bt_mesh_ext_prov_link_get_pb_remote_uuid(link);
    uint8_t *srv = (uint8_t *)find_rpr_srv_with_condition(uuid, (void *)find_rpr_srv_with_condition_uuid);
    if (srv == NULL) {
        bt_mesh_lib_log_error("Remote Provisioning Server not exists");
        return;
    }

    const char *state_str = rpr_state_str(*(srv + 64));
    bt_mesh_lib_log_info("Closing PB-Remote Link, state: %s, uuid %s", state_str,
                         bt_hex(bt_mesh_ext_prov_link_get_pb_remote_uuid(link), 16));

    uint32_t cbd = bt_mesh_ext_prov_link_get_pb_remote_cbd(link);
    uint32_t rst = bt_mesh_ext_prov_link_get_pb_remote_reset(link);
    bt_mesh_lib_log_info("Closing PB-Remote Link, reason 0x%02x, cbd %d, reset %d", r, cbd, rst);

    if (bt_mesh_ext_config_get()[0] & 2U) {
        void (*fn)(int, int, void *) = (void (*)(int, int, void *))bt_mesh_ext_funcs_get()[280 / 4];
        void *l = ((void *(*)(void))bt_mesh_ext_funcs_get()[4 / 4])();
        void *lid = bt_mesh_ext_prov_link_get_link_id(l);
        fn(1, 1, lid);
    }

    uint8_t state = *(srv + 64);
    if (state <= 1U) {
        void (*fn)(void *, uint32_t) = (void (*)(void *, uint32_t))bt_mesh_ext_funcs_get()[588 / 4];
        fn(link, r);
        if (state == 0U) {
            return;
        }
        *(srv + 64) = 0;
        send_rpr_link_report(srv, 5);
        notify_rpr_srv_link_open_event(srv, 5);
    } else if (state <= 3U) {
        if (*(srv + 94) == 3U && bt_mesh_ext_prov_link_get_pb_remote_cbd(link) == 0U) {
            *(srv + 64) = 4;
            *(srv + 109) = r;
            abort_rpr_srv_pdu_transfer(srv);
            *(srv + 110) = bt_mesh_ext_prov_link_get_pb_remote_csp(link) ? 10U : 7U;
            bt_mesh_lib_log_info("SetRprLnkClsRsn:%d", *(srv + 110));
        } else {
            void (*fn)(void *, uint32_t) = (void (*)(void *, uint32_t))bt_mesh_ext_funcs_get()[588 / 4];
            fn(link, r);
            *(srv + 64) = 0;
            *(srv + 109) = r;
            abort_rpr_srv_pdu_transfer(srv);
            *(srv + 110) = 6;
            bt_mesh_lib_log_info("SetRprLnkClsRsn:%d", 6);
        }

        if (bt_mesh_ext_prov_link_get_pb_remote_cbd(link) == 0U &&
            bt_mesh_ext_prov_link_get_pb_remote_reset(link) == 0U) {
            bt_mesh_lib_log_info("PB-Remote, send Link Close, reason 0x%02x", r);
            if ((bt_mesh_ext_config_get()[0] & 8U) != 0 &&
                ((int (*)(void *))bt_mesh_ext_funcs_get()[104 / 4])(link) != 0) {
                void (*fn_close)(void *) = (void (*)(void *))bt_mesh_ext_funcs_get()[292 / 4];
                void *(*fn_conn)(void *) = (void *(*)(void *))bt_mesh_ext_funcs_get()[104 / 4];
                fn_close(fn_conn(link));
            } else {
                void *l = ((void *(*)(void))bt_mesh_ext_funcs_get()[4 / 4])();
                bt_mesh_ext_prov_bearer_ctl_send(l, 2, &r, 1);
            }
        }

        if (*(srv + 64) == 4U) {
            void (*fn)(void *, uint32_t) = (void (*)(void *, uint32_t))bt_mesh_ext_funcs_get()[588 / 4];
            fn(link, r);
            *(srv + 64) = 0;
        }
        send_rpr_link_report(srv, *(srv + 110));
    } else if (state == 4U) {
        void (*fn)(void *, uint32_t) = (void (*)(void *, uint32_t))bt_mesh_ext_funcs_get()[588 / 4];
        fn(link, r);
        *(srv + 64) = 0;
        send_rpr_link_report(srv, *(srv + 110));
    } else {
        return;
    }

    uint32_t cbd_end = bt_mesh_ext_prov_link_get_pb_remote_cbd(link);
    notify_rpr_srv_link_close_event(srv, cbd_end != 0U ? 1U : 0U);
}
