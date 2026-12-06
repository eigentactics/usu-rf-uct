/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>

struct bt_mesh_model;
struct prb_srv_state;

extern struct prb_srv_state *prb_srv;
extern bool bt_mesh_ext_model_in_primary(const struct bt_mesh_model *model);
extern void *bt_mesh_ext_model_get_user_data(const struct bt_mesh_model *model);
extern void bt_mesh_timer_free(void *timer);
extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * The disassembly does not include the diagnostic strings. The link must
 * expose the original data under .LC10, .LC11, and .LC12; object-local
 * definitions in the archive cannot satisfy these references on their own.
 */

int prb_srv_deinit(struct bt_mesh_model *model)
{
    if (!model) {
        bt_mesh_lib_log_error("Invalid Mesh Private Beacon Server model");
        return -22;
    }

    if (!bt_mesh_ext_model_in_primary(model)) {
        bt_mesh_lib_log_error("Private Beacon Server only allowed in primary element");
        return -22;
    }

    unsigned char *user_data = bt_mesh_ext_model_get_user_data(model);
    if (!user_data) {
        bt_mesh_lib_log_error("No Private Beacon Server context provided");
        return -22;
    }

    bt_mesh_timer_free(user_data + 8);
    prb_srv = 0;
    return 0;
}
