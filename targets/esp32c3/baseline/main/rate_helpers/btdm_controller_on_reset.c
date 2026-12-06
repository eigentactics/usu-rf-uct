/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **bt_rf_coex_hooks_p;
extern void ble_util_buf_reset(void);
extern uint32_t rw_rf_le_exit_test_mode(void);

uint32_t btdm_controller_on_reset(void)
{
    typedef void (*module_reset_fn)(void);
    typedef uint32_t (*coex_reset_fn)(uint32_t, uint32_t, uint32_t);

    ((module_reset_fn)r_modules_funcs_p[160])();
    ble_util_buf_reset();
    uint32_t result = rw_rf_le_exit_test_mode();

    void **hooks = bt_rf_coex_hooks_p;
    if (hooks != 0) {
        void *entry = hooks[0];
        if (entry != 0)
            return ((coex_reset_fn)entry)(255u, 8u, 0u);
    }

    return result;
}
