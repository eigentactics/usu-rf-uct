/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void *sdk_cfg_priv_opts;
extern void **r_osi_funcs_p;
extern uint8_t g_bt_plf_log_level[];
extern uint32_t bt_rf_coex_cfg_overwrite(void);
extern int ets_printf(const char *, ...);

typedef int32_t (*rom_init_callback_t)(void *);
typedef int32_t alias_int32_t __attribute__((__may_alias__));

uint32_t btdm_rom_ref_init(void)
{
    uint8_t *opts = sdk_cfg_priv_opts;
    rom_init_callback_t callback = (rom_init_callback_t)r_osi_funcs_p[32];

    if (callback == 0 || callback(opts) != 0) {
        memset(opts, 0, 6);
    } else {
        for (unsigned int i = 0; i < 3; ++i) {
            uint8_t low = opts[i];
            uint8_t high = opts[5 - i];
            opts[5 - i] = low;
            opts[i] = high;
        }
    }

    uint32_t result = bt_rf_coex_cfg_overwrite();
    int32_t log_level = *(const alias_int32_t *)g_bt_plf_log_level;

    if (log_level > 2) {
        return (uint32_t)ets_printf("BD_ADDR: %02X:%02X:%02X:%02X:%02X:%02X\n", opts[5], opts[4], opts[3],
                                   opts[2], opts[1], opts[0]);
    }

    return result;
}
