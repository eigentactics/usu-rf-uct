/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>

extern void *find_rpr_srv_with_condition(const void *cond, void *pred);
extern bool find_rpr_srv_with_condition_addr(const void *srv, const void *addr);
extern bool find_rpr_srv_with_condition_uuid(const void *srv, const void *uuid);
extern int send_rpr_link_report(void *srv, uint32_t status);
extern void notify_rpr_srv_link_open_event(void *srv, uint32_t reason);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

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

int bt_mesh_rpr_srv_recv_link_ack(const void *cond, uint32_t use_uuid)
{
    if (cond == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    uint8_t *srv = (uint8_t *)find_rpr_srv_with_condition(
        cond,
        use_uuid ? (void *)find_rpr_srv_with_condition_uuid : (void *)find_rpr_srv_with_condition_addr);
    if (srv == NULL) {
        bt_mesh_lib_log_error("Remote Provisioning Server not exists");
        return -19;
    }

    if (*(srv + 64) != 1) {
        bt_mesh_lib_log_error("Invalid link state for Link ACK, state: %s", rpr_state_str(*(srv + 64)));
        return -22;
    }

    *(srv + 64) = 2;
    *(uint32_t *)(srv + 104) = use_uuid ? 1U : 2U;
    int err = send_rpr_link_report(srv, 0);
    notify_rpr_srv_link_open_event(srv, (err == 0) ? 0U : 5U);
    return err;
}
