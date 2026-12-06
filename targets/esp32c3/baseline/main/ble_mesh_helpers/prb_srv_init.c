/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

/*
 * Link this replacement against the original module state and callback.
 * If prb_srv or update_private_beacon_random is local in the archive member,
 * expose that same object or function; do not substitute a separate instance.
 *
 * The listing does not contain the log strings. The prb_srv_init_* bindings
 * below must be aliases for the corresponding original data symbols in
 * prb_srv.c.o. This preserves the actual format strings and their addresses.
 */

_Static_assert(sizeof(void *) == 4, "requires RV32 ILP32");
_Static_assert(sizeof(int) == 4, "requires a 32-bit int");

struct bt_mesh_model;

extern int bt_mesh_ext_model_in_primary(struct bt_mesh_model *);
extern void *bt_mesh_ext_model_get_user_data(struct bt_mesh_model *);
extern void bt_mesh_ext_model_set_key(struct bt_mesh_model *,
                                      uint16_t, uint16_t);
extern const void *bt_mesh_ext_config_get(void);
extern int bt_mesh_ext_gatt_proxy_get(void);

extern int bt_mesh_timer_alloc(void *, void (*)(void *));
extern void bt_mesh_timer_submit(void *, uint32_t);
extern void update_private_beacon_random(void *);

extern void bt_mesh_lib_log_error(const char *, ...);
extern void bt_mesh_lib_log_info(const char *, ...);

extern unsigned char *prb_srv;

static const char prb_srv_init_func[] = "prb_srv_init";  /* __func__.0 */

int prb_srv_init(struct bt_mesh_model *model)
{
    unsigned char *srv;
    uint32_t config;
    unsigned int interval;

    if (model == NULL) {
        bt_mesh_lib_log_error("Invalid Mesh Private Beacon Server model");
        return -22;
    }

    if (!bt_mesh_ext_model_in_primary(model)) {
        bt_mesh_lib_log_error("Private Beacon Server only allowed in primary element");
        return -22;
    }

    srv = bt_mesh_ext_model_get_user_data(model);
    if (srv == NULL) {
        bt_mesh_lib_log_error("No Private Beacon Server context provided");
        return -22;
    }

    if (srv[4] > 1) {
        bt_mesh_lib_log_error("Invalid private beacon state 0x%02x", srv[4]);
        goto invalid_state;
    }
    if (srv[6] > 2) {
        bt_mesh_lib_log_error("Invalid private gatt proxy state 0x%02x", srv[6]);
        goto invalid_state;
    }

    if (bt_mesh_timer_alloc(srv + 8, update_private_beacon_random) != 0) {
        bt_mesh_lib_log_error("Failed to create a timer");
        return -5;
    }

    bt_mesh_ext_model_set_key(model, 0, 0xfffe);
    memcpy(srv, &model, sizeof model);
    prb_srv = srv;

    memcpy(&config, bt_mesh_ext_config_get(), sizeof config);
    if ((config & UINT32_C(0x80)) == 0 ||
        bt_mesh_ext_gatt_proxy_get() == 2) {
        srv = prb_srv;
        srv[6] = 2;
    } else {
        int proxy = bt_mesh_ext_gatt_proxy_get();
        srv = prb_srv;
        if (proxy == 1) {
            srv[6] = 0;
        } else if (srv == NULL) {
            return 0;
        }
    }

    if (srv[4] == 1) {
        interval = srv[5];
        if (interval != 0) {
            void *timer;
            uint32_t delay;

            bt_mesh_lib_log_info("Update random field of MPB every %ds", interval * 10u);
            srv = prb_srv;
            delay = (uint32_t)srv[5] * UINT32_C(10000);
            memcpy(&timer, srv + 8, sizeof timer);
            bt_mesh_timer_submit(timer, delay);
        }
    }

    return 0;

invalid_state:
    bt_mesh_lib_log_error("%s, Invalid state values", prb_srv_init_func);
    return -22;
}
