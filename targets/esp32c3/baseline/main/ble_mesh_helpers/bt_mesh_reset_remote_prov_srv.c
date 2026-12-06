/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t rpr_srv_match_info[18];
extern void *bt_mesh_ext_comp_get(void);
extern void *bt_mesh_ext_comp_get_elem(void *comp, uint16_t addr);
extern void *bt_mesh_ext_model_find(void *elem, uint16_t id);
extern void *bt_mesh_ext_model_get_user_data(void *model);
extern int rpr_srv_deinit(void *model);
extern int rpr_srv_init(void *model);
extern int bt_mesh_lib_log_error(const char *fmt, ...);

void bt_mesh_reset_remote_prov_srv(uint16_t addr)
{
    void *comp = bt_mesh_ext_comp_get();
    if (!comp) {
        bt_mesh_lib_log_error("Invalid device composition");
        return;
    }

    void *elem = bt_mesh_ext_comp_get_elem(comp, addr);
    void *model = bt_mesh_ext_model_find(elem, 4);
    if (model) {
        if (!bt_mesh_ext_model_get_user_data(model)) {
            bt_mesh_lib_log_error("No Remote Provisioning Server context provided");
            return;
        }
        rpr_srv_deinit(model);
        rpr_srv_init(model);
    }

    volatile uint32_t *p32 = (volatile uint32_t *)rpr_srv_match_info;
    p32[0] = 0;
    p32[1] = 0;
    p32[2] = 0;
    p32[3] = 0;
    *(volatile uint16_t *)&p32[4] = 0;
}
