/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *bt_mesh_ext_timer_get_user_data(void *timer);
extern void bt_mesh_timer_free(void *timer);
extern void bt_mesh_ext_free(void *ptr);
extern const uint8_t *bt_mesh_ext_config_get(void);
extern const uint8_t *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
__attribute__((noreturn)) extern void __assert_func(const char *file, int line, const char *func, const char *expr);

typedef void (*mbt_cli_cb_t)(uint8_t evt, uint8_t status, void *model);

void send_block_start_timeout(void *timer)
{
    uint8_t *cli = (uint8_t *)bt_mesh_ext_timer_get_user_data(timer);
    if (!cli) {
        __assert_func("", 1407, __func__, "");
    }

    uint8_t count = 0;
    for (uint32_t i = 0; i < *(const uint16_t *)(bt_mesh_ext_config_get() + 36); i++) {
        uint8_t **act = *(uint8_t ***)(cli + 60);
        uint8_t *rx = act[i];
        if (rx != NULL) {
            if (rx[40] != 0u && (rx[3] & 0x0fu) == 0u) {
                count = (uint8_t)(count + 1u);
                rx[40] = 0;
            } else {
                bt_mesh_ext_free(*(void **)(rx + 16));
                rx = (*(uint8_t ***)(cli + 60))[i];
                *(void **)(rx + 16) = NULL;
                *(uint16_t *)(rx + 12) = 0;
                (*(uint8_t ***)(cli + 60))[i] = NULL;
                uint8_t * volatile null_rx = NULL;
                null_rx[40] = 0;
            }
        }
    }

    uint8_t status;
    if (count == 0u) {
        bt_mesh_lib_log_warn("No Active BLOB Receivers, send block start fail!");
        status = bt_mesh_ext_config_get()[104];
    } else {
        bt_mesh_lib_log_info("Timer expired, Send Block sub-procedure completes");
        status = bt_mesh_ext_config_get()[103];
    }

    bt_mesh_timer_free(cli + 88);
    cli[79] &= (uint8_t)~0x04u;

    uint8_t evt = bt_mesh_ext_config_get()[92];
    const uint8_t *funcs = bt_mesh_ext_funcs_get();
    mbt_cli_cb_t cb = *(mbt_cli_cb_t const *)(funcs + 736);
    cb(evt, status, *(void **)cli);
}
