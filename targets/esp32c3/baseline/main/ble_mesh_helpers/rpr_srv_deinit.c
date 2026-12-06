/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t rpr_srv_match_info[18];
extern void *bt_mesh_ext_model_get_user_data(void *model);
extern void reset_rpr_scan_state(void *srv);
extern void bt_mesh_timer_free(void *timer_ptr);
extern void *bt_mesh_ext_config_get(void);
extern void reset_rpr_ext_scan(void *ext_scan);
extern void *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_ext_mutex_free(void *mutex);
extern void bt_mesh_ext_free(void *ptr);
extern void bt_mesh_ext_model_free_user_data(void *model);
extern int bt_mesh_lib_log_error(const char *fmt, ...);

int rpr_srv_deinit(void *model)
{
    if (!model) {
        bt_mesh_lib_log_error("Invalid Remote Provisioning Server model");
        return -22;
    }

    uint8_t *srv = (uint8_t *)bt_mesh_ext_model_get_user_data(model);
    if (!srv) {
        bt_mesh_lib_log_error("No Remote Provisioning Server context provided");
        return -22;
    }

    reset_rpr_scan_state(srv);
    bt_mesh_timer_free(srv + 24);

    for (uint32_t i = 0; ; i++) {
        uint16_t max_ext = *(const uint16_t *)((const uint8_t *)bt_mesh_ext_config_get() + 34);
        if (i >= max_ext) {
            break;
        }
        uint8_t *ext = *(uint8_t **)(srv + 52) + i * 172;
        if (ext[5] != 0) {
            reset_rpr_ext_scan(ext);
        }
    }

    if ((*(const uint32_t *)bt_mesh_ext_config_get()) & 2U) {
        typedef void (*fn280_t)(int, int, int);
        (*(fn280_t *)((uint8_t *)bt_mesh_ext_funcs_get() + 280))(1, 6, 0);
    }

    bt_mesh_ext_mutex_free(*(void **)(srv + 4));
    bt_mesh_ext_free(*(void **)(srv + 4));
    *(void **)(srv + 4) = NULL;

    bt_mesh_ext_mutex_free(*(void **)(srv + 8));
    bt_mesh_ext_free(*(void **)(srv + 8));
    *(void **)(srv + 8) = NULL;

    bt_mesh_ext_mutex_free(*(void **)(srv + 124));
    bt_mesh_ext_free(*(void **)(srv + 124));
    *(void **)(srv + 124) = NULL;

    bt_mesh_timer_free(srv + 120);
    bt_mesh_ext_free(*(void **)(srv + 48));
    bt_mesh_ext_free(*(void **)(srv + 52));
    bt_mesh_ext_model_free_user_data(model);

    volatile uint32_t *p32 = (volatile uint32_t *)rpr_srv_match_info;
    p32[0] = 0;
    p32[1] = 0;
    p32[2] = 0;
    p32[3] = 0;
    *(volatile uint16_t *)&p32[4] = 0;

    return 0;
}
