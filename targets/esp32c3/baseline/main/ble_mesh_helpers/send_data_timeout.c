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
extern int chunk_transfer(void *cli);
__attribute__((noreturn)) extern void __assert_func(const char *file, int line, const char *func, const char *expr);

typedef void (*mbt_cli_cb_t)(uint8_t evt, uint8_t status, void *model);

void send_data_timeout(void *timer)
{
    uint8_t *cli = (uint8_t *)bt_mesh_ext_timer_get_user_data(timer);
    if (!cli) {
        __assert_func("", 1728, __func__, "");
    }

    uint32_t total = *(const uint32_t *)(cli + 40);
    uint16_t cur = *(const uint16_t *)(cli + 92);
    uint8_t status;

    if ((uint32_t)cur == total - 1u) {
        bt_mesh_lib_log_info("All chunks for block 0x%04x are sent", *(const uint16_t *)(cli + 28));
        status = bt_mesh_ext_config_get()[103];
    } else {
        if (chunk_transfer(cli) == 0) {
            return;
        }
        status = bt_mesh_ext_config_get()[104];
    }

    bt_mesh_timer_free(cli + 104);
    cli[79] &= (uint8_t)~0x08u;

    uint8_t evt = bt_mesh_ext_config_get()[93];
    const uint8_t *funcs = bt_mesh_ext_funcs_get();
    mbt_cli_cb_t cb = *(mbt_cli_cb_t const *)(funcs + 736);
    cb(evt, status, *(void **)cli);
}
