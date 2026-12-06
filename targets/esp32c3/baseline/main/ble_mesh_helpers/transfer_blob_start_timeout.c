/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *bt_mesh_ext_timer_get_user_data(void *timer);
extern void bt_mesh_timer_free(void *timer);
extern const uint8_t *bt_mesh_ext_config_get(void);
extern const uint8_t *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
__attribute__((noreturn)) extern void __assert_func(const char *file, int line, const char *func, const char *expr);

typedef void (*mbt_cli_cb_t)(uint8_t evt, uint8_t status, void *model);

void transfer_blob_start_timeout(void *timer)
{
    uint8_t *cli = (uint8_t *)bt_mesh_ext_timer_get_user_data(timer);
    if (!cli) {
        __assert_func("", 1088, __func__, "");
    }

    uint8_t count = 0;
    for (uint32_t i = 0; i < *(const uint16_t *)(bt_mesh_ext_config_get() + 36); i++) {
        uint8_t **act = *(uint8_t ***)(cli + 60);
        uint8_t *rx = act[i];
        if (rx != NULL) {
            if (rx[2] == 6u || (rx[3] & 0x0fu) != 0u) {
                act[i] = NULL;
            } else {
                count = (uint8_t)(count + 1u);
            }
        }
    }

    uint8_t status;
    if (count == 0u) {
        bt_mesh_lib_log_warn("No Active BLOB Receivers, Transfer BLOB procedure fail!");
        status = bt_mesh_ext_config_get()[104];
    } else {
        status = bt_mesh_ext_config_get()[103];
    }

    bt_mesh_timer_free(cli + 84);
    cli[79] &= (uint8_t)~0x02u;

    uint8_t evt = bt_mesh_ext_config_get()[91];
    const uint8_t *funcs = bt_mesh_ext_funcs_get();
    mbt_cli_cb_t cb = *(mbt_cli_cb_t const *)(funcs + 736);
    cb(evt, status, *(void **)cli);
}
