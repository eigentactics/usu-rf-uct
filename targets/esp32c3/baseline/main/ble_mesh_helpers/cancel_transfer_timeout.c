/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *bt_mesh_ext_timer_get_user_data(void *timer);
extern void bt_mesh_timer_free(void *timer);
extern const uint8_t *bt_mesh_ext_config_get(void);
extern const uint8_t *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
__attribute__((noreturn)) extern void __assert_func(const char *file, int line, const char *func, const char *expr);

typedef void (*mbt_cli_cb_t)(uint8_t evt, uint8_t status, void *model);

void cancel_transfer_timeout(void *timer)
{
    uint8_t *cli = (uint8_t *)bt_mesh_ext_timer_get_user_data(timer);
    if (!cli) {
        __assert_func("", 2333, __func__, "");
    }

    uint32_t i;
    for (i = 0; i < *(const uint16_t *)(bt_mesh_ext_config_get() + 36); i++) {
        const uint8_t *elem = *(const uint8_t **)(cli + 120) + i * 4u;
        int16_t addr = *(const int16_t *)elem;
        if (addr > 0 && elem[2] != 0u) {
            break;
        }
    }

    uint8_t status;
    if (i == *(const uint16_t *)(bt_mesh_ext_config_get() + 36)) {
        bt_mesh_lib_log_warn("No status received for Cancel Transfer procedure");
        status = bt_mesh_ext_config_get()[104];
    } else {
        bt_mesh_lib_log_info("Timer expired, Cancel Transfer procedure completes");
        status = bt_mesh_ext_config_get()[103];
    }

    bt_mesh_timer_free(cli + 124);
    cli[79] &= (uint8_t)~0x40u;

    uint8_t evt = bt_mesh_ext_config_get()[96];
    const uint8_t *funcs = bt_mesh_ext_funcs_get();
    mbt_cli_cb_t cb = *(mbt_cli_cb_t const *)(funcs + 736);
    cb(evt, status, *(void **)cli);
}
