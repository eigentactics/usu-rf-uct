/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *bt_mesh_ext_timer_get_user_data(void *timer);
extern void bt_mesh_timer_free(void *timer);
extern const uint8_t *bt_mesh_ext_config_get(void);
extern const uint8_t *bt_mesh_ext_funcs_get(void);
__attribute__((noreturn)) extern void __assert_func(const char *file, int line, const char *func, const char *expr);

typedef void (*mbt_cli_cb_t)(uint8_t evt, uint8_t status, void *model);

void retrieve_capabilities_timeout(void *timer)
{
    uint8_t *cli = (uint8_t *)bt_mesh_ext_timer_get_user_data(timer);
    if (!cli) {
        __assert_func("", 904, __func__, "");
    }

    bt_mesh_timer_free(cli + 80);
    cli[79] &= (uint8_t)~0x01u;

    uint8_t evt = bt_mesh_ext_config_get()[90];
    uint8_t status = bt_mesh_ext_config_get()[103];
    const uint8_t *funcs = bt_mesh_ext_funcs_get();
    mbt_cli_cb_t cb = *(mbt_cli_cb_t const *)(funcs + 736);
    cb(evt, status, *(void **)cli);
}
