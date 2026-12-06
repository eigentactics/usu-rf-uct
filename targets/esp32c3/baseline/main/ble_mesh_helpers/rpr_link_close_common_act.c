/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern const uint32_t *bt_mesh_ext_config_get(void);
extern const uintptr_t *bt_mesh_ext_funcs_get(void);
extern int bt_mesh_ext_prov_bearer_ctl_send(void *link, uint32_t op, const void *data, size_t len);
extern void send_rpr_srv_link_status(void *model, const void *uuid, uint32_t status);
extern int send_rpr_link_report(void *srv, uint32_t status);
extern void bt_mesh_lib_log_info(const char *fmt, ...);

void rpr_link_close_common_act(void *srv_arg, const void *uuid, uint32_t reason)
{
    uint8_t *srv = (uint8_t *)srv_arg;
    uint8_t r = (uint8_t)reason;

    bt_mesh_lib_log_info("PB-Remote, send Link Close, reason 0x%02x", reason);

    if ((bt_mesh_ext_config_get()[0] & 8U) != 0 &&
        (bt_mesh_ext_config_get()[1] & 32U) != 0 &&
        *(const uint32_t *)(srv + 104) == 2U) {
        void (*fn_close)(void *) = (void (*)(void *))bt_mesh_ext_funcs_get()[292 / 4];
        void *(*fn_conn)(void *) = (void *(*)(void *))bt_mesh_ext_funcs_get()[104 / 4];
        void *(*fn_link)(void) = (void *(*)(void))bt_mesh_ext_funcs_get()[4 / 4];
        fn_close(fn_conn(fn_link()));
    } else {
        void *(*fn_link)(void) = (void *(*)(void))bt_mesh_ext_funcs_get()[4 / 4];
        void *link = fn_link();
        bt_mesh_ext_prov_bearer_ctl_send(link, 2, &r, 1);
    }

    *(srv + 64) = 4;
    *(srv + 109) = r;
    *(srv + 110) = 8;
    send_rpr_srv_link_status(*(void * const *)srv, uuid, 0);

    *(srv + 64) = 0;
    send_rpr_link_report(srv, *(srv + 110));

    if (*(srv + 19) != 0) {
        bt_mesh_lib_log_info("RecyRprScnCauseLnkCls");
        *(srv + 19) = 0;
        *(srv + 32) = 0;
        void *items = *(void **)(srv + 48);
        const uint8_t *cfg = (const uint8_t *)bt_mesh_ext_config_get();
        uint16_t max_items = *(const uint16_t *)(cfg + 32);
        memset(items, 0, (size_t)max_items * 24U);
    }
}
