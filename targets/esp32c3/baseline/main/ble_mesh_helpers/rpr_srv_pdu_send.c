/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const uint32_t *bt_mesh_ext_config_get(void);
extern const uintptr_t *bt_mesh_ext_funcs_get(void);
extern int bt_mesh_ext_prov_send_adv(void *link, void *buf);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

int rpr_srv_pdu_send(void *link, void *buf)
{
    if ((bt_mesh_ext_config_get()[0] & 8U) != 0 &&
        ((int (*)(void *))bt_mesh_ext_funcs_get()[104 / 4])(link) != 0) {
        if (((int (*)(void *))bt_mesh_ext_funcs_get()[108 / 4])(link) == 0) {
            bt_mesh_lib_log_error("No PB-GATT send callback provided");
            return -5;
        }
        return ((int (*)(void *, void *))bt_mesh_ext_funcs_get()[112 / 4])(link, buf);
    }

    if (bt_mesh_ext_config_get()[0] & 4U) {
        return bt_mesh_ext_prov_send_adv(link, buf);
    }

    bt_mesh_lib_log_error("No PB-GATT & PB-ADV send");
    return -5;
}
