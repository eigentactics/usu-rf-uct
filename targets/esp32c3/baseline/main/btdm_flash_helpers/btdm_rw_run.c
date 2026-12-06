/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef void (*btdm_wakeup_fn)(void);

struct btdm_osi_funcs {
    uint8_t reserved[168];
    btdm_wakeup_fn wakeup;
};

extern volatile uint32_t btdm_pwr_state;
extern const struct btdm_osi_funcs *volatile r_osi_funcs_p;

extern const volatile uint8_t *r_sdk_config_get_opts(void);
extern const volatile uint8_t *r_sdk_cfg_priv_opts_ext_get(void);
extern uint32_t coex_schm_wakeup_flag_get(void);
extern void coex_schm_process_in_active(void);
extern void rw_schedule(void);

/* These declarations expose the RV32 a0 values left by the calls. */
extern uintptr_t r_ble_log_internal_x2(uint32_t, uint32_t, uint32_t);
extern uintptr_t ble_try_turn_on_pll_track(void);
extern void r_assert_err(const char *condition, const char *file, int line);
/* "arch_main.c" (.LC28 of arch_main.o), exported by the archive rewrite. */
extern const char arch_main_file[] __asm__("w59_arch_main_LC28");

/* Valid reasons are 0, 1, and 2. The result is the outgoing a0 word. */
uintptr_t btdm_rw_run(uint32_t reason)
{
    uintptr_t result = reason;

    if (btdm_pwr_state == 4u) {
        const volatile uint8_t *opts = r_sdk_config_get_opts();
        result = (uintptr_t)opts;

        if (opts[14] == 1u) {
            btdm_wakeup_fn wakeup = r_osi_funcs_p->wakeup;
            if (wakeup != 0)
                wakeup();

            btdm_pwr_state = 0u;
            if (coex_schm_wakeup_flag_get() != 0u)
                coex_schm_process_in_active();

            uint32_t state = btdm_pwr_state;
            uint32_t timer =
                *(volatile const uint32_t *)(uintptr_t)0x60042000u;
            result = r_ble_log_internal_x2(0x200b0247u, timer,
                                          (state << 8) | reason);
        }
    }

    if (reason > 2u)
        r_assert_err(0, arch_main_file, 1416);
    else if (reason == 2u && btdm_pwr_state != 2u) {
        rw_schedule();

        const volatile uint8_t *opts = r_sdk_cfg_priv_opts_ext_get();
        result = (uintptr_t)opts;
        if (opts[0] != 0u && btdm_pwr_state == 0u)
            return ble_try_turn_on_pll_track();
    }

    return result;
}
